# Tasks API — Scalable REST API with Auth & RBAC

A full-stack reference application:

- **Backend:** FastAPI + PostgreSQL, JWT auth (access + refresh), role-based access
  control (`user` / `admin`), versioned **Tasks** CRUD, Pydantic validation,
  centralized error envelopes, Redis caching, and structured JSON logging.
- **Frontend:** React (Vite) SPA — register/login, JWT-protected dashboard, task CRUD,
  and success/error toasts driven by API responses.
- **Ops:** Docker + docker-compose (api, frontend, postgres, redis), Alembic migrations.

---

## Quick start (Docker — recommended)

```bash
cp .env.example .env          # adjust secrets
docker compose up --build
```

| Service        | URL                              |
|----------------|----------------------------------|
| Frontend (UI)  | http://localhost:8080            |
| API + Swagger  | http://localhost:8000/docs       |
| ReDoc          | http://localhost:8000/redoc      |
| OpenAPI schema | http://localhost:8000/api/v1/openapi.json |

A bootstrap admin (`FIRST_ADMIN_EMAIL` / `FIRST_ADMIN_PASSWORD`, default
`admin@example.com` / `adminpassword`) is created on first startup.

> **Port already in use?** Host ports are overridable in `.env`:
> `DB_PORT`, `REDIS_PORT`, `API_PORT`, `FRONTEND_PORT` (defaults 5432 / 6379 / 8000 / 8080).
> If you change `FRONTEND_PORT`, set `CORS_ORIGINS` to match (e.g. `http://localhost:8081`).

---

## Local development (without Docker)

Requires Python 3.11, a running PostgreSQL, and (optionally) Redis.

```powershell
# 1. Install backend deps into the venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# 2. Configure environment
copy .env.example .env        # edit DATABASE_URL etc.

# 3. Run migrations
.\.venv\Scripts\alembic.exe -c backend/alembic.ini upgrade head

# 4. Start the API (http://localhost:8000/docs)
.\.venv\Scripts\python.exe main.py

# 5. Frontend (separate terminal) — proxies /api to :8000
npm install --prefix frontend
npm run dev --prefix frontend     # http://localhost:5173
```

> No Redis? Set `CACHE_ENABLED=false` in `.env`; the cache layer degrades to no-ops.

---

## Architecture

```
backend/app/
  core/      config, security (bcrypt + JWT), logging, cache (Redis), errors
  db/        async SQLAlchemy engine, session dependency
  models/    User, Task ORM models
  schemas/   Pydantic request/response models
  crud/      reusable DB-access functions
  api/
    deps.py  get_current_user / require_admin (RBAC)
    v1/      auth, users, tasks routers  (mounted at /api/v1)
backend/alembic/   migrations
frontend/src/      React app (api client, auth context, pages, components)
docker/            entrypoint (waits for DB, runs migrations)
```

**Adding a new module** (e.g. `notes`): add a model, schema, crud, and an
`api/v1/notes.py` router, then one `include_router` line in
[backend/app/api/v1/__init__.py](backend/app/api/v1/__init__.py). A `v2` lives
alongside `v1` without touching it.

### Auth & RBAC

- Passwords hashed with **bcrypt**. JWTs signed HS256; access tokens carry the role
  and expire quickly, refresh tokens are long-lived and exchanged at `/auth/refresh`.
- `get_current_user` decodes the access token and loads the user; `require_admin`
  gates admin-only endpoints (403 otherwise).
- Task rules: users see/modify only their own tasks; admins see/modify all.

### Caching, logging, errors

- **Redis** caches task list/detail per user with a short TTL; any write invalidates
  the owner's cache namespace. Fails open if Redis is down.
- **Structured JSON logs** to stdout; one line per request (method, path, status,
  latency, request-id).
- Every error returns `{ "error": { "code", "message", "details" } }`.

---

## API summary

| Method | Path                         | Auth        | Description                  |
|--------|------------------------------|-------------|------------------------------|
| POST   | `/api/v1/auth/register`      | public      | Create account               |
| POST   | `/api/v1/auth/login`         | public      | Get access + refresh tokens  |
| POST   | `/api/v1/auth/refresh`       | refresh tok | Rotate tokens                |
| GET    | `/api/v1/users/me`           | user        | Current profile              |
| GET    | `/api/v1/users`              | admin       | List users                   |
| PATCH  | `/api/v1/users/{id}/role`    | admin       | Change a user's role         |
| GET    | `/api/v1/tasks`              | user        | List tasks (own / all)       |
| POST   | `/api/v1/tasks`              | user        | Create task                  |
| GET    | `/api/v1/tasks/{id}`         | user        | Get task                     |
| PUT    | `/api/v1/tasks/{id}`         | user        | Update task                  |
| DELETE | `/api/v1/tasks/{id}`         | user        | Delete task                  |

---

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

Covers register → login → protected access, RBAC enforcement (403 for non-admins,
admin-sees-all), full task CRUD, ownership isolation, and validation errors. Tests run
against in-memory SQLite with caching disabled — no Postgres or Redis required.
