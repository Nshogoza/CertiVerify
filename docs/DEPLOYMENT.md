# Deployment Guide

This project ships a dev-oriented `docker-compose.yml` (hot-reloading backend and Vite dev server). This document
covers what changes for a production deployment.

## Image Targets

Both Dockerfiles are multi-stage with a `production` target already defined:

- **`backend/Dockerfile`** — `production` target runs as a non-root user (`appuser`), with `uvicorn --workers 4`
  (no `--reload`), and only the runtime dependencies from `requirements.txt` (no dev/test tooling).
- **`frontend/Dockerfile`** — `production` target runs `npm run build` and serves the resulting static bundle via a
  minimal Nginx image (`frontend/nginx.conf` — a separate, simpler config than `docker/nginx/nginx.conf`, just for
  serving the SPA with client-side routing fallback and cache headers on `/assets/`).

The CI build-validation workflow (`.github/workflows/build.yml`) builds both `production` targets on every push to
confirm they aren't silently broken, even though local development uses the `development` targets.

## What Changes for Production

1. **Build the production images** instead of `development`:
   ```bash
   docker build --target production -t certiverify-backend:prod ./backend
   docker build --target production -t certiverify-frontend:prod ./frontend
   ```

2. **Frontend API URL is a build-time constant.** `VITE_API_BASE_URL` is baked into the static bundle at build time,
   not read at runtime — set it to your real public API URL (e.g. `https://api.yourcompany.com/api/v1`, or a
   relative `/api/v1` if the frontend and API share an origin behind the same edge proxy) *before* running
   `npm run build` / `docker build`.

3. **Environment variables** — set real values for every secret in `.env.example`:
   - `SECRET_KEY`: a long random value, different per environment, never committed or shared across environments.
   - `DATABASE_URL` / `SYNC_DATABASE_URL`: your managed Postgres instance (RDS, Cloud SQL, etc.), with TLS enforced.
   - `REDIS_URL` / `CELERY_BROKER_URL` / `CELERY_RESULT_BACKEND`: a real Redis instance (can be the same instance,
     different logical DB numbers, as in dev).
   - `SMTP_*`: a real transactional email provider (SES, SendGrid, Postmark, ...) instead of Mailhog.
   - `BACKEND_CORS_ORIGINS`: only your real frontend origin(s) — never `*` in production.
   - `ENVIRONMENT=production` — switches logging to structured JSON (`app/core/logging.py`) for log-aggregator
     ingestion, and disables `DEBUG`-level SQL echo.

4. **Migrations** — run `alembic upgrade head` as an explicit release step (a one-off container/job), not baked into
   the app container's start command as it is in dev-compose. Running migrations automatically on every container
   boot is convenient for local development but risky in production (concurrent replica startups racing migrations,
   no chance to review the migration plan first).

5. **TLS** — terminate TLS at the edge (a managed load balancer, or Nginx with a real certificate) — the
   `Strict-Transport-Security` header the backend already sends is only meaningful once requests actually arrive
   over HTTPS.

6. **File storage** — `STORAGE_DIR` (generated QR codes and PDFs) is a local volume in dev. For a production
   deployment with more than one backend/worker replica, move this to shared object storage (S3-compatible) — the
   code already stores *relative* paths on the `certificates` row specifically so this swap doesn't require a data
   migration, only a change to `app/utils/qrcode_util.py` / `app/utils/pdf_util.py` to write to (and the download
   endpoint to read from) the object store instead of the local filesystem.

7. **Horizontal scaling** — the backend is stateless (JWT access tokens, no server-side sessions) and safe to run as
   multiple replicas behind a load balancer; the Celery worker can likewise be scaled independently based on
   certificate-issuance volume. Rate limiting is Redis-backed specifically so it stays correct across replicas
   rather than being an in-process counter.

## Reverse Proxy Topology

`docker/nginx/nginx.conf` demonstrates a single-origin routing topology (`/api/*` → backend, everything else →
frontend) suitable as a starting point for a real edge proxy — in dev it proxies to the Vite dev server; in
production, point the `frontend_upstream` block at the frontend image's `production` target instead (a static bundle
served by its own lightweight Nginx), and add TLS termination.

## CI/CD

GitHub Actions (`.github/workflows/`) already runs on every push/PR:
- `backend-tests.yml` — pytest against a real Postgres + Redis service container.
- `frontend-tests.yml` — Vitest component tests.
- `lint.yml` — ruff, black, mypy (non-blocking) for the backend; ESLint for the frontend.
- `build.yml` — builds both `production` Docker targets and validates `docker compose config`.

A real deployment pipeline would add a `deploy` job gated on these passing, pushing built images to a registry and
triggering a rolling deploy (ECS/Cloud Run/Kubernetes/etc.) — intentionally out of scope here since it's specific to
whichever hosting platform is chosen.
