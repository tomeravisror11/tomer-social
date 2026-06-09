-- ============================================================
-- 002_rls_policies.sql
-- Row Level Security — every table locked to its tenant
-- ============================================================

-- ----------------------------------------------------------------
-- Helper: extract tenant_id from the current JWT claims
-- Used by all RLS policies so JWT must include tenant_id claim.
-- ----------------------------------------------------------------
CREATE OR REPLACE FUNCTION auth.tenant_id()
RETURNS UUID
LANGUAGE sql
STABLE
AS $$
  SELECT NULLIF(
    current_setting('request.jwt.claims', true)::json ->> 'tenant_id',
    ''
  )::UUID;
$$;

-- ----------------------------------------------------------------
-- Enable RLS on all application tables
-- ----------------------------------------------------------------
ALTER TABLE tenants         ENABLE ROW LEVEL SECURITY;
ALTER TABLE users           ENABLE ROW LEVEL SECURITY;
ALTER TABLE memberships     ENABLE ROW LEVEL SECURITY;
ALTER TABLE brands          ENABLE ROW LEVEL SECURITY;
ALTER TABLE posts           ENABLE ROW LEVEL SECURITY;
ALTER TABLE research_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE seo_reports     ENABLE ROW LEVEL SECURITY;
ALTER TABLE post_metrics    ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_log       ENABLE ROW LEVEL SECURITY;
ALTER TABLE planner_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_usage        ENABLE ROW LEVEL SECURITY;

-- ----------------------------------------------------------------
-- tenants — user sees only their own tenant
-- ----------------------------------------------------------------
DROP POLICY IF EXISTS tenant_isolation ON tenants;
CREATE POLICY tenant_isolation ON tenants
    FOR ALL
    USING (id = auth.tenant_id());

-- ----------------------------------------------------------------
-- users — users see only themselves
-- ----------------------------------------------------------------
DROP POLICY IF EXISTS user_self ON users;
CREATE POLICY user_self ON users
    FOR ALL
    USING (id = auth.uid());

-- ----------------------------------------------------------------
-- memberships — members see only their tenant's memberships
-- ----------------------------------------------------------------
DROP POLICY IF EXISTS membership_isolation ON memberships;
CREATE POLICY membership_isolation ON memberships
    FOR ALL
    USING (tenant_id = auth.tenant_id());

-- ----------------------------------------------------------------
-- brands
-- ----------------------------------------------------------------
DROP POLICY IF EXISTS brand_isolation ON brands;
CREATE POLICY brand_isolation ON brands
    FOR ALL
    USING (tenant_id = auth.tenant_id());

-- ----------------------------------------------------------------
-- posts
-- ----------------------------------------------------------------
DROP POLICY IF EXISTS post_isolation ON posts;
CREATE POLICY post_isolation ON posts
    FOR ALL
    USING (tenant_id = auth.tenant_id());

-- ----------------------------------------------------------------
-- research_reports
-- ----------------------------------------------------------------
DROP POLICY IF EXISTS research_isolation ON research_reports;
CREATE POLICY research_isolation ON research_reports
    FOR ALL
    USING (tenant_id = auth.tenant_id());

-- ----------------------------------------------------------------
-- seo_reports
-- ----------------------------------------------------------------
DROP POLICY IF EXISTS seo_isolation ON seo_reports;
CREATE POLICY seo_isolation ON seo_reports
    FOR ALL
    USING (tenant_id = auth.tenant_id());

-- ----------------------------------------------------------------
-- post_metrics
-- ----------------------------------------------------------------
DROP POLICY IF EXISTS metrics_isolation ON post_metrics;
CREATE POLICY metrics_isolation ON post_metrics
    FOR ALL
    USING (tenant_id = auth.tenant_id());

-- ----------------------------------------------------------------
-- audit_log — append-only: members can read; only system can insert
-- SELECT: any tenant member
-- INSERT: only when tenant_id matches (server-side calls with JWT)
-- UPDATE/DELETE: blocked for all (append-only)
-- ----------------------------------------------------------------
DROP POLICY IF EXISTS audit_read ON audit_log;
CREATE POLICY audit_read ON audit_log
    FOR SELECT
    USING (tenant_id = auth.tenant_id());

DROP POLICY IF EXISTS audit_insert ON audit_log;
CREATE POLICY audit_insert ON audit_log
    FOR INSERT
    WITH CHECK (tenant_id = auth.tenant_id());

-- ----------------------------------------------------------------
-- planner_reports
-- ----------------------------------------------------------------
DROP POLICY IF EXISTS planner_isolation ON planner_reports;
CREATE POLICY planner_isolation ON planner_reports
    FOR ALL
    USING (tenant_id = auth.tenant_id());

-- ----------------------------------------------------------------
-- ai_usage
-- ----------------------------------------------------------------
DROP POLICY IF EXISTS usage_isolation ON ai_usage;
CREATE POLICY usage_isolation ON ai_usage
    FOR ALL
    USING (tenant_id = auth.tenant_id());

-- ----------------------------------------------------------------
-- Verification query (run as a sanity check after applying):
-- SELECT tablename, rowsecurity FROM pg_tables
-- WHERE schemaname = 'public' ORDER BY tablename;
-- All rows should show rowsecurity = true
-- ----------------------------------------------------------------
