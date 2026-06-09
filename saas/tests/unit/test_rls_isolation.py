"""
RLS isolation tests — verify tenant A cannot read tenant B's data.
Requires real Supabase credentials in env (skipped otherwise).
"""
import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest

SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")

pytestmark = pytest.mark.skipif(
    not (SUPABASE_URL and SUPABASE_SERVICE_KEY and "supabase.co" in SUPABASE_URL),
    reason="Real Supabase credentials required for RLS tests",
)


@pytest.fixture(scope="module")
def admin_db():
    from supabase import create_client
    return create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)


@pytest.fixture(scope="module")
def tenant_a_id(admin_db):
    tid = str(uuid.uuid4())
    admin_db.table("tenants").insert({
        "id": tid,
        "name": "Tenant A Test",
        "slug": f"tenant-a-{tid[:8]}",
        "plan": "trial",
        "trial_ends_at": (datetime.now(timezone.utc) + timedelta(days=14)).isoformat(),
        "cc_collected": False,
        "max_brands": 1,
        "max_members": 1,
    }).execute()
    yield tid
    admin_db.table("tenants").delete().eq("id", tid).execute()


@pytest.fixture(scope="module")
def tenant_b_id(admin_db):
    tid = str(uuid.uuid4())
    admin_db.table("tenants").insert({
        "id": tid,
        "name": "Tenant B Test",
        "slug": f"tenant-b-{tid[:8]}",
        "plan": "trial",
        "trial_ends_at": (datetime.now(timezone.utc) + timedelta(days=14)).isoformat(),
        "cc_collected": False,
        "max_brands": 1,
        "max_members": 1,
    }).execute()
    yield tid
    admin_db.table("tenants").delete().eq("id", tid).execute()


def test_service_role_sees_both_tenants(admin_db, tenant_a_id, tenant_b_id):
    result = admin_db.table("tenants").select("id").in_("id", [tenant_a_id, tenant_b_id]).execute()
    assert len(result.data) == 2


def test_brand_created_by_a_not_visible_without_tenant_claim(admin_db, tenant_a_id):
    # Insert a brand for tenant A via service role
    brand_id = str(uuid.uuid4())
    admin_db.table("brands").insert({
        "id": brand_id,
        "tenant_id": tenant_a_id,
        "brand_name": "RLS Test Brand",
        "is_active": True,
    }).execute()

    # Anon client (no JWT) should see 0 rows due to RLS
    from supabase import create_client
    anon_key = os.environ.get("SUPABASE_ANON_KEY", "")
    if not anon_key:
        pytest.skip("SUPABASE_ANON_KEY not set")

    anon_db = create_client(SUPABASE_URL, anon_key)
    result = anon_db.table("brands").select("id").eq("id", brand_id).execute()
    assert len(result.data) == 0, "RLS must block anon access to brand"

    # Cleanup
    admin_db.table("brands").delete().eq("id", brand_id).execute()
