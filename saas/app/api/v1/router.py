from fastapi import APIRouter

from app.api.v1 import (
    analytics,
    auth,
    billing,
    brands,
    planner,
    posts,
    research,
    security,
    seo,
    tenants,
    webhooks,
    websockets,
)

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(tenants.router)
api_router.include_router(brands.router)
api_router.include_router(posts.router)
api_router.include_router(research.router)
api_router.include_router(seo.router)
api_router.include_router(analytics.router)
api_router.include_router(security.router)
api_router.include_router(planner.router)
api_router.include_router(billing.router)
api_router.include_router(webhooks.router)
api_router.include_router(websockets.router)
