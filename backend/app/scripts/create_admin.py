"""One-time bootstrap: create the platform's first ADMIN account.

Every other admin/organization/user-management action requires an existing
ADMIN to be authenticated, so this script (run directly, not via the API) is
the only way to create the very first one.

Usage (inside the backend container):
    python -m app.scripts.create_admin \
        --email admin@certiverify.io --password ChangeMe123! --full-name "Platform Admin"
"""

from __future__ import annotations

import argparse
import sys

from app.core.database import get_sync_db
from app.models.enums import UserRole
from app.models.user import User
from app.security.password import hash_password


def main() -> None:
    parser = argparse.ArgumentParser(description="Create the first CertiVerify ADMIN account.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--full-name", required=True, dest="full_name")
    args = parser.parse_args()

    with get_sync_db() as db:
        existing = db.query(User).filter(User.email == args.email.lower()).one_or_none()
        if existing is not None:
            print(f"A user with email {args.email} already exists (role={existing.role.value}).", file=sys.stderr)
            sys.exit(1)

        admin = User(
            email=args.email.lower(),
            hashed_password=hash_password(args.password),
            full_name=args.full_name,
            role=UserRole.ADMIN,
            is_active=True,
            is_verified=True,
        )
        db.add(admin)
        db.commit()
        print(f"Created admin user {admin.email} ({admin.id}).")


if __name__ == "__main__":
    main()
