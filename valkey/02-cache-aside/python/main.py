import json
import logging
import psycopg2
import redis

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger(__name__)

CACHE_TTL = 60  # seconds

DB_DSN = "host=localhost port=5432 user=playground password=playground dbname=playground"
VALKEY_URL = "redis://localhost:6379"


class User(BaseModel):
    id: int | None = None
    name: str
    email: str


db: psycopg2.extensions.connection = None
cache: redis.Redis = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global db, cache

    db = psycopg2.connect(DB_DSN)
    with db.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id    SERIAL PRIMARY KEY,
                name  TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE
            )
        """)
        db.commit()
    log.info("Connected to PostgreSQL")

    cache = redis.from_url(VALKEY_URL, decode_responses=True)
    cache.ping()
    log.info("Connected to Valkey")

    yield

    db.close()
    cache.close()


app = FastAPI(lifespan=lifespan)


@app.get("/users")
def get_all_users(response: Response):
    cache_key = "users:all"

    cached = cache.get(cache_key)
    if cached:
        log.info(f"[CACHE HIT] key={cache_key}")
        response.headers["X-Cache"] = "HIT"
        return json.loads(cached)

    log.info(f"[CACHE MISS] key={cache_key} — querying DB")
    with db.cursor() as cur:
        cur.execute("SELECT id, name, email FROM users ORDER BY id")
        rows = cur.fetchall()

    users = [{"id": r[0], "name": r[1], "email": r[2]} for r in rows]
    cache.set(cache_key, json.dumps(users), ex=CACHE_TTL)
    log.info(f"[CACHE SET] key={cache_key} ttl={CACHE_TTL}s")

    response.headers["X-Cache"] = "MISS"
    return users


@app.post("/users", status_code=201)
def create_user(user: User):
    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO users (name, email) VALUES (%s, %s) RETURNING id",
            (user.name, user.email),
        )
        user.id = cur.fetchone()[0]
        db.commit()

    # Invalidate list cache
    cache.delete("users:all")
    log.info("[CACHE DEL] key=users:all (invalidated after create)")
    log.info(f"[DB] created user id={user.id}")
    return user


@app.get("/users/{user_id}")
def get_user(user_id: int, response: Response):
    cache_key = f"user:{user_id}"

    # Check cache first
    cached = cache.get(cache_key)
    if cached:
        log.info(f"[CACHE HIT] key={cache_key}")
        response.headers["X-Cache"] = "HIT"
        return json.loads(cached)

    # Cache miss — query DB
    log.info(f"[CACHE MISS] key={cache_key} — querying DB")
    with db.cursor() as cur:
        cur.execute("SELECT id, name, email FROM users WHERE id = %s", (user_id,))
        row = cur.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="user not found")

    user = {"id": row[0], "name": row[1], "email": row[2]}

    # Store in cache
    cache.set(cache_key, json.dumps(user), ex=CACHE_TTL)
    log.info(f"[CACHE SET] key={cache_key} ttl={CACHE_TTL}s")

    response.headers["X-Cache"] = "MISS"
    return user


@app.put("/users/{user_id}", status_code=204)
def update_user(user_id: int, user: User):
    with db.cursor() as cur:
        cur.execute(
            "UPDATE users SET name=%s, email=%s WHERE id=%s",
            (user.name, user.email, user_id),
        )
        if cur.rowcount == 0:
            db.rollback()
            raise HTTPException(status_code=404, detail="user not found")
        db.commit()

    # Invalidate cache
    cache_key = f"user:{user_id}"
    cache.delete(cache_key)
    log.info(f"[CACHE DEL] key={cache_key} (invalidated after update)")
    cache.delete("users:all")
    log.info("[CACHE DEL] key=users:all (invalidated after update)")
    log.info(f"[DB] updated user id={user_id}")
