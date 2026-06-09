-- ============================================================
-- 001_initial_schema.sql
-- Multi-tenant Social CRM — core tables
-- All statements are idempotent (IF NOT EXISTS)
-- ============================================================

-- Post status enum
DO $$ BEGIN
  CREATE TYPE post_status AS ENUM ('draft', 'scheduled', 'published', 'failed');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- Member role enum
DO $$ BEGIN
  CREATE TYPE member_role AS ENUM ('owner', 'admin', 'member');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- Plan tier enum
DO $$ BEGIN
  CREATE TYPE plan_tier AS ENUM ('trial', 'starter', 'growth', 'enterprise', 'cancelled');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- ----------------------------------------------------------------
-- tenants — one row per subscribing organisation
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tenants (
    id                  UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    name                TEXT        NOT NULL,
    slug                TEXT        NOT NULL UNIQUE,
    plan                plan_tier   NOT NULL DEFAULT 'trial',
    stripe_customer_id  TEXT        UNIQUE,
    stripe_sub_id       TEXT        UNIQUE,
    trial_ends_at       TIMESTAMPTZ,
    sub_ends_at         TIMESTAMPTZ,
    cc_collected        BOOLEAN     NOT NULL DEFAULT false,
    max_brands          INT         NOT NULL DEFAULT 1,
    max_members         INT         NOT NULL DEFAULT 1,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_tenants_slug ON tenants (slug);
CREATE INDEX IF NOT EXISTS idx_tenants_stripe_customer ON tenants (stripe_customer_id);

-- ----------------------------------------------------------------
-- users — mirrors auth.users; stores profile data
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id          UUID        PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email       TEXT        NOT NULL UNIQUE,
    full_name   TEXT,
    avatar_url  TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ----------------------------------------------------------------
-- memberships — user ↔ tenant with role
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS memberships (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id   UUID        NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id     UUID        NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role        member_role NOT NULL DEFAULT 'member',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (tenant_id, user_id)
);

CREATE INDEX IF NOT EXISTS idx_memberships_user ON memberships (user_id);
CREATE INDEX IF NOT EXISTS idx_memberships_tenant ON memberships (tenant_id);

-- ----------------------------------------------------------------
-- brands — one tenant can have N client brands
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS brands (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id       UUID        NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    brand_name      TEXT        NOT NULL,
    industry        TEXT        NOT NULL DEFAULT '',
    tone            TEXT        NOT NULL DEFAULT '',
    target_audience TEXT        NOT NULL DEFAULT '',
    key_values      JSONB       NOT NULL DEFAULT '[]',
    language        TEXT        NOT NULL DEFAULT 'Hebrew',
    avoid           JSONB       NOT NULL DEFAULT '[]',
    is_active       BOOLEAN     NOT NULL DEFAULT true,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_brands_tenant ON brands (tenant_id) WHERE is_active = true;

-- ----------------------------------------------------------------
-- posts — social media content drafts / scheduled / published
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS posts (
    id           UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id    UUID        NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    brand_id     UUID        NOT NULL REFERENCES brands(id) ON DELETE CASCADE,
    topic        TEXT        NOT NULL,
    platform     TEXT        NOT NULL,
    content      TEXT        NOT NULL,
    status       post_status NOT NULL DEFAULT 'draft',
    created_by   UUID        REFERENCES users(id) ON DELETE SET NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    scheduled_at TIMESTAMPTZ,
    published_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_posts_tenant_status ON posts (tenant_id, status);
CREATE INDEX IF NOT EXISTS idx_posts_tenant_platform ON posts (tenant_id, platform);
CREATE INDEX IF NOT EXISTS idx_posts_tenant_brand ON posts (tenant_id, brand_id);
CREATE INDEX IF NOT EXISTS idx_posts_scheduled ON posts (tenant_id, scheduled_at)
    WHERE scheduled_at IS NOT NULL;

-- ----------------------------------------------------------------
-- research_reports
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS research_reports (
    id                  UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id           UUID        NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    brand_id            UUID        REFERENCES brands(id) ON DELETE SET NULL,
    industry            TEXT        NOT NULL,
    topic               TEXT        NOT NULL,
    target_audience     TEXT        NOT NULL DEFAULT '',
    competitors         JSONB       NOT NULL DEFAULT '[]',
    platforms           JSONB       NOT NULL DEFAULT '[]',
    trends              JSONB       NOT NULL DEFAULT '[]',
    content_ideas       JSONB       NOT NULL DEFAULT '[]',
    platform_strategies JSONB       NOT NULL DEFAULT '[]',
    summary             TEXT        NOT NULL DEFAULT '',
    created_by          UUID        REFERENCES users(id) ON DELETE SET NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_research_tenant ON research_reports (tenant_id, created_at DESC);

-- ----------------------------------------------------------------
-- seo_reports
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS seo_reports (
    id                   UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id            UUID        NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    brand_id             UUID        REFERENCES brands(id) ON DELETE SET NULL,
    topic                TEXT        NOT NULL,
    industry             TEXT        NOT NULL,
    platforms            JSONB       NOT NULL DEFAULT '[]',
    hashtag_sets         JSONB       NOT NULL DEFAULT '[]',
    seo_recommendations  JSONB       NOT NULL DEFAULT '[]',
    trending_keywords    JSONB       NOT NULL DEFAULT '[]',
    summary              TEXT        NOT NULL DEFAULT '',
    created_by           UUID        REFERENCES users(id) ON DELETE SET NULL,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_seo_tenant ON seo_reports (tenant_id, created_at DESC);

-- ----------------------------------------------------------------
-- post_metrics — engagement data per published post
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS post_metrics (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id   UUID        NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    post_id     UUID        NOT NULL REFERENCES posts(id) ON DELETE CASCADE UNIQUE,
    platform    TEXT        NOT NULL,
    topic       TEXT        NOT NULL DEFAULT '',
    views       INT         NOT NULL DEFAULT 0,
    likes       INT         NOT NULL DEFAULT 0,
    comments    INT         NOT NULL DEFAULT 0,
    shares      INT         NOT NULL DEFAULT 0,
    saves       INT         NOT NULL DEFAULT 0,
    clicks      INT         NOT NULL DEFAULT 0,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_metrics_tenant ON post_metrics (tenant_id);
CREATE INDEX IF NOT EXISTS idx_metrics_tenant_platform ON post_metrics (tenant_id, platform);

-- ----------------------------------------------------------------
-- audit_log — append-only action trail
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS audit_log (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id   UUID        NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    entity_type TEXT        NOT NULL,
    entity_id   UUID,
    action      TEXT        NOT NULL,
    actor_id    UUID        REFERENCES users(id) ON DELETE SET NULL,
    actor_email TEXT        NOT NULL DEFAULT 'system',
    details     TEXT        NOT NULL DEFAULT '',
    ip_address  INET,
    user_agent  TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_audit_tenant ON audit_log (tenant_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_log (tenant_id, entity_type);

-- ----------------------------------------------------------------
-- planner_reports — AI feature implementation plans
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS planner_reports (
    id               UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id        UUID        NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    brand_id         UUID        REFERENCES brands(id) ON DELETE SET NULL,
    feature_name     TEXT        NOT NULL,
    objective        TEXT        NOT NULL DEFAULT '',
    complexity       TEXT        NOT NULL DEFAULT 'medium',
    phases           JSONB       NOT NULL DEFAULT '[]',
    agent_tasks      JSONB       NOT NULL DEFAULT '[]',
    files_to_create  JSONB       NOT NULL DEFAULT '[]',
    files_to_modify  JSONB       NOT NULL DEFAULT '[]',
    db_changes       JSONB       NOT NULL DEFAULT '[]',
    security_notes   JSONB       NOT NULL DEFAULT '[]',
    success_criteria JSONB       NOT NULL DEFAULT '[]',
    summary          TEXT        NOT NULL DEFAULT '',
    created_by       UUID        REFERENCES users(id) ON DELETE SET NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_planner_tenant ON planner_reports (tenant_id, created_at DESC);

-- ----------------------------------------------------------------
-- ai_usage — per-request token tracking for billing/rate-limiting
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ai_usage (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id   UUID        NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id     UUID        REFERENCES users(id) ON DELETE SET NULL,
    agent_type  TEXT        NOT NULL,   -- content / research / seo / analytics / planner
    tokens_in   INT         NOT NULL DEFAULT 0,
    tokens_out  INT         NOT NULL DEFAULT 0,
    cost_usd    NUMERIC(10,6),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_usage_tenant_date ON ai_usage (tenant_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_usage_tenant_agent ON ai_usage (tenant_id, agent_type);

-- Auto-update updated_at trigger for tables that have it
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DO $$ BEGIN
  CREATE TRIGGER trg_tenants_updated_at
    BEFORE UPDATE ON tenants
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
  CREATE TRIGGER trg_brands_updated_at
    BEFORE UPDATE ON brands
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
EXCEPTION WHEN duplicate_object THEN NULL; END $$;
