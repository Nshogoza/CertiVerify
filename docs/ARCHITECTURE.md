# Architecture

## Layering

The backend follows a strict Clean Architecture dependency direction:

```
api (routers)  →  services  →  repositories  →  models
     ↓                ↓
  schemas          security / tasks / utils
```

- **`api/v1/*.py`** — FastAPI routers. Parse the request, call exactly one service method, shape the response. No
  SQLAlchemy imports, no business rules.
- **`services/*.py`** — business logic. Owns transaction-worthy operations (e.g. "revoke a certificate" = set status +
  write a revocation row + write an audit log, as one unit), authorization decisions that depend on domain state
  (e.g. "can this org-staff user manage this certificate"), and orchestrates one or more repositories.
- **`repositories/*.py`** — the only layer that writes SQLAlchemy queries. No business rules; a repository never
  decides *whether* an action is allowed, only *how* to persist/query it.
- **`models/*.py`** — SQLAlchemy ORM models, one file per table.
- **`schemas/*.py`** — Pydantic v2 request/response DTOs, entirely separate from ORM models so the API contract can
  evolve independently of the storage schema.

This means a request can always be traced in one direction — router → service → repository — without services
reaching back into routers or repositories reaching into services.

## Request Lifecycle

1. FastAPI resolves dependencies: `get_db` (a fresh `AsyncSession` per request), then `get_current_user` /
   `require_role(...)` if the route is protected.
2. The router constructs a service with that session and calls one method.
3. The service loads/mutates via repositories, using `flush()` (never `commit()`) — the request is the transaction
   boundary, not the service.
4. `get_db`'s teardown commits once the router returns successfully. See [Transaction Boundary](#transaction-boundary)
   below for the one subtlety here.
5. Any `AppError` subclass raised anywhere in that chain is caught by a single FastAPI exception handler
   (`app/core/exceptions.py`) and turned into the standard `{"error": {code, message, details}}` envelope — routers
   never write their own try/except for expected failures.

## Transaction Boundary

`get_db` (`app/core/database.py`) commits once at the end of a successful request and rolls back on exception —
*except* when that exception is an `AppError`. An `AppError` (wrong password, certificate already revoked, a reused
refresh token, ...) is an **expected, structured outcome**, not a crash — and it often carries an intentional side
effect that must survive it:

- A failed login still needs to persist the incremented `failed_login_attempts` counter (so the 5th failure actually
  locks the account on the 6th attempt).
- A reused (already-rotated) refresh token still needs to persist revoking the *entire* rotation chain (theft
  detection) even though the request itself resolves to a 401.

Rolling back on every exception indiscriminately — the more obvious-looking implementation — silently discarded both
of these side effects during development; this was caught by an integration test (see `test_account_locks_after_max_failed_attempts`)
and fixed by distinguishing `AppError` from genuine failures. Only a non-`AppError` exception (a real bug, a DB
constraint violation, an unhandled type error) rolls back.

## Certificate Asset Generation (Celery)

Creating a certificate is synchronous (the row is inserted, `flush()`ed, and the request returns), but generating its
QR code image and PDF is not — WeasyPrint's render is CPU-bound and has no place blocking a request/response cycle.

The subtlety: the Celery worker is a **separate process** reading the same Postgres database over its own connection.
If the task were queued with `task.delay()` synchronously inside the request (e.g. from within the service method),
Redis could deliver the task to the worker *before* the request's transaction actually commits — the worker would
query for a certificate row that, from its connection's point of view, doesn't exist yet. The fix: the router queues
the task via FastAPI's `BackgroundTasks`, which only runs after the response has been built — which is after the
`get_db` dependency's teardown (and therefore the commit) has already happened.

```
CreateCertificate router
  → service.create()        # inserts + flushes, does NOT queue the task
  → background_tasks.add_task(generate_certificate_assets.delay, ...)
  → [get_db commits]         # happens as part of building the response
  → [response sent]
  → [background task runs]   # only now does .delay() actually fire
```

The Celery task itself (`app/tasks/certificate_tasks.py`) uses a **separate synchronous SQLAlchemy engine**
(`app.core.database.get_sync_db`, psycopg2) rather than the async engine — Celery's prefork worker model doesn't mix
with asyncio event loops, so the async session/engine used by the API is simply the wrong tool inside a task.

## Database Enum / Circular FK Note

`organizations.created_by` references `users.id`, and `users.organization_id` references `organizations.id` — a
genuine circular foreign key. Both the SQLAlchemy model (`ForeignKey(..., use_alter=True, name="fk_organizations_created_by_users")`)
and the Alembic migration name this constraint explicitly and create it *after* both tables exist, rather than inline
on `organizations`. Without the explicit name, `Base.metadata.create_all()`/`drop_all()` (used by the test suite) and
Alembic's own downgrade path can't resolve the cycle. See `docs/DATABASE.md` for the full schema.

## Frontend

- **State**: React Query owns all server state (certificates, organizations, analytics, audit logs) — no Redux/
  global store. Auth state (current user, tokens) lives in a small `AuthContext`.
- **Tokens**: the access token is kept in memory only (cleared on a full page reload); the refresh token is
  persisted to `localStorage`. See `docs/SECURITY.md` for the tradeoff this implies versus httpOnly cookies.
- **Forms**: every form uses React Hook Form + a Zod schema, and every `<form>` sets `noValidate` — without it,
  the browser's native HTML5 constraint validation (triggered by `type="email"`, etc.) intercepts the submit event
  *before* React ever sees it, silently preventing the Zod-driven error messages from ever appearing. This was a
  real bug caught by a component test, not a defensive habit applied blindly.
- **API client**: a single axios instance with a response interceptor that, on a 401, attempts exactly one silent
  refresh (deduplicated across concurrent requests via a shared in-flight promise) before retrying the original
  request or forcing a logout.

## Docker Topology

```
                        ┌────────────┐
   client ── :8090 ──▶  │   nginx    │
                        └─────┬──────┘
                    /api/*    │    /*
                        ┌─────┴──────┐
              ┌─────────┤            ├─────────┐
              ▼         └────────────┘         ▼
        ┌───────────┐                    ┌────────────┐
        │  backend  │                    │  frontend  │
        │ (uvicorn) │                    │ (vite dev) │
        └─────┬─────┘                    └────────────┘
              │
       ┌──────┴───────┐
       ▼              ▼
  ┌─────────┐   ┌───────────┐        ┌────────────────┐
  │ postgres│   │   redis   │◀───────│ celery-worker   │
  └─────────┘   └───────────┘        └────────────────┘
                                              │
                                       ┌──────┴──────┐
                                       │   mailhog   │ (dev SMTP capture)
                                       └─────────────┘
```

The `backend`, `celery-worker`, and `frontend` (dev target) services are also independently reachable on their own
host ports (8000, —, 5173) for local development convenience; `nginx` demonstrates the single-origin routing topology
a real deployment would use. See `docs/DEPLOYMENT.md` for the production build target.
