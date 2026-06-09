from datetime import datetime, timezone

from fastapi import Request
from fastapi.responses import JSONResponse
from jose import JWTError, jwt
from starlette.middleware.base import BaseHTTPMiddleware

PUBLIC_PATHS = {
    "/health",
    "/api/v1/auth/register",
    "/api/v1/auth/login",
    "/api/v1/auth/refresh",
    "/api/v1/webhooks/stripe",
    "/docs",
    "/openapi.json",
    "/",
    "/pricing",
    "/auth/register",
    "/auth/login",
}


class TenantMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, jwt_secret: str, jwt_algorithm: str = "HS256"):
        super().__init__(app)
        self.jwt_secret = jwt_secret
        self.jwt_algorithm = jwt_algorithm

    async def dispatch(self, request: Request, call_next):
        if any(request.url.path.startswith(p) or request.url.path == p for p in PUBLIC_PATHS):
            return await call_next(request)

        # Static assets and frontend pages don't need tenant context
        if request.url.path.startswith("/static") or request.url.path.startswith("/app"):
            return await call_next(request)

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"data": None, "error": "Missing authentication token"},
            )

        token = auth_header.removeprefix("Bearer ").strip()
        try:
            payload = jwt.decode(token, self.jwt_secret, algorithms=[self.jwt_algorithm])
        except JWTError:
            return JSONResponse(
                status_code=401,
                content={"data": None, "error": "Invalid or expired token"},
            )

        request.state.user_id = payload.get("sub")
        request.state.tenant_id = payload.get("tenant_id")
        request.state.role = payload.get("role", "member")
        request.state.email = payload.get("email", "")

        # Trial enforcement
        trial_ends_at_str = payload.get("trial_ends_at")
        plan = payload.get("plan", "trial")
        cc_collected = payload.get("cc_collected", False)

        if trial_ends_at_str and plan == "trial":
            trial_ends_at = datetime.fromisoformat(trial_ends_at_str)
            now = datetime.now(timezone.utc)
            days_left = (trial_ends_at - now).days

            if days_left < 0:
                # Trial fully expired — block all API routes
                if request.url.path.startswith("/api/v1/") and request.url.path not in {
                    "/api/v1/billing/create-checkout",
                    "/api/v1/billing/create-portal",
                    "/api/v1/billing/subscription",
                    "/api/v1/auth/logout",
                }:
                    return JSONResponse(
                        status_code=402,
                        content={
                            "data": None,
                            "error": "trial_expired",
                            "upgrade_url": "/billing/upgrade",
                        },
                    )

            request.state.trial_days_left = max(days_left, 0)
            request.state.cc_required = (not cc_collected and days_left <= 7)
        else:
            request.state.trial_days_left = None
            request.state.cc_required = False

        return await call_next(request)
