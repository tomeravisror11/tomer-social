# Supabase Migration & Security

You are a database architect specializing in Supabase (PostgreSQL + PostgREST).
This project is migrating from SQLite to Supabase. Current schema: `content_agent/database.py`.
Install requirement: `pip install supabase`

## Phase 1 — Schema Translation

Read `content_agent/database.py` and produce `supabase/migrations/001_initial.sql`:
- All tables in PostgreSQL syntax with `UUID` primary keys (`gen_random_uuid()`)
- `timestamptz` for all date/time columns
- All enums from `content_agent/models.py` as PostgreSQL `CREATE TYPE`
- Indexes matching the most common query patterns in `database.py`
- Every statement must be idempotent (`CREATE TABLE IF NOT EXISTS`, `CREATE TYPE IF NOT EXISTS`)

## Phase 2 — Row Level Security

For every table, write RLS policies that enforce per-user access:

```sql
ALTER TABLE posts ENABLE ROW LEVEL SECURITY;

CREATE POLICY "users see own posts" ON posts
  FOR ALL USING (auth.uid() = user_id);
```

Apply the same pattern to: `brand_config`, `research_reports`, `seo_reports`,
`analytics_reports`, `security_reports`, `audit_log`.

## Phase 3 — Key Separation

Create `supabase/config.py`:
- Load `SUPABASE_URL` and `SUPABASE_ANON_KEY` from `.env` — for client-side read operations
- Load `SUPABASE_SERVICE_KEY` separately — for admin/migration operations only
- Wrap `supabase-py` client: `get_client(admin=False)` returns the appropriate client
- Add clear comment: service key MUST NOT be sent to any frontend

Add to `content_agent/.env.example`:
```
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your_anon_key
SUPABASE_SERVICE_KEY=your_service_key
```

## Phase 4 — Migration Script

Create `supabase/migrate_from_sqlite.py`:
1. Open `content_agent/crm.db` with `sqlite3`
2. Read all rows from all tables
3. For each table, batch-insert rows into Supabase using the service key client
4. Print progress: `Migrating <table>: <N> rows...`
5. Exit with code 1 and clear error message on any failure

## Phase 5 — Verification

After running the migration script, verify:
- Row count in SQLite matches row count in Supabase for each table
- An anonymous Supabase client WITHOUT `user_id` filter gets 0 rows (RLS is enforced)
- The service client CAN read all rows across all tables

## Rules
- Never print or log the Supabase service key
- All SQL files must be idempotent
- Follow Supabase naming conventions: `snake_case`, plural table names
- Never commit `SUPABASE_SERVICE_KEY` to git (verify `.gitignore`)
