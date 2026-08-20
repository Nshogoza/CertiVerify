"""Argon2id password hashing.

Argon2id is the OWASP-recommended default for new applications (memory-hard,
resistant to GPU/ASIC cracking). `argon2-cffi`'s `PasswordHasher` also handles
transparent rehashing when parameters are strengthened later.
"""

from __future__ import annotations

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

_hasher = PasswordHasher()


def hash_password(plain_password: str) -> str:
    return _hasher.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return _hasher.verify(hashed_password, plain_password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


def needs_rehash(hashed_password: str) -> bool:
    return _hasher.check_needs_rehash(hashed_password)
