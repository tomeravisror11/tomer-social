"""
migrate_sqlite.py — one-time migration from content_agent/crm.db → Supabase.

Usage:
  cd saas
  python scripts/migrate_sqlite.py

Requires SUPABASE_URL and SUPABASE_SERVICE_KEY in .env (service_role bypasses RLS).
"""
import json
import sqlite3
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

from supabase import create_client  # noqa: E402

CONTENT_AGENT_DIR = Path(__file__).parent.parent.parent / "content_agent"
DB_PATH = CONTENT_AGENT_DIR / "crm.db"

import os  # noqa: E402

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_SERVICE_KEY = os.environ["SUPABASE_SERVICE_KEY"]

db = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)


def _legacy_uuid(table: str, row_id: int) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"legacy-{table}-{row_id}"))


def migrate_brands(con: sqlite3.Connection, tenant_id: str) -> None:
    rows = con.execute("SELECT * FROM brand_config").fetchall()
    cols = [d[0] for d in con.execute("SELECT * FROM brand_config LIMIT 0").description]
    print(f"  brand_config: {len(rows)} row(s)")
    for row in rows:
        r = dict(zip(cols, row))
        db.table("brands").upsert({
            "id": _legacy_uuid("brand_config", r["id"]),
            "tenant_id": tenant_id,
            "brand_name": r.get("brand_name", "Migrated Brand"),
            "industry": r.get("industry", ""),
            "tone": r.get("tone", ""),
            "target_audience": r.get("target_audience", ""),
            "key_values": json.loads(r.get("key_values", "[]")),
            "language": r.get("language", "Hebrew"),
            "avoid": json.loads(r.get("avoid", "[]")),
            "is_active": True,
        }).execute()


def migrate_posts(con: sqlite3.Connection, tenant_id: str, brand_id: str) -> None:
    rows = con.execute("SELECT * FROM posts").fetchall()
    cols = [d[0] for d in con.execute("SELECT * FROM posts LIMIT 0").description]
    print(f"  posts: {len(rows)} row(s)")
    for row in rows:
        r = dict(zip(cols, row))
        db.table("posts").upsert({
            "id": _legacy_uuid("posts", r["id"]),
            "tenant_id": tenant_id,
            "brand_id": brand_id,
            "topic": r.get("topic", ""),
            "platform": r.get("platform", ""),
            "content": r.get("content", ""),
            "status": r.get("status", "draft"),
            "created_at": r.get("created_at"),
            "scheduled_at": r.get("scheduled_at"),
            "published_at": r.get("published_at"),
        }).execute()


def migrate_research(con: sqlite3.Connection, tenant_id: str, brand_id: str) -> None:
    rows = con.execute("SELECT * FROM research_reports").fetchall()
    cols = [d[0] for d in con.execute("SELECT * FROM research_reports LIMIT 0").description]
    print(f"  research_reports: {len(rows)} row(s)")
    for row in rows:
        r = dict(zip(cols, row))
        db.table("research_reports").upsert({
            "id": _legacy_uuid("research_reports", r["id"]),
            "tenant_id": tenant_id,
            "brand_id": brand_id,
            "industry": r.get("industry", ""),
            "topic": r.get("topic", ""),
            "target_audience": r.get("target_audience", ""),
            "competitors": json.loads(r.get("competitors", "[]")),
            "platforms": json.loads(r.get("platforms", "[]")),
            "trends": json.loads(r.get("trends", "[]")),
            "content_ideas": json.loads(r.get("content_ideas", "[]")),
            "platform_strategies": json.loads(r.get("platform_strategies", "[]")),
            "summary": r.get("summary", ""),
            "created_at": r.get("created_at"),
        }).execute()


def migrate_seo(con: sqlite3.Connection, tenant_id: str, brand_id: str) -> None:
    rows = con.execute("SELECT * FROM seo_reports").fetchall()
    cols = [d[0] for d in con.execute("SELECT * FROM seo_reports LIMIT 0").description]
    print(f"  seo_reports: {len(rows)} row(s)")
    for row in rows:
        r = dict(zip(cols, row))
        db.table("seo_reports").upsert({
            "id": _legacy_uuid("seo_reports", r["id"]),
            "tenant_id": tenant_id,
            "brand_id": brand_id,
            "topic": r.get("topic", ""),
            "industry": r.get("industry", ""),
            "platforms": json.loads(r.get("platforms", "[]")),
            "hashtag_sets": json.loads(r.get("hashtag_sets", "[]")),
            "seo_recommendations": json.loads(r.get("seo_recommendations", "[]")),
            "trending_keywords": json.loads(r.get("trending_keywords", "[]")),
            "summary": r.get("summary", ""),
            "created_at": r.get("created_at"),
        }).execute()


def migrate_metrics(con: sqlite3.Connection, tenant_id: str) -> None:
    rows = con.execute("SELECT * FROM post_metrics").fetchall()
    cols = [d[0] for d in con.execute("SELECT * FROM post_metrics LIMIT 0").description]
    print(f"  post_metrics: {len(rows)} row(s)")
    for row in rows:
        r = dict(zip(cols, row))
        db.table("post_metrics").upsert({
            "id": _legacy_uuid("post_metrics", r["id"]),
            "tenant_id": tenant_id,
            "post_id": _legacy_uuid("posts", r["post_id"]),
            "platform": r.get("platform", ""),
            "topic": r.get("topic", ""),
            "views": r.get("views", 0),
            "likes": r.get("likes", 0),
            "comments": r.get("comments", 0),
            "shares": r.get("shares", 0),
            "saves": r.get("saves", 0),
            "clicks": r.get("clicks", 0),
            "recorded_at": r.get("recorded_at"),
        }).execute()


def main() -> None:
    if not DB_PATH.exists():
        print(f"SQLite DB not found at {DB_PATH}. Nothing to migrate.")
        sys.exit(0)

    print(f"Connecting to {DB_PATH}...")
    con = sqlite3.connect(DB_PATH)

    # Create a legacy tenant to hold all migrated data
    tenant_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, "legacy-tenant"))
    print(f"Creating legacy tenant (id={tenant_id})...")
    db.table("tenants").upsert({
        "id": tenant_id,
        "name": "Migrated Tenant",
        "slug": "migrated-tenant",
        "plan": "trial",
        "cc_collected": False,
        "max_brands": 5,
        "max_members": 3,
    }).execute()

    # Use first brand or create one
    brand_rows = con.execute("SELECT id FROM brand_config LIMIT 1").fetchall()
    if brand_rows:
        brand_id = _legacy_uuid("brand_config", brand_rows[0][0])
    else:
        brand_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, "legacy-brand-default"))
        db.table("brands").upsert({
            "id": brand_id,
            "tenant_id": tenant_id,
            "brand_name": "Migrated Brand",
            "is_active": True,
        }).execute()

    print("Migrating tables:")
    migrate_brands(con, tenant_id)
    migrate_posts(con, tenant_id, brand_id)
    migrate_research(con, tenant_id, brand_id)
    migrate_seo(con, tenant_id, brand_id)
    migrate_metrics(con, tenant_id)
    con.close()

    print("\n✅ Migration complete!")
    print(f"   Tenant ID: {tenant_id}")
    print("   Next step: Create a user account and link it to this tenant via the memberships table.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Migration failed: {e}", file=sys.stderr)
        sys.exit(1)
