import time
from collections import defaultdict

from fastapi import HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware

PLAN_DAILY_LIMITS = {
    "trial": 20,
    "starter": 200,
    "growth": 1000,
    "enterprise": 999_999,
}

AI_AGENT_PATHS = {
    "/api/v1/posts/generate",
    "/api/v1/research",
    "/api/v1/seo",
    "/api/v1/security/scan-post",
    "/api/v1/security/scan-drafts",
    "/api/v1/planner",
}

# In-memory store: {tenant_id: {"date": "YYYY-MM-DD", "count": N}}
# In production this is backed by Redis (see redis_rate_limit.py)
_daily_usage: dict[str, dict] = defaultdict(lambda: {"date": "", "count": 0})


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Only apply to AI agent endpoints (POST)
        if request.method != "POST":
            return await call_next(request)

        path = request.url.path
        if not any(path.startswith(p) for p in AI_AGENT_PATHS):
            return await call_next(request)

        tenant_id = getattr(request.state, "tenant_id", None)
        if not tenant_id:
            return await call_next(request)

        plan = getattr(request.state, "plan", "trial")
        limit = PLAN_DAILY_LIMITS.get(plan, PLAN_DAILY_LIMITS["trial"])
        today = time.strftime("%Y-%m-%d")

        record = _daily_usage[str(tenant_id)]
        if record["date"] != today:
            record["date"] = today
            record["count"] = 0

        if record["count"] >= limit:
            raise HTTPException(
                status_code=429,
                detail={
                    "error": "rate_limit_exceeded",
                    "limit": limit,
                    "plan": plan,
                    "upgrade_url": "/billing/upgrade",
                },
            )

        record["count"] += 1
        return await call_next(request)
