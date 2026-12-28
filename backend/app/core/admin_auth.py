"""Local administrator authentication using PBKDF2 and revocable opaque sessions."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select

from backend.app.models.admin import AdminUser
from backend.app.models.admin_session import AdminSession


PBKDF2_ITERATIONS = 600_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${derived.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, iterations_text, salt_hex, derived_hex = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iterations_text)
        if iterations < PBKDF2_ITERATIONS:
            return False
        derived = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            iterations,
        )
        return hmac.compare_digest(derived.hex(), derived_hex)
    except (ValueError, OverflowError):
        return False


def create_session(session, admin: AdminUser, ttl_minutes: int = 480) -> str:
    token = secrets.token_urlsafe(32)
    digest = hashlib.sha256(token.encode("ascii")).hexdigest()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes)
    session.add(
        AdminSession(
            session_id=uuid4(),
            admin_id=admin.admin_id,
            token_digest=digest,
            expires_at=expires_at,
        )
    )
    session.flush()
    return token


def get_admin_by_token(session, token: str) -> AdminUser | None:
    digest = hashlib.sha256(token.encode("ascii")).hexdigest()
    now = datetime.now(timezone.utc)
    admin_session = session.scalar(
        select(AdminSession).where(
            AdminSession.token_digest == digest,
            AdminSession.revoked_at.is_(None),
            AdminSession.expires_at > now,
        )
    )
    if admin_session is None:
        return None
    admin = session.get(AdminUser, admin_session.admin_id)
    if admin is None or not admin.is_active:
        return None
    return admin


def revoke_token(session, token: str) -> bool:
    digest = hashlib.sha256(token.encode("ascii")).hexdigest()
    admin_session = session.scalar(
        select(AdminSession).where(AdminSession.token_digest == digest)
    )
    if admin_session is None or admin_session.revoked_at is not None:
        return False
    admin_session.revoked_at = datetime.now(timezone.utc)
    session.flush()
    return True
