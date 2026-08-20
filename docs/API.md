# API Reference

Full interactive documentation (request/response schemas, try-it-out) is served by FastAPI at **`/docs`** (Swagger
UI) and **`/redoc`**, and the raw OpenAPI schema at **`/openapi.json`**. This file is a navigable summary, not a
substitute.

Base path: `/api/v1`. Every response is one of:

```jsonc
// success
{ "data": { ... } }
{ "data": [ ... ], "meta": { "page": 1, "page_size": 20, "total_items": 42, "total_pages": 3 } }

// failure
{ "error": { "code": "VALIDATION_ERROR", "message": "...", "details": null } }
```

## Auth (`/auth`) — public except `/me`, `/logout`

| Method & Path | Description |
|---|---|
| `POST /auth/register` | Self-register as a `RECIPIENT`. Rate-limited. |
| `POST /auth/login` | Returns access + refresh tokens. Locks the account after `MAX_FAILED_LOGIN_ATTEMPTS`. Rate-limited. |
| `POST /auth/refresh` | Rotates the refresh token; reuse of an already-rotated token revokes the whole chain. |
| `POST /auth/logout` | Revokes the given refresh token. Requires auth. |
| `POST /auth/forgot-password` | Always returns success (never reveals whether the email exists). Rate-limited. |
| `POST /auth/reset-password` | Consumes a single-use reset token; revokes all of the user's refresh tokens. |
| `POST /auth/verify-email` | Consumes a single-use email-verification token. |
| `GET /auth/me` | Current user profile. Requires auth. |

## Users (`/users`)

| Method & Path | Role | Description |
|---|---|---|
| `GET /users/me` · `PATCH /users/me` | any | Self-service profile. |
| `POST /users/me/change-password` | any | Also revokes all refresh tokens. |
| `GET /users` | `ADMIN` | Paginated, filterable by `role`. |
| `POST /users` | `ADMIN` | Create a user of any role. |
| `GET /users/{id}` · `PATCH /users/{id}` | `ADMIN` | View/edit any user. |

## Organizations (`/organizations`)

| Method & Path | Role | Description |
|---|---|---|
| `POST /organizations` | `ADMIN` | Create; slug must be unique. |
| `GET /organizations` | `ADMIN` | Paginated. |
| `GET /organizations/{id}` | `ADMIN`, or `ORGANIZATION` scoped to own org | |
| `PATCH /organizations/{id}` | `ADMIN`, or `ORGANIZATION` scoped to own org (`is_active` toggle is `ADMIN`-only) | |
| `POST /organizations/{id}/staff` | `ADMIN`, or `ORGANIZATION` scoped to own org | Invites a new `ORGANIZATION`-role staff account. |

## Certificates (`/certificates`)

| Method & Path | Role | Description |
|---|---|---|
| `POST /certificates/organizations/{organization_id}` | `ADMIN`, `ORGANIZATION` (own org) | Creates the certificate row; QR + PDF generation is queued asynchronously. |
| `GET /certificates` | any | `ADMIN` sees all; `ORGANIZATION` sees their org's; `RECIPIENT` sees certificates matching their email. Supports `page`, `page_size`, `search`, `status`, `sort_by`, `sort_order`. |
| `GET /certificates/{id}` | scoped per role, see above | |
| `PATCH /certificates/{id}` | `ADMIN`, `ORGANIZATION` (own org) | Only while `status == ACTIVE`; can't change recipient/org/issue_date. |
| `POST /certificates/{id}/revoke` | `ADMIN`, `ORGANIZATION` (own org) | Requires a reason; idempotency guarded (409 if already revoked). |
| `GET /certificates/{id}/download` | scoped per role, see above | Streams the generated PDF. 404 while generation is still pending. |

## Public Verification (`/public`) — no authentication

| Method & Path | Description |
|---|---|
| `GET /public/verify/{certificate_id}?token=...` | Returns `VALID` \| `REVOKED` \| `EXPIRED` \| `INVALID`. Every call is logged to `verification_logs`, success or not. Rate-limited. |

## Analytics (`/analytics`)

| Method & Path | Role | Description |
|---|---|---|
| `GET /analytics/organizations/{organization_id}` | `ADMIN`, `ORGANIZATION` (own org) | Certificates issued/active/revoked/expired, verification request count, monthly issuance series. |
| `GET /analytics/admin` | `ADMIN` | Platform-wide totals, verification result breakdown, monthly certificate/user growth. |

## Audit Logs (`/audit-logs`)

| Method & Path | Role | Description |
|---|---|---|
| `GET /audit-logs` | `ADMIN` | Paginated, filterable by `user_id` and `action`. |

## Health

| Method & Path | Description |
|---|---|
| `GET /health` | Liveness — no dependencies. |
| `GET /health/ready` | Readiness — confirms the database connection is usable. |

## Conventions

- **Pagination**: `page` (default 1), `page_size` (default 20, max 100), `search`, `sort_by`, `sort_order`
  (`asc`/`desc`) — implemented once in `app/repositories/base.py::paginate()` and reused by every list endpoint.
- **Rate limiting**: Redis-backed (`slowapi`), applied to `/auth/login`, `/auth/register`, `/auth/forgot-password`,
  and `/public/verify/*` — the endpoints an attacker would actually script against. A rate-limited request returns
  `429`.
- **Errors**: every non-2xx response uses the `{"error": {code, message, details}}` envelope; validation failures
  (422) populate `details` with per-field Pydantic error info.
