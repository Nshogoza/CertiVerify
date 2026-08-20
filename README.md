# CertiVerify

A production-grade digital certificate issuance and public verification platform. Organizations issue tamper-evident
certificates with QR-code verification; anyone can confirm authenticity in seconds, with no account required.

Built as a portfolio-quality demonstration of backend engineering, secure authentication/authorization, clean
architecture, database design, and full-stack delivery — not a tutorial project.

## Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Alembic, Celery, Redis |
| Database | PostgreSQL 16 |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, React Query, React Hook Form, Zod |
| Auth | JWT access tokens + rotating refresh tokens, Argon2id password hashing |
| Infra | Docker, Docker Compose, Nginx |
| CI | GitHub Actions (backend tests, frontend tests, lint, build validation) |

## Quick Start

```bash
cp .env.example .env
# generate a real secret: python -c "import secrets; print(secrets.token_urlsafe(48))"
# paste it into .env as SECRET_KEY

docker compose up
```

This brings up Postgres, Redis, Mailhog (dev SMTP capture), the FastAPI backend, a Celery worker, the Vite frontend,
and an Nginx reverse proxy. Alembic migrations run automatically on backend startup.

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend API / Swagger docs | http://localhost:8000/docs |
| Nginx (single-origin routing) | http://localhost:8090 |
| Mailhog UI (captured emails) | http://localhost:8026 |

Bootstrap the first admin account (every other admin/org-creation action requires one to already exist):

```bash
docker compose exec backend python -m app.scripts.create_admin \
  --email admin@yourcompany.io --password "SomeStrongPassword1!" --full-name "Platform Admin"
```

See **[docs/SETUP.md](docs/SETUP.md)** for local (non-Docker) development, and **[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)**
for production deployment guidance.

## Documentation

- **[Architecture](docs/ARCHITECTURE.md)** — layering, request flow, key design decisions
- **[Database Schema](docs/DATABASE.md)** — tables, relationships, indexes
- **[API Reference](docs/API.md)** — endpoint summary (full detail lives in Swagger at `/docs`)
- **[Security](docs/SECURITY.md)** — auth flows, threat model, OWASP mapping
- **[Deployment](docs/DEPLOYMENT.md)** — production deployment guidance
- **[Setup Guide](docs/SETUP.md)** — running the project locally, with and without Docker

## Project Structure

```
backend/app/
  api/v1/          FastAPI routers — thin controllers, no business logic
  core/            settings, logging, exceptions, database sessions
  models/          SQLAlchemy ORM models
  schemas/         Pydantic request/response DTOs
  repositories/    database access layer
  services/        business logic, orchestrates repositories
  security/        password hashing, JWT, RBAC dependencies, rate limiting
  middleware/      security headers
  utils/           QR code + PDF generation, pagination helper
  tasks/           Celery tasks (email, certificate asset generation)
  tests/           pytest suite (34 tests: auth, RBAC, certificates, verification, revocation, analytics)

frontend/src/
  api/             axios client + per-resource API modules
  context/         auth + toast React contexts
  components/      reusable UI kit + layout
  pages/           one file per route
  schemas/         Zod validation schemas
```

## Testing

```bash
# Backend (34 tests against a real Postgres database, transaction-per-test rollback)
cd backend && pytest -v

# Frontend (component tests)
cd frontend && npm run test
```

## License

Portfolio project — not licensed for production use without review.
