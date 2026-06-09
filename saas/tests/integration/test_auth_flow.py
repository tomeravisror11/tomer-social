"""
Integration tests for the auth flow: register → login → get tenant.
Skipped unless real Supabase + JWT secret env vars are present.
"""
import os

import pytest
from httpx import AsyncClient

from app.main import app

SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
pytestmark = pytest.mark.skipif(
    not (SUPABASE_URL and "supabase.co" in SUPABASE_URL),
    reason="Real Supabase credentials required for integration tests",
)


@pytest.fixture
async def client():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_health_check(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_register_creates_tenant(client):
    import uuid
    unique_email = f"test-{uuid.uuid4().hex[:8]}@example.com"
    resp = await client.post("/api/v1/auth/register", json={
        "email": unique_email,
        "password": "TestPass123",
        "full_name": "Test User",
        "company_name": "Test Company",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["error"] is None
    assert "access_token" in data["data"]


@pytest.mark.asyncio
async def test_login_returns_jwt(client):
    import uuid
    unique_email = f"login-test-{uuid.uuid4().hex[:8]}@example.com"
    # Register first
    await client.post("/api/v1/auth/register", json={
        "email": unique_email,
        "password": "TestPass123",
        "full_name": "Login Test",
        "company_name": "Login Corp",
    })
    # Then login
    resp = await client.post("/api/v1/auth/login", json={
        "email": unique_email,
        "password": "TestPass123",
    })
    assert resp.status_code == 200
    assert resp.json()["data"]["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_unauthenticated_request_returns_401(client):
    resp = await client.get("/api/v1/tenant")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_authenticated_tenant_endpoint(client):
    import uuid
    unique_email = f"tenant-test-{uuid.uuid4().hex[:8]}@example.com"
    reg_resp = await client.post("/api/v1/auth/register", json={
        "email": unique_email,
        "password": "TestPass123",
        "full_name": "Tenant Test",
        "company_name": "Tenant Corp",
    })
    token = reg_resp.json()["data"]["access_token"]

    resp = await client.get(
        "/api/v1/tenant",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["plan"] == "trial"
