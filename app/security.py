"""Password hashing and JWT helpers (Stage 2, issue #30).

Pure functions only: no FastAPI, no database. app/auth.py wires these into
routes and dependencies, which keeps both files easy to test.

- argon2-cffi for password hashing (current OWASP recommendation; no bcrypt
  72-byte limit)
- pyjwt (HS256) for tokens; secret comes from settings, never hardcoded
  (handbook Page 5)
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.settings import get_settings

_ph = PasswordHasher()

ALGORITHM = "HS256"
DEFAULT_EXPIRE_MINUTES = 60


def hash_password(plain: str) -> str:
    return _ph.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return _ph.verify(hashed, plain)
    except VerifyMismatchError:
        return False


def create_access_token(
    subject: str, expires_minutes: int = DEFAULT_EXPIRE_MINUTES
) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "iat": now,
        "exp": now + timedelta(minutes=expires_minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> str | None:
    """Return the token subject, or None if invalid or expired."""
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None
    subject = payload.get("sub")
    return subject if isinstance(subject, str) else None
