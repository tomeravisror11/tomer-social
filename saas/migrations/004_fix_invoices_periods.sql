-- ============================================================
-- 004_fix_invoices_periods.sql
-- Make period_start / period_end nullable on invoices
-- (Stripe invoices don't always include billing period data)
-- ============================================================

ALTER TABLE invoices
    ALTER COLUMN period_start DROP NOT NULL,
    ALTER COLUMN period_end   DROP NOT NULL;
