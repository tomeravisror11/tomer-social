from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from supabase import Client, create_client

from app.config import Settings, get_settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_supabase(settings: Annotated[Settings, Depends(get_settings)]) -> Client:
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)


def get_supabase_admin(settings: Annotated[Settings, Depends(get_settings)]) -> Client:
    """Service-role client — bypasses RLS. Use only in server-side operations."""
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_KEY)


class TenantContext:
    def __init__(self, user_id: UUID, tenant_id: UUID, role: str, email: str):
        self.user_id = user_id
        self.tenant_id = tenant_id
        self.role = role
        self.email = email


def get_current_tenant(
    token: Annotated[str, Depends(oauth2_scheme)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TenantContext:
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        user_id: str = payload.get("sub")
        tenant_id: str = payload.get("tenant_id")
        role: str = payload.get("role", "member")
        email: str = payload.get("email", "")
        if not user_id or not tenant_id:
            raise credentials_exc
    except JWTError:
        raise credentials_exc

    return TenantContext(
        user_id=UUID(user_id),
        tenant_id=UUID(tenant_id),
        role=role,
        email=email,
    )


def require_role(*allowed_roles: str):
    """Dependency factory: raises 403 if current role not in allowed_roles."""
    def _check(ctx: Annotated[TenantContext, Depends(get_current_tenant)]) -> TenantContext:
        if ctx.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{ctx.role}' is not allowed. Required: {list(allowed_roles)}",
            )
        return ctx
    return _check


OwnerOrAdmin = Depends(require_role("owner", "admin"))
AnyMember = Depends(get_current_tenant)
