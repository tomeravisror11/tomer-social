import sys

# Force UTF-8 stdout/stderr so agent print() calls with Unicode don't crash on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from contextlib import asynccontextmanager

import sentry_sdk
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1 import pages as pages_router
from app.api.v1.router import api_router
from app.config import get_settings
from app.core.scheduler import create_scheduler
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.tenant import TenantMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    if settings.SENTRY_DSN:
        sentry_sdk.init(
            dsn=settings.SENTRY_DSN,
            environment=settings.ENVIRONMENT,
            traces_sample_rate=0.1,
        )
    scheduler = create_scheduler()
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="Social CRM SaaS API",
        version="1.0.0",
        docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
        redoc_url=None,
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Custom middleware (order matters — added last, runs first)
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(
        TenantMiddleware,
        jwt_secret=settings.JWT_SECRET,
        jwt_algorithm=settings.JWT_ALGORITHM,
    )

    # API routes
    app.include_router(api_router)

    # HTML pages (no /api/v1 prefix — served at /, /auth/*, /app/*, /pricing, /billing/*)
    app.include_router(pages_router.router)

    # Health check (no auth required)
    @app.get("/health", tags=["health"])
    async def health():
        return {"status": "ok", "version": "1.0.0"}

    # 404 handler
    @app.exception_handler(404)
    async def not_found(request, exc):
        return JSONResponse(status_code=404, content={"data": None, "error": "Not found"})

    # 500 handler
    @app.exception_handler(500)
    async def server_error(request, exc):
        return JSONResponse(
            status_code=500,
            content={"data": None, "error": "Internal server error"},
        )

    return app


app = create_app()
