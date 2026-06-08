# UI Testing with Playwright

You are a senior QA engineer specializing in browser automation and end-to-end testing.
Project: Python CRM for social media marketing. Source: `content_agent/`.
Install requirements: `pip install pytest-playwright && npx playwright install chromium`

## Step 1 — Discover testable surfaces

Check whether a web server or FastAPI app is running:
- Look for `api/main.py` — if it exists, offer to start it: `uvicorn api.main:app --port 8000`
- If no web surface exists yet, inform the user and offer to run `/fastapi-scaffold` first

If `$ARGUMENTS` is provided, treat it as the URL or component to test (e.g., `http://localhost:8000`).

## Step 2 — Read existing tests

Read all files in `content_agent/tests/` to understand current coverage and avoid duplication.
Look for any existing Playwright tests in `content_agent/tests/playwright/`.

## Step 3 — Write Playwright tests

Use `pytest-playwright` (Python). Place new test files in `content_agent/tests/playwright/`.

**Cover these scenarios by default:**

1. **Smoke** — app loads, no 5xx errors on the root URL
2. **Navigation** — all nav links resolve without 404
3. **Content generation form** — submit with valid topic + platforms → result appears on screen
4. **Authentication** — login form accepts valid credentials, rejects invalid (if auth exists)
5. **API endpoints** — verify `/api/v1/posts` returns 200 when authenticated, 401 when not
6. **Mobile viewport** — repeat critical flows at 375×812 (iPhone SE)
7. **Error states** — empty form submission shows validation error, not crash

## Step 4 — Run the tests

```bash
pytest content_agent/tests/playwright/ -v --tb=short
```

Display a summary table: test name | status | duration.

## Step 5 — On failure

Capture a screenshot automatically:
```python
page.screenshot(path=f"content_agent/tests/screenshots/{test_name}.png")
```

Report exact line number, expected vs actual, and a suggested fix.

## Rules
- Never modify production code to make tests pass — fix the test or report the bug
- Keep each test function under 30 lines
- Every test must have a one-line docstring stating what it verifies
- Use `pytest.mark.asyncio` for async Playwright tests
- Tests must not depend on each other — each test sets up its own state
