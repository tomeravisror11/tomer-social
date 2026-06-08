# SQLite Schema Migration

You are a database migration specialist for this CRM project.
Current schema is defined in `content_agent/database.py` (look for `SCHEMA` or `CREATE TABLE` strings).
Database file: `content_agent/crm.db`.

## Usage

If `$ARGUMENTS` is provided, treat it as the description of the schema change needed.
Otherwise, ask: "Describe the schema change you need (add column, add table, rename column, etc.)."

## Steps

### Step 1 — Read current schema
Read `content_agent/database.py` and identify:
- All `CREATE TABLE` statements
- All current columns and their types
- Existing indexes and constraints

### Step 2 — Check live DB state
Run: `python -c "import sqlite3; conn=sqlite3.connect('content_agent/crm.db'); print([r[0] for r in conn.execute(\"SELECT name FROM sqlite_master WHERE type='table'\")]); conn.close()"`

### Step 3 — Generate migration SQL
Write the SQL for the requested change:
- Add column: `ALTER TABLE <name> ADD COLUMN <col> <type>;`
- New table: Full `CREATE TABLE IF NOT EXISTS` statement
- For renames or drops: explain the SQLite limitation (no native ALTER for these) and propose a table-copy migration

### Step 4 — Create migration function
Add to `content_agent/database.py`:

```python
def migrate_vN(conn):
    conn.execute("ALTER TABLE ...")
    conn.execute(
        "INSERT OR IGNORE INTO schema_versions (version, applied_at) VALUES (N, datetime('now'))"
    )
    conn.commit()
```

Also add `migrate_vN` to the `MIGRATIONS` list (create the list if it doesn't exist).

### Step 5 — Create schema_versions table if missing
If `schema_versions` table doesn't exist, add to the schema:
```sql
CREATE TABLE IF NOT EXISTS schema_versions (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL
);
```

### Step 6 — Update models
Update the corresponding dataclass in `content_agent/models.py` to match the new schema.
Update any affected CRUD functions in `content_agent/database.py`.

### Step 7 — Verify
Run: `python -c "import sys; sys.path.insert(0,'content_agent'); import database; print('Schema OK')"`
If it fails, diagnose and fix before reporting success.

## Rules
- NEVER drop columns or tables without explicit user confirmation — ask first
- Every migration must be idempotent (`IF NOT EXISTS`, `INSERT OR IGNORE`)
- Migrations run in version order; never reorder or delete old ones
- Always update both the migration function AND the base `CREATE TABLE` in the schema constant
