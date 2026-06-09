"""
Server-rendered HTML pages (Jinja2 + HTMX).
These routes serve the full web UI.
"""
from typing import Annotated, Optional
from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory=str(Path(__file__).parent.parent.parent / "frontend" / "templates"))

router = APIRouter(tags=["pages"])


# ── Public ──────────────────────────────────────────────────────

@router.get("/", response_class=HTMLResponse)
async def landing(request: Request):
    return templates.TemplateResponse(request=request, name="landing/index.html")


@router.get("/pricing", response_class=HTMLResponse)
async def pricing(request: Request):
    return templates.TemplateResponse(request=request, name="landing/pricing.html")


@router.get("/auth/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse(request=request, name="auth/register.html")


@router.get("/auth/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="auth/login.html")


# ── Authenticated App ────────────────────────────────────────────

@router.get("/app/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse(request=request, name="app/dashboard.html")


@router.get("/app/content/new", response_class=HTMLResponse)
async def content_new(request: Request):
    return templates.TemplateResponse(request=request, name="app/content_new.html")


@router.get("/app/calendar", response_class=HTMLResponse)
async def calendar(request: Request):
    return templates.TemplateResponse(request=request, name="app/calendar.html")


@router.get("/app/posts", response_class=HTMLResponse)
async def posts_list(request: Request):
    return templates.TemplateResponse(request=request, name="app/posts_list.html")


@router.get("/app/research", response_class=HTMLResponse)
async def research_page(request: Request):
    return templates.TemplateResponse(request=request, name="app/research.html")


@router.get("/app/seo", response_class=HTMLResponse)
async def seo_page(request: Request):
    return templates.TemplateResponse(request=request, name="app/seo.html")


@router.get("/app/analytics", response_class=HTMLResponse)
async def analytics_page(request: Request):
    return templates.TemplateResponse(request=request, name="app/analytics.html")


@router.get("/app/security", response_class=HTMLResponse)
async def security_page(request: Request):
    return templates.TemplateResponse(request=request, name="app/security.html")


@router.get("/app/brands", response_class=HTMLResponse)
async def brands_page(request: Request):
    return templates.TemplateResponse(request=request, name="app/brands.html")


@router.get("/app/settings/team", response_class=HTMLResponse)
async def settings_team(request: Request):
    return templates.TemplateResponse(request=request, name="app/settings_team.html")


@router.get("/app/billing", response_class=HTMLResponse)
async def billing_page(request: Request):
    return templates.TemplateResponse(request=request, name="app/billing.html")


@router.get("/billing/upgrade", response_class=HTMLResponse)
async def billing_upgrade(request: Request, reason: Optional[str] = None):
    return templates.TemplateResponse(
        request=request, name="app/billing.html", context={"upgrade_reason": reason}
    )
