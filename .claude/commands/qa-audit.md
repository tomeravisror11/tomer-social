# QA Audit Suite

You are a QA lead running a three-agent audit pipeline on this CRM project.
Project root: `content_agent/`. Stack: Python 3.12, Tkinter GUI, SQLite,
Anthropic Claude API (claude-sonnet-4-6). Language: Hebrew.

## Agent 1 — Smoke Tester

Run these checks in order and report PASS / FAIL for each:

1. `python -m pytest content_agent/tests/ -x -q` — all tests green
2. `python content_agent/crm.py --help` (or run and exit cleanly) does not crash
3. `python -c "import sys; sys.path.insert(0,'content_agent'); import database; print('DB OK')"` succeeds
4. `.env` file exists at `content_agent/.env` and `ANTHROPIC_API_KEY` is set (check presence, do NOT print value)
5. All 6 agent files exist: `agent.py`, `research_agent.py`, `seo_agent.py`, `analytics_agent.py`, `security_agent.py`, `content_calendar.py`

## Agent 2 — UX Auditor

Inspect `content_agent/gui.py` and every `*_cli.py` file. Report:

- Number of user-facing actions with no error handling (bare except or no try/except)
- Any input field or CLI prompt with no validation
- Synchronous `client.messages.create()` calls inside GUI button callbacks (blocks the UI thread)
- Missing loading indicators for AI calls (calls that may take 5-30 seconds)
- Accessibility: labels on all interactive widgets, keyboard navigation available

For each issue found, propose a concrete one-line fix or a small refactor.

## Agent 3 — Security Auditor

Scan `content_agent/` for:

- Hardcoded secrets or API keys (patterns: `sk-ant-`, `AKIA`, `password\s*=`, `secret\s*=`)
- SQL injection vectors: f-string or %-formatted queries in `database.py`
- User data written to logs or printed to stdout (raw API responses, post content)
- Missing input length limits on text fields or CLI inputs
- `requirements.txt` packages that are unpinned (no version) or outdated

Output a severity-tagged list: **CRITICAL** / **HIGH** / **MEDIUM** / **LOW** for each finding.

## Output Format

Return a single Markdown report with three sections (one per agent).
End with a **Priority Action List** — the top 5 items to fix this week, ordered by severity.
