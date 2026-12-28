"""Provision a local Phase 8 administrator through interactive credentials."""

from __future__ import annotations

import getpass
import sys
from uuid import uuid4

from sqlalchemy import select

from backend.app.core.admin_auth import hash_password
from backend.app.core.config import Settings
from backend.app.core.database import DatabaseRuntime
from backend.app.models.admin import AdminUser


def main() -> None:
    settings = Settings()
    if not settings.database_enabled or not settings.database_url:
        raise RuntimeError("DATABASE_ENABLED=true and DATABASE_URL are required.")
    username = input("Administrator username: ").strip()
    if len(username) < 3 or len(username) > 64:
        raise RuntimeError("Username must contain 3 to 64 characters.")
    password = getpass.getpass("Administrator password: ")
    confirmation = getpass.getpass("Confirm administrator password: ")
    if password != confirmation:
        raise RuntimeError("Passwords do not match.")
    if len(password) < 12:
        raise RuntimeError("Administrator password must contain at least 12 characters.")

    role = input("Role [administrator/reviewer]: ").strip().casefold()
    if role not in {"administrator", "reviewer"}:
        raise RuntimeError("Role must be administrator or reviewer.")

    runtime = DatabaseRuntime(settings)
    try:
        with runtime.session_factory.begin() as session:
            existing = session.scalar(
                select(AdminUser).where(AdminUser.username == username)
            )
            if existing is not None:
                if existing.is_active:
                    raise RuntimeError("An active administrator with that username exists.")
                existing.password_hash = hash_password(password)
                existing.role = role
                existing.is_active = True
            else:
                session.add(
                    AdminUser(
                        admin_id=uuid4(),
                        username=username,
                        password_hash=hash_password(password),
                        role=role,
                        is_active=True,
                    )
                )
        print("PASS: local administrator provisioned.")
    finally:
        runtime.dispose()


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
