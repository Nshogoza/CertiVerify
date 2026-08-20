# Security

## Password Storage

Argon2id (`argon2-cffi`), the OWASP-recommended default for new applications — memory-hard, resistant to GPU/ASIC
cracking, and the library transparently supports rehashing (`needs_rehash()`) if parameters are strengthened later
without forcing a mass password reset.

## Authentication

- **Access tokens**: JWT (HS256), 15-minute lifetime, never persisted — stateless by design. Carries `sub` (user id),
  `role`, `org_id`, and a `jti`.
- **Refresh tokens**: opaque random 48-byte tokens (`secrets.token_urlsafe`), 7-day lifetime. Only the SHA-256 hash
  is ever persisted (`refresh_tokens.token_hash`) — a database leak alone cannot be replayed into a session, unlike
  storing the raw token.
- **Rotation with theft detection**: every `/auth/refresh` call revokes the presented token and issues a new one,
  linked via `replaced_by_token_id`. If an already-revoked (already-rotated) token is presented again, that's treated
  as evidence of theft: the **entire rotation chain** is revoked immediately, not just the reused token, so a stolen-
  then-used-once token can't keep working after the legitimate client also rotates.
- **Account lockout**: 5 failed logins (`MAX_FAILED_LOGIN_ATTEMPTS`) locks the account for 15 minutes
  (`ACCOUNT_LOCKOUT_MINUTES`), both configurable via environment variables. The failed-attempt counter and the lock
  itself persist even though the login request resolves to an error response — see the "Transaction Boundary" note
  in `docs/ARCHITECTURE.md` for why this needed a deliberate fix rather than the more obvious rollback-on-any-error
  implementation.
- **Login response uniformity**: an unknown email and a correct-email-wrong-password both return the same
  `401 Invalid email or password` — the API never reveals whether an account exists.
- **Password reset / email verification**: same opaque-token-hash pattern as refresh tokens, single-use
  (`used_at`), time-limited. `forgot-password` always returns success regardless of whether the email exists.

## Authorization (RBAC)

Three roles — `ADMIN`, `ORGANIZATION`, `RECIPIENT` — enforced via FastAPI dependencies
(`app/security/dependencies.py`):

- `get_current_user` — decodes and validates the JWT, loads the user, rejects if inactive.
- `require_role(*roles)` — router-level gate.
- `require_same_organization(org_id, user)` — **defense in depth**: every organization-scoped repository query also
  filters by `organization_id` directly, so even if a router-level check were ever missed on a new endpoint, the
  query itself can't return another organization's data.

## Transport & Response Security

- **CORS**: explicit origin allowlist (`BACKEND_CORS_ORIGINS`), not `*`.
- **Security headers** (`app/middleware/security_headers.py`): `X-Content-Type-Options: nosniff`,
  `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, a restrictive `Permissions-Policy`,
  and `Strict-Transport-Security` (meaningful once served over TLS in production).
- **Rate limiting**: Redis-backed (`slowapi`) on login, register, forgot-password, and public verification — see
  `docs/API.md`.
- **SQL injection**: not reachable through normal use — every query goes through SQLAlchemy's Core/ORM query
  builder with bound parameters; the one place a client-controlled string could plausibly reach raw SQL (`sort_by`)
  is resolved through an explicit column allowlist (`sortable_columns` dict in `paginate()`), never `getattr`/string
  interpolation onto a table.
- **XSS**: the API only ever returns JSON; the frontend is a separate origin rendering via React (which escapes by
  default) — there is no server-rendered HTML surface that echoes user input.
- **Path traversal**: the certificate PDF download endpoint resolves the stored (relative, server-generated) path
  against `STORAGE_DIR` and verifies the resolved path is still inside `STORAGE_DIR` before serving it.

## Verification Token Design

A certificate's public identifier (`id`, a UUID) and its `verification_token` (a separate 32-byte random value) are
deliberately **two different values**, and verification requires both to match. The UUID alone is visible to anyone
who sees the QR code or the shareable link — if it were sufficient on its own, anyone could construct a plausible-
looking certificate URL by ID alone (e.g. by enumerating or guessing UUIDs, which are non-sequential but still
sometimes leaked via logs/referrers) and get a definitive VALID/INVALID oracle without needing the token at all. This
is also why every verification attempt is logged (`verification_logs`), independent of the check succeeding.

## Known Tradeoffs (and why)

- **Refresh token storage on the frontend**: the access token lives only in memory; the refresh token is persisted
  to `localStorage`, not an httpOnly cookie. An httpOnly cookie is the stronger choice against XSS (JS on the page
  can't read it at all) — but it requires the backend to *issue* the token as a `Set-Cookie` response header with
  `SameSite`/`Secure` attributes and the frontend to send credentialed requests accordingly, which this API does not
  currently do (tokens are returned in the JSON body per the stated requirement). `localStorage` is the pragmatic
  choice for a pure SPA talking to a JSON API; a production hardening pass would move refresh-token issuance to an
  httpOnly cookie and keep only the access token in the JSON body.
- **Organization self-registration**: there is no public "create my own organization" flow — an `ADMIN` creates the
  organization and its first staff member (or a staff member invites more staff to their own org). This keeps
  organization onboarding under platform control rather than allowing anyone to spin up an org and start issuing
  certificates unsupervised.
- **`roles` as an enum, not a table**: see `docs/DATABASE.md` — a deliberate simplification for three fixed roles.

## OWASP Top 10 Mapping (quick reference)

| Risk | Mitigation |
|---|---|
| A01 Broken Access Control | RBAC dependencies + organization-scoped queries (defense in depth) |
| A02 Cryptographic Failures | Argon2id, hashed (not raw) tokens, HTTPS-ready security headers |
| A03 Injection | Parameterized queries throughout; no raw SQL string interpolation |
| A04 Insecure Design | Verification requires id+token pair; refresh rotation with theft detection |
| A05 Security Misconfiguration | Explicit CORS allowlist, no debug info leaked in error responses |
| A07 Identification & Auth Failures | Account lockout, uniform login error responses, opaque hashed tokens |
| A09 Logging & Monitoring Failures | `audit_logs` (security/business events) + `verification_logs` (every verification attempt) |
