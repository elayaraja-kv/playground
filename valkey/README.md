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

| Folder                            | Covers                                          |
|-----------------------------------|-------------------------------------------------|
| [01-basics](./01-basics/)         | SET/GET, TTL, INCR, EXISTS/DEL                  |
| [02-cache-aside](./02-cache-aside/) | HTTP API + PostgreSQL + Valkey cache-aside pattern |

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
- `GET /users/:id` → check Valkey first; on miss, query DB, store in cache
- `POST /users` → write to DB
- `PUT /users/:id` → update DB, invalidate cache key

### Run

```bash
cd 02-cache-aside/
go run main.go
```

### API

**Create a user**
```bash
curl -X POST http://localhost:8080/users \
  -H "Content-Type: application/json" \
  -d '{"name":"Alice","email":"alice@example.com"}'
```

**Get a user (first call = cache MISS)**
```bash
curl -v http://localhost:8080/users/1
# X-Cache: MISS
```

**Get a user again (cache HIT)**
```bash
curl -v http://localhost:8080/users/1
# X-Cache: HIT
```

**Update a user (invalidates cache)**
```bash
curl -X PUT http://localhost:8080/users/1 \
  -H "Content-Type: application/json" \
  -d '{"name":"Alice Updated","email":"alice@example.com"}'
```

**Get after update (cache MISS — re-fetched from DB)**
```bash
curl -v http://localhost:8080/users/1
# X-Cache: MISS
```

### Logs

The app logs cache activity:
```
[CACHE MISS] key=user:1 — querying DB
[CACHE SET]  key=user:1 ttl=1m0s
[CACHE HIT]  key=user:1
[CACHE DEL]  key=user:1 (invalidated after update)
```
