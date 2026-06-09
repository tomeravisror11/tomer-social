import re
import sys
from datetime import datetime, timedelta, timezone
from uuid import UUID

from jose import jwt
from passlib.context import CryptContext

from app.config import Settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain: str) -> str:
    return pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def _slugify(name: str) -> str:
    slug = re.sub(r"[^\w\s-]", "", name.lower())
    slug = re.sub(r"[\s_-]+", "-", slug).strip("-")
    return slug[:50] or "tenant"


def build_jwt(
    settings: Settings,
    user_id: UUID,
    tenant_id: UUID,
    role: str,
    email: str,
    plan: str = "trial",
    trial_ends_at: datetime | None = None,
    cc_collected: bool = False,
) -> tuple[str, int]:
    """Returns (encoded_jwt, expires_in_seconds)."""
    expire_seconds = settings.JWT_EXPIRE_MINUTES * 60
    payload = {
        "sub": str(user_id),
        "tenant_id": str(tenant_id),
        "role": role,
        "email": email,
        "plan": plan,
        "cc_collected": cc_collected,
        "exp": datetime.now(timezone.utc) + timedelta(seconds=expire_seconds),
    }
    if trial_ends_at:
        payload["trial_ends_at"] = trial_ends_at.isoformat()

    token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return token, expire_seconds


def make_tenant_slug(company_name: str) -> str:
    return _slugify(company_name)
