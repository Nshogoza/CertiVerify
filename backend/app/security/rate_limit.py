"""Redis-backed rate limiting via slowapi, keyed by client IP.

Applied selectively (login, register, public verification) rather than
globally — those are exactly the unauthenticated endpoints an attacker would
script against (credential stuffing, account enumeration, verification-token
brute forcing).
"""

from __future__ import annotations

from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import get_settings

settings = get_settings()

limiter = Limiter(key_func=get_remote_address, storage_uri=settings.REDIS_URL)
