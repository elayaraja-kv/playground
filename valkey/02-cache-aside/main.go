package main

import (
	"context"
	"database/sql"
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"strings"
	"time"

	_ "github.com/lib/pq"
	"github.com/valkey-io/valkey-go"
)

const cacheTTL = 60 * time.Second

type User struct {
	ID    int    `json:"id"`
	Name  string `json:"name"`
	Email string `json:"email"`
}

var db *sql.DB
var cache valkey.Client

func main() {
	var err error

	// Connect to PostgreSQL
	db, err = sql.Open("postgres", "host=localhost port=5432 user=playground password=playground dbname=playground sslmode=disable")
	if err != nil {
		log.Fatalf("failed to connect to postgres: %v", err)
	}
	defer db.Close()

	if err = db.Ping(); err != nil {
		log.Fatalf("postgres not reachable: %v", err)
	}

	// Create users table
	_, err = db.Exec(`
		CREATE TABLE IF NOT EXISTS users (
			id    SERIAL PRIMARY KEY,
			name  TEXT NOT NULL,
			email TEXT NOT NULL UNIQUE
		)
	`)
	if err != nil {
		log.Fatalf("failed to create table: %v", err)
	}

	// Connect to Valkey
	cache, err = valkey.NewClient(valkey.ClientOption{
		InitAddress: []string{"127.0.0.1:6379"},
	})
	if err != nil {
		log.Fatalf("failed to connect to valkey: %v", err)
	}
	defer cache.Close()

	http.HandleFunc("/users", handleUsers)
	http.HandleFunc("/users/", handleUserByID)


	fmt.Println("Server running on :8080")
	log.Fatal(http.ListenAndServe(":8080", nil))
}

func handleUsers(w http.ResponseWriter, r *http.Request) {
	switch r.Method {
	case http.MethodGet:
		ctx := context.Background()
		cacheKey := "users:all"

		val, err := cache.Do(ctx, cache.B().Get().Key(cacheKey).Build()).ToString()
		if err == nil {
			log.Printf("[CACHE HIT] key=%s", cacheKey)
			w.Header().Set("Content-Type", "application/json")
			w.Header().Set("X-Cache", "HIT")
			fmt.Fprint(w, val)
			return
		}

		log.Printf("[CACHE MISS] key=%s — querying DB", cacheKey)
		rows, err := db.Query("SELECT id, name, email FROM users ORDER BY id")
		if err != nil {
			http.Error(w, fmt.Sprintf("db error: %v", err), http.StatusInternalServerError)
			return
		}
		defer rows.Close()

		users := []User{}
		for rows.Next() {
			var u User
			rows.Scan(&u.ID, &u.Name, &u.Email)
			users = append(users, u)
		}

		data, _ := json.Marshal(users)
		cache.Do(ctx, cache.B().Set().Key(cacheKey).Value(string(data)).Ex(cacheTTL).Build())
		log.Printf("[CACHE SET] key=%s ttl=%s", cacheKey, cacheTTL)

		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("X-Cache", "MISS")
		w.Write(data)

	case http.MethodPost:
		var u User
		if err := json.NewDecoder(r.Body).Decode(&u); err != nil {
			http.Error(w, "invalid body", http.StatusBadRequest)
			return
		}

		err := db.QueryRow(
			"INSERT INTO users (name, email) VALUES ($1, $2) RETURNING id",
			u.Name, u.Email,
		).Scan(&u.ID)
		if err != nil {
			http.Error(w, fmt.Sprintf("db error: %v", err), http.StatusInternalServerError)
			return
		}

		// Invalidate list cache
		cache.Do(context.Background(), cache.B().Del().Key("users:all").Build())
		log.Printf("[CACHE DEL] key=users:all (invalidated after create)")
		log.Printf("[DB] created user id=%d", u.ID)

		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(http.StatusCreated)
		json.NewEncoder(w).Encode(u)

	default:
		http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
	}
}

func handleUserByID(w http.ResponseWriter, r *http.Request) {
	idStr := strings.TrimPrefix(r.URL.Path, "/users/")
	if idStr == "" {
		http.Error(w, "missing id", http.StatusBadRequest)
		return
	}
	cacheKey := "user:" + idStr

	switch r.Method {
	case http.MethodGet:
		ctx := context.Background()

		// Check cache first
		val, err := cache.Do(ctx, cache.B().Get().Key(cacheKey).Build()).ToString()
		if err == nil {
			log.Printf("[CACHE HIT] key=%s", cacheKey)
			w.Header().Set("Content-Type", "application/json")
			w.Header().Set("X-Cache", "HIT")
			fmt.Fprint(w, val)
			return
		}

		// Cache miss — query DB
		log.Printf("[CACHE MISS] key=%s — querying DB", cacheKey)
		var u User
		err = db.QueryRow("SELECT id, name, email FROM users WHERE id = $1", idStr).
			Scan(&u.ID, &u.Name, &u.Email)
		if err == sql.ErrNoRows {
			http.Error(w, "user not found", http.StatusNotFound)
			return
		}
		if err != nil {
			http.Error(w, fmt.Sprintf("db error: %v", err), http.StatusInternalServerError)
			return
		}

		// Store in cache
		data, _ := json.Marshal(u)
		cache.Do(ctx, cache.B().Set().Key(cacheKey).Value(string(data)).Ex(cacheTTL).Build())
		log.Printf("[CACHE SET] key=%s ttl=%s", cacheKey, cacheTTL)

		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("X-Cache", "MISS")
		w.Write(data)

	case http.MethodPut:
		var u User
		if err := json.NewDecoder(r.Body).Decode(&u); err != nil {
			http.Error(w, "invalid body", http.StatusBadRequest)
			return
		}

		res, err := db.Exec(
			"UPDATE users SET name=$1, email=$2 WHERE id=$3",
			u.Name, u.Email, idStr,
		)
		if err != nil {
			http.Error(w, fmt.Sprintf("db error: %v", err), http.StatusInternalServerError)
			return
		}
		rows, _ := res.RowsAffected()
		if rows == 0 {
			http.Error(w, "user not found", http.StatusNotFound)
			return
		}

		// Invalidate cache
		ctx := context.Background()
		cache.Do(ctx, cache.B().Del().Key(cacheKey).Build())
		log.Printf("[CACHE DEL] key=%s (invalidated after update)", cacheKey)
		cache.Do(ctx, cache.B().Del().Key("users:all").Build())
		log.Printf("[CACHE DEL] key=users:all (invalidated after update)")

		log.Printf("[DB] updated user id=%s", idStr)
		w.WriteHeader(http.StatusNoContent)

	default:
		http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
	}
}
