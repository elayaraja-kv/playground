# Valkey Playground

Learning Valkey (Redis-compatible) integration with Go using the [valkey-go](https://github.com/valkey-io/valkey-go) client.

## Prerequisites

- [Podman](https://podman.io/) + podman-compose
- [Go 1.21+](https://go.dev/dl/)

## Start services

```bash
cd valkey/
podman compose up -d
```

This starts:

- **Valkey** on `localhost:6379`
- **PostgreSQL** on `localhost:5432` (user: `playground`, password: `playground`, db: `playground`)

## Stop services

```bash
podman compose down
```

## Apps

| Folder                                | Covers                                              |
|---------------------------------------|-----------------------------------------------------|
| [01-basics](./01-basics/)             | SET/GET, TTL, INCR, EXISTS/DEL                      |
| [02-cache-aside](./02-cache-aside/)   | HTTP API + PostgreSQL + Valkey cache-aside pattern  |

---

## 01-basics

Connect to Valkey and explore core commands.

```bash
cd 01-basics/
go run main.go
```

---

## 02-cache-aside

HTTP API with PostgreSQL as the source of truth and Valkey as the cache layer.

**Cache-aside flow:**

- `GET /users` → list all users, cached as `users:all`
- `GET /users/:id` → check Valkey first; on miss, query DB, store in cache
- `POST /users` → write to DB, invalidate `users:all`
- `PUT /users/:id` → update DB, invalidate `user:<id>` and `users:all`

### Run

#### Go

```bash
cd 02-cache-aside/
go run main.go
# Listens on :8080
```

#### Python

```bash
cd 02-cache-aside/python/
pip install -r requirements.txt
uvicorn main:app --reload
# Listens on :8000 — interactive docs at http://localhost:8000/docs
```

### API

#### Create a user

```bash
curl -X POST http://localhost:8080/users \
  -H "Content-Type: application/json" \
  -d '{"name":"Alice","email":"alice@example.com"}'
```

#### Get all users (first call = cache MISS)

```bash
curl -v http://localhost:8080/users
# X-Cache: MISS
```

#### Get all users again (cache HIT)

```bash
curl -v http://localhost:8080/users
# X-Cache: HIT
```

#### Get a user by ID (first call = cache MISS)

```bash
curl -v http://localhost:8080/users/1
# X-Cache: MISS
```

#### Get a user by ID again (cache HIT)

```bash
curl -v http://localhost:8080/users/1
# X-Cache: HIT
```

#### Update a user (invalidates user and list cache)

```bash
curl -X PUT http://localhost:8080/users/1 \
  -H "Content-Type: application/json" \
  -d '{"name":"Alice Updated","email":"alice@example.com"}'
```

#### Get after update (cache MISS — re-fetched from DB)

```bash
curl -v http://localhost:8080/users/1
# X-Cache: MISS
```

### Logs

The app logs cache activity:

```text
[CACHE MISS] key=user:1 — querying DB
[CACHE SET]  key=user:1 ttl=1m0s
[CACHE HIT]  key=user:1
[CACHE DEL]  key=user:1 (invalidated after update)
[CACHE DEL]  key=users:all (invalidated after update)
```
