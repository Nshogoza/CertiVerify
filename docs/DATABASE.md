# Database Schema

PostgreSQL 16. All primary keys are UUIDs (generated client-side via `uuid.uuid4()`, not `gen_random_uuid()`, so no
Postgres extension is required). Managed entirely through Alembic migrations (`backend/alembic/versions/`) — never
hand-edit the schema.

## Entity-Relationship Overview

```
organizations ──┬── created_by ──▶ users
      │          │  (nullable, SET NULL)
      │          │
      ▼          │
 certificates ◀──┘ organization_id (RESTRICT — an org can't be deleted while it has certificates)
      │
      ├── recipient_id ──▶ users (nullable — a recipient may not have an account yet)
      ├── created_by   ──▶ users (RESTRICT)
      │
      ├──▶ certificate_revocations (revoked_by ──▶ users, RESTRICT)
      └──▶ verification_logs (SET NULL — a log survives certificate deletion)

users ──┬──▶ refresh_tokens            (CASCADE)
        ├──▶ password_reset_tokens     (CASCADE)
        ├──▶ email_verification_tokens (CASCADE)
        └──▶ audit_logs (SET NULL — a log survives user deletion)
```

## Tables

### `users`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| email | varchar(320) | unique, indexed |
| hashed_password | varchar(255) | Argon2id |
| full_name | varchar(255) | |
| role | enum `user_role` | `ADMIN` \| `ORGANIZATION` \| `RECIPIENT` |
| organization_id | UUID FK → organizations, nullable | `ON DELETE SET NULL` |
| is_active | boolean | admin can deactivate an account without deleting it |
| is_verified | boolean | email verification status |
| failed_login_attempts | integer | reset to 0 on successful login |
| locked_until | timestamptz, nullable | set after `MAX_FAILED_LOGIN_ATTEMPTS` failures |
| last_login_at | timestamptz, nullable | |
| created_at / updated_at | timestamptz | |

A `roles` table was deliberately **not** created as a separate join table — three fixed, hardcoded roles are simpler
and sufficient as a native Postgres enum. This is a conscious simplification, not an oversight: it would need
revisiting only if roles became dynamic/tenant-configurable.

### `organizations`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| name | varchar(255) | |
| slug | varchar(255) | unique, indexed, URL-safe |
| description, logo_url, website | nullable | |
| is_active | boolean | |
| created_by | UUID FK → users, nullable | `ON DELETE SET NULL`, `use_alter=True` — see the circular-FK note in `docs/ARCHITECTURE.md` |

### `certificates`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | the public certificate identifier — appears in the verification URL |
| organization_id | UUID FK → organizations | `ON DELETE RESTRICT`, indexed |
| recipient_id | UUID FK → users, nullable | populated only if the recipient email matches an existing account |
| recipient_name, recipient_email | | denormalized onto the certificate — it must display correctly even if the recipient's account is later renamed or deleted |
| title, description | | |
| issue_date, expiry_date | date, expiry nullable | |
| status | enum `certificate_status` | `ACTIVE` \| `REVOKED` \| `EXPIRED` — `EXPIRED` is computed live at verification time from `expiry_date`, not swept by a background job |
| verification_token | varchar(64), unique, indexed | random 32-byte token, **separate from `id`** — verifying requires both, so the UUID alone (visible in a QR code / shared URL) can't be used to forge a match |
| qr_code_path, pdf_path | nullable | populated asynchronously by the Celery worker after creation; relative paths under `STORAGE_DIR`, never absolute filesystem paths |
| created_by | UUID FK → users | `ON DELETE RESTRICT` — an audit trail should never lose who issued a certificate |

### `certificate_revocations`
One row per revocation event: `certificate_id`, `revoked_by`, `reason`, `revoked_at`. A certificate could in principle
be revoked more than once in its history if un-revocation were ever added — this table is append-only by design, not
just "the current revocation reason" bolted onto `certificates`.

### `verification_logs`
One row per **public verification request**, successful or not: `certificate_id` (nullable — null if the lookup
failed entirely), `requested_certificate_id` (the raw string from the URL, kept even on failure, for abuse
investigation), `ip_address`, `user_agent`, `country` (architecture-ready, not populated by any current code path),
`result` (`VALID` \| `REVOKED` \| `EXPIRED` \| `INVALID`).

### `audit_logs`
Append-only security/business event trail: `user_id` (nullable — some events are system-initiated), `action` (enum
`audit_action`, ~16 values covering login/logout/lockout/password-reset/certificate lifecycle/admin actions),
`entity_type` + `entity_id` (loosely typed on purpose — this table logs events across every domain, not just one),
`metadata` (JSONB, column named `metadata` in Postgres but mapped to the Python attribute `audit_metadata` since
`metadata` is reserved on SQLAlchemy's `DeclarativeBase`), `ip_address`.

### `refresh_tokens`, `password_reset_tokens`, `email_verification_tokens`
Same shape: `user_id` (CASCADE), `token_hash` (unique, indexed — **the raw token is never stored**, only its SHA-256
hash), `expires_at`, and either `used_at` (reset/verification — single-use) or `revoked_at` +
`replaced_by_token_id` (refresh — supports rotation-chain revocation on reuse detection).

## Indexes

Beyond primary keys: unique indexes on `users.email`, `organizations.slug`, `certificates.verification_token`,
and each token table's `token_hash`; btree indexes on every foreign key used in a scoped list query
(`certificates.organization_id`, `certificates.status`, `verification_logs.certificate_id`,
`audit_logs.user_id`, `audit_logs.action`) — these back the pagination/filter endpoints directly.

## Migrations

```bash
cd backend
alembic revision --autogenerate -m "description"   # generate
alembic upgrade head                                 # apply
alembic downgrade -1                                 # roll back one
alembic check                                        # confirm models == latest migration (used in CI)
```

The initial migration (`d088ec9f1b1d_initial_schema.py`) required two hand-fixes after autogeneration that are worth
knowing about if you regenerate it: the `organizations`↔`users` circular FK must be added via a separate
`op.create_foreign_key()` call after both tables exist (not inline on `organizations`), and the native Postgres enum
types must be explicitly dropped in `downgrade()` (`sa.Enum(name=...).drop(...)`) — otherwise a downgrade followed by
a re-upgrade fails with "type already exists", since dropping the tables that use an enum does not drop the enum
type itself.
