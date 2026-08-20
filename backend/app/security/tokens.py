"""Opaque single-use token helpers for refresh / password-reset / email-verify
tokens. The raw token is handed to the client exactly once (cookie, response
body, or emailed link); only its SHA-256 hash is ever persisted, so a database
leak alone cannot be used to impersonate a session or reset a password."""

from __future__ import annotations

import hashlib
import secrets


def generate_raw_token() -> str:
    return secrets.token_urlsafe(48)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
