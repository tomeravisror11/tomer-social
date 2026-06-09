from fastapi import HTTPException

PLAN_LIMITS: dict[str, dict] = {
    "trial":      {"max_brands": 1, "max_members": 1, "ai_calls_per_day": 20},
    "starter":    {"max_brands": 5, "max_members": 3, "ai_calls_per_day": 200},
    "growth":     {"max_brands": 25, "max_members": 999, "ai_calls_per_day": 1000},
    "enterprise": {"max_brands": 9999, "max_members": 9999, "ai_calls_per_day": 999999},
    "cancelled":  {"max_brands": 0, "max_members": 0, "ai_calls_per_day": 0},
}


def _limits(plan: str) -> dict:
    return PLAN_LIMITS.get(plan, PLAN_LIMITS["trial"])


def check_brand_limit(plan: str, current_count: int) -> None:
    limit = _limits(plan)["max_brands"]
    if current_count >= limit:
        raise HTTPException(
            status_code=402,
            detail={
                "error": "brand_limit_reached",
                "limit": limit,
                "plan": plan,
                "upgrade_url": "/billing/upgrade",
            },
        )


def check_member_limit(plan: str, current_count: int) -> None:
    limit = _limits(plan)["max_members"]
    if current_count >= limit:
        raise HTTPException(
            status_code=402,
            detail={
                "error": "member_limit_reached",
                "limit": limit,
                "plan": plan,
                "upgrade_url": "/billing/upgrade",
            },
        )


def get_ai_daily_limit(plan: str) -> int:
    return _limits(plan)["ai_calls_per_day"]
