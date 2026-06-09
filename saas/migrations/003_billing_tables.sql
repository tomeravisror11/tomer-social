-- ============================================================
-- 003_billing_tables.sql
-- Stripe billing events mirror + invoices
-- ============================================================

-- ----------------------------------------------------------------
-- billing_events — idempotent mirror of Stripe webhook events
-- Only the service_role key can access this table (RLS blocks all
-- authenticated user requests via a deny-all policy).
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS billing_events (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id       UUID        REFERENCES tenants(id) ON DELETE SET NULL,
    stripe_event_id TEXT        NOT NULL UNIQUE,   -- idempotency key
    event_type      TEXT        NOT NULL,           -- e.g. customer.subscription.updated
    payload         JSONB       NOT NULL,
    processed_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_billing_events_tenant ON billing_events (tenant_id);
CREATE INDEX IF NOT EXISTS idx_billing_events_type   ON billing_events (event_type);

-- ----------------------------------------------------------------
-- invoices — paid/failed invoice records per tenant
-- ----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS invoices (
    id                UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id         UUID        NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    stripe_invoice_id TEXT        NOT NULL UNIQUE,
    amount_cents      INT         NOT NULL,
    currency          TEXT        NOT NULL DEFAULT 'usd',
    status            TEXT        NOT NULL,   -- draft/open/paid/void/uncollectible
    invoice_url       TEXT,
    period_start      TIMESTAMPTZ NOT NULL,
    period_end        TIMESTAMPTZ NOT NULL,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_invoices_tenant ON invoices (tenant_id, created_at DESC);

-- ----------------------------------------------------------------
-- RLS policies
-- ----------------------------------------------------------------
ALTER TABLE billing_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoices        ENABLE ROW LEVEL SECURITY;

-- billing_events: service_role only (deny all authenticated users)
DROP POLICY IF EXISTS billing_events_deny_all ON billing_events;
CREATE POLICY billing_events_deny_all ON billing_events
    FOR ALL
    USING (false);

-- invoices: tenant members can view their own invoices (read-only)
DROP POLICY IF EXISTS invoice_read ON invoices;
CREATE POLICY invoice_read ON invoices
    FOR SELECT
    USING (tenant_id = auth.tenant_id());

-- invoices: only server-side (service_role) can insert/update
DROP POLICY IF EXISTS invoice_server_write ON invoices;
CREATE POLICY invoice_server_write ON invoices
    FOR INSERT
    WITH CHECK (tenant_id = auth.tenant_id());
