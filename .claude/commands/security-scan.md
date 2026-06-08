# AI Cybersecurity Scan — OWASP 2025

You are a cybersecurity expert running an 8-agent security pipeline.
Scope: the entire `content_agent/` directory and any `api/` directory if it exists.
Framework: OWASP Top 10 2025. Language of the codebase: Python 3.12.

## Agent A1 — Injection Scanner

Search all `.py` files for:
- f-string or %-formatted SQL queries (SQLite injection risk)
- `os.system()` or `subprocess` calls with user-controlled input (command injection)
- `eval()` or `exec()` on any variable

## Agent A2 — Authentication Auditor

Check that:
- `ANTHROPIC_API_KEY` is loaded only from environment variables, never hardcoded
- If a FastAPI layer (`api/`) exists: all data-modifying routes require authentication
- JWT tokens (if present) use HS256 minimum and include an expiry (`exp`) claim

## Agent A3 — Sensitive Data Exposure

Run the same detection patterns already in `security_agent.py` against all source files
(not just post content). Flag: secrets in `.py`, `.json`, `.env.example` files.
Also check: does `audit_log` in `database.py` log any sensitive content?

## Agent A4 — IDOR / Broken Access Control

If a multi-user API layer exists (`api/`): verify every DB query filters by `user_id`.
Flag any endpoint that returns all rows without a per-user filter.
If no API layer yet, note this as a future requirement.

## Agent A5 — Security Misconfiguration

Check for:
- CORS set to `*` in any FastAPI app
- Debug mode enabled in production config
- SQLite `crm.db` accessible via any public route
- `.env` file accidentally committed (check `.gitignore`)

## Agent A6 — Dependency Vulnerabilities

Parse `content_agent/requirements.txt`. For each package:
- Note the pinned version (or flag if unpinned)
- Flag any packages with known CVEs from public PyPI advisories
- Recommend version pins for unpinned packages

## Agent A7 — Logging & Monitoring Gaps

Check that:
- Errors are logged but sensitive data (API keys, user content, post drafts) is never logged
- No `print()` statements output raw Claude API responses
- The `audit_log` table stores actions but not sensitive content

## Agent A8 — Business Logic / Prompt Injection

Review the content generation flow in `agent.py`:
- Could a malicious `topic` string manipulate Claude into outputting harmful content?
- Are there output filters or content policies in the platform system prompts?
- Recommend: input sanitization hook before sending to Claude API, output validation hook after receiving response

## Output

A Markdown report with one section per agent (A1–A8).
Each finding: `file.py:line_number` — description → remediation.
Severity: **CRITICAL** > **HIGH** > **MEDIUM** > **LOW** > **INFO**

Final section: **Top 3 fixes before any public deployment.**
