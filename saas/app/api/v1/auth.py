from datetime import timedelta, datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from supabase import Client

from app.config import Settings, get_settings
from app.core import auth_service
from app.core.email_service import EmailService
from app.core.repositories import tenants as tenant_repo
from app.deps import get_supabase, get_supabase_admin
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=dict, status_code=status.HTTP_201_CREATED)
async def register(
    body: RegisterRequest,
    settings: Annotated[Settings, Depends(get_settings)],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    # 1. Create user via admin API (bypasses email rate limits; service role required)
    try:
        auth_resp = db.auth.admin.create_user({
            "email": body.email,
            "password": body.password,
            "email_confirm": True,
        })
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Registration failed: {e}")

    if not auth_resp.user:
        raise HTTPException(status_code=400, detail="Registration failed.")

    supabase_user_id = auth_resp.user.id

    # 2. Derive unique slug
    slug = auth_service.make_tenant_slug(body.company_name)
    counter = 0
    candidate = slug
    while tenant_repo.slug_exists(db, candidate):
        counter += 1
        candidate = f"{slug}-{counter}"

    # 3. Create tenant + user profile + membership
    tenant = tenant_repo.create_tenant(db, name=body.company_name, slug=candidate, trial_days=settings.TRIAL_DAYS)
    tenant_repo.create_user(db, user_id=supabase_user_id, email=body.email, full_name=body.full_name)
    tenant_repo.create_membership(db, tenant_id=tenant["id"], user_id=supabase_user_id, role="owner")

    # 4. Issue JWT
    trial_ends_at = datetime.fromisoformat(tenant["trial_ends_at"])
    token, expires_in = auth_service.build_jwt(
        settings,
        user_id=supabase_user_id,
        tenant_id=tenant["id"],
        role="owner",
        email=body.email,
        plan="trial",
        trial_ends_at=trial_ends_at,
        cc_collected=False,
    )

    # 5. Send welcome email (best-effort — don't fail registration if email fails)
    try:
        EmailService(settings).send_welcome(body.email, body.company_name, trial_ends_at)
    except Exception:
        pass

    return {"data": TokenResponse(access_token=token, expires_in=expires_in), "error": None}


@router.post("/login", response_model=dict)
async def login(
    body: LoginRequest,
    settings: Annotated[Settings, Depends(get_settings)],
    db: Annotated[Client, Depends(get_supabase_admin)],
    auth_db: Annotated[Client, Depends(get_supabase)],
):
    # 1. Verify with Supabase Auth using a separate anon client so the admin
    #    client's service-role state is not mutated by sign_in_with_password.
    try:
        auth_resp = auth_db.auth.sign_in_with_password({"email": body.email, "password": body.password})
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not auth_resp.user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    user_id = auth_resp.user.id

    # 2. Fetch membership + tenant
    membership = tenant_repo.get_membership(db, user_id=user_id)
    if not membership:
        raise HTTPException(status_code=403, detail="User has no tenant. Contact support.")

    tenant = membership["tenants"]
    trial_ends_at = None
    if tenant.get("trial_ends_at"):
        trial_ends_at = datetime.fromisoformat(tenant["trial_ends_at"])

    # 3. Issue JWT
    token, expires_in = auth_service.build_jwt(
        settings,
        user_id=user_id,
        tenant_id=tenant["id"],
        role=membership["role"],
        email=body.email,
        plan=tenant.get("plan", "trial"),
        trial_ends_at=trial_ends_at,
        cc_collected=tenant.get("cc_collected", False),
    )

    return {"data": TokenResponse(access_token=token, expires_in=expires_in), "error": None}


@router.post("/logout", response_model=dict)
async def logout():
    # JWT is stateless; client discards the token
    return {"data": {"message": "Logged out successfully"}, "error": None}
