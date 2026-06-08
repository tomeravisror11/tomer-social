# Social Media CRM — Project Guide

## Overview

A multi-agent CRM system for social media marketing built in Python 3.12.
All source lives in `content_agent/`. Language of all user-facing output: **Hebrew**.
Model: `claude-sonnet-4-6` (hardcoded in every agent as `MODEL = "claude-sonnet-4-6"`).

---

## Entry Points

| Command | What it does |
|---------|-------------|
| `python content_agent/crm.py` | Main CLI hub (menu-driven) |
| `python content_agent/gui.py` | Tkinter GUI |
| `python content_agent/planner_cli.py` | Feature planner standalone |

---

## Agent Architecture

Every agent follows this exact pattern — **do not deviate**:

```
content_agent/
  <name>_agent.py   — class with __init__(api_key) and main method
  <name>_report.py  — @dataclass report with to_dict() / print()
  <name>_cli.py     — standalone CLI (loads .env, argparse or interactive)
```

### All Agents

| Agent | Class | Main Method | Report |
|-------|-------|-------------|--------|
| Content | `ContentAgent` | `.generate(topic, platforms)` | `ContentResult` |
| Research | `ResearchAgent` | `.research(industry, topic, ...)` | `ResearchReport` |
| SEO | `SEOAgent` | `.analyze(topic, industry, platforms)` | `SEOReport` |
| Analytics | `AnalyticsAgent` | `.generate_report()` | `AnalyticsReport` |
| Security | `SecurityAgent` | `.scan_posts(posts)` | `SecurityReport` |
| Calendar | — | `ContentCalendar` class | — |
| **Planner** | `PlannerAgent` | `.plan(feature_description, ...)` | `PlannerReport` |

### PlannerAgent (master orchestrator)

`planner_agent.py` — The planner coordinates all other agents:
- Accepts a feature description in free text (Hebrew)
- Automatically invokes ResearchAgent + SEOAgent + SecurityAgent for context
- Sends full context to Claude and gets back a structured `PlannerReport`
- Saves the plan to `planner_reports` table in SQLite

**Use the planner before building any new feature.** Always plan first.

---

## Database

**File:** `content_agent/crm.db` (SQLite)

| Table | Purpose |
|-------|---------|
| `posts` | Draft / scheduled / published posts |
| `research_reports` | Market research results |
| `seo_reports` | SEO & hashtag analyses |
| `brand_config` | Active brand voice (single row) |
| `post_metrics` | Post performance data |
| `audit_log` | All system actions (append-only) |
| `planner_reports` | Feature implementation plans |

All schema is in `content_agent/database.py` (`SCHEMA` constant).
Always use `db.log_action()` when a significant action occurs.

---

## Platforms

`content_agent/platforms/`: `instagram.py`, `facebook.py`, `tiktok.py`, `linkedin.py`
Each exports: `SYSTEM_PROMPT` constant + `build_prompt(topic, brand_voice_str)` function.

---

## Claude Code Skills

Use these slash commands during development:

### Quality & Audit
| Skill | When to use |
|-------|-------------|
| `/qa-audit` | Before any release; after major changes |
| `/security-scan` | Before adding any user-facing input; before deployment |
| `/code-review <file>` | After writing a new file or making significant changes |

### Building
| Skill | When to use |
|-------|-------------|
| `/plan-feature` | **Always run first** when adding a new feature |
| `/add-agent <description>` | When adding a new CRM agent |
| `/db-migrate` | When the SQLite schema needs a change |
| `/tdd` | When building with test-first approach |

### Future infrastructure
| Skill | When to use |
|-------|-------------|
| `/supabase-migrate` | When ready to migrate from SQLite to Supabase |
| `/fastapi-scaffold` | When building the REST API layer |
| `/ui-test` | After FastAPI is running — E2E browser tests |
| `/realtime` | After FastAPI + Supabase — WebSocket features |

---

## Development Workflow

### Adding a new feature
1. Run `/plan-feature` — describe the feature; the planner runs sub-agents and produces a plan
2. Review the plan — check phases, files, DB changes, security notes
3. Use `/add-agent` if a new agent is needed
4. Use `/db-migrate` if schema changes are needed
5. Run `/code-review` on every new file
6. Run `/qa-audit` when done to verify no regressions

### Adding a new platform
1. Create `content_agent/platforms/<platform>.py` with `SYSTEM_PROMPT` + `build_prompt()`
2. Add the platform key to `PLATFORMS` dict in `agent.py`
3. Update all agent system prompts that reference platform lists

### Updating brand voice
- Brand config is stored in `brand_config` table (single row)
- Load with `db.load_brand()`, save with `db.save_brand(brand)`
- `DEFAULT_BRAND_VOICE` in `brand_voice.py` is the fallback

---

## Environment

```
content_agent/.env
  ANTHROPIC_API_KEY=sk-ant-...
```

No other external dependencies. Future additions (when built):
```
  SUPABASE_URL=...
  SUPABASE_ANON_KEY=...
  SUPABASE_SERVICE_KEY=...
  JWT_SECRET=...
```

---

## Key Conventions

- `MODEL = "claude-sonnet-4-6"` — defined at module level in every agent
- All agent system prompts are `ALL_CAPS_CONSTANTS` at module level
- All DB queries go through `database.py` — never inline SQL elsewhere
- Errors: raise exceptions with clear messages, never `print()` for errors
- All user-facing text (CLI output, GUI labels) must be in Hebrew
- Every significant action must be logged: `db.log_action(entity_type, action, details)`
