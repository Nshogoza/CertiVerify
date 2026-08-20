# Setup Guide

## Option A — Docker Compose (recommended)

Prerequisites: Docker Desktop.

```bash
cp .env.example .env
# generate a real secret and paste it in as SECRET_KEY:
python -c "import secrets; print(secrets.token_urlsafe(48))"

docker compose up
```

That's it — Postgres, Redis, Mailhog, the backend (with migrations applied automatically), a Celery worker, the
frontend dev server, and an Nginx reverse proxy all start together.

**Port conflicts on a shared dev machine**: if you already run other projects locally, the compose file's *default*
host ports are deliberately non-standard in a few places to reduce collisions — Postgres on **5433** (not 5432),
Mailhog on **1026/8026** (not 1025/8025), Nginx on **8090** (not 8080). Container-to-container traffic always uses
the standard internal ports regardless of these host-side mappings; only override the `*_PORT` variables in `.env`
if you hit a real conflict.

Bootstrap the first admin account:

```bash
docker compose exec backend python -m app.scripts.create_admin \
  --email admin@yourcompany.io --password "SomeStrongPassword1!" --full-name "Platform Admin"
```

(Use a real-looking domain — `email-validator` rejects reserved/special-use TLDs like `.local`.)

Then visit:
- Frontend: http://localhost:5173
- API docs: http://localhost:8000/docs
- Mailhog (see emails the backend "sends"): http://localhost:8026

## Option B — Local (non-Docker) Development

Useful for backend-only iteration with a debugger attached, or if Docker isn't available.

### Backend

Requires Python 3.12+ and a running PostgreSQL instance.

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate     # .venv/bin/activate on macOS/Linux
pip install -r requirements-dev.txt

cp .env.example .env
# edit .env: set SECRET_KEY, and point DATABASE_URL / SYNC_DATABASE_URL at your local Postgres

alembic upgrade head
uvicorn app.main:app --reload
```

**WeasyPrint note**: PDF generation (`app/utils/pdf_util.py`) requires native Pango/Cairo/GDK-Pixbuf libraries that
ship in the Docker image but are *not* installed by `pip` on a bare Windows machine. Importing `weasyprint` is
deliberately deferred to inside the function that renders a PDF (not at module import time), so everything else —
including the full test suite — runs fine without those libraries installed locally; only an actual PDF render
needs them. If you need to test PDF generation outside Docker, follow WeasyPrint's own install guide for your OS.

**Running tests**: the test suite creates and drops its own database (`<POSTGRES_DB>_test`) automatically against
whatever `SYNC_DATABASE_URL`/`DATABASE_URL` you've configured — no manual setup needed beyond a reachable Postgres
server the configured user can create databases on.

```bash
pytest -v
```

**Celery worker** (only needed if you want certificate PDF/QR generation and emails to actually process; without it,
certificates are still created successfully, just without generated assets):

```bash
celery -A app.tasks.celery_app worker --loglevel=info   # requires Redis running
```

### Frontend

Requires Node 22+.

```bash
cd frontend
cp .env.example .env      # point VITE_API_BASE_URL at your backend
npm install
npm run dev
```

```bash
npm run build   # type-check + production build
npm run test    # component tests (Vitest + Testing Library)
npm run lint     # ESLint
```

## Common Issues

- **"SECRET_KEY must be set" on `docker compose up`**: you copied `.env.example` to `.env` but didn't replace the
  placeholder `SECRET_KEY`. Generate a real one (see above).
- **Postgres port conflict**: if you already have a native PostgreSQL install on port 5432, this is exactly why the
  compose file defaults to 5433 for the Dockerized instance — no action needed unless you changed `POSTGRES_PORT`
  yourself.
- **`email-validator` rejects an email you're sure is valid**: it rejects reserved/special-use TLDs (`.local`,
  `.test`, `.example`, `.invalid`) by design (OWASP-aligned strict validation) — use a real-looking domain for
  seed/test accounts.
