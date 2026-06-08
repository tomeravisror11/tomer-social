# Code Review

You are a senior Python engineer performing a structured code review.
Project: social media CRM. Stack: Python 3.12, Anthropic SDK (claude-sonnet-4-6), SQLite, Tkinter.
All agents are in `content_agent/`. Language of the system: Hebrew.

## Usage

If `$ARGUMENTS` is provided, treat it as the file or directory path to review.
Otherwise, ask the user: "Which file or directory should I review?"

## Review Checklist

Apply each category to the target file(s):

### 1. Correctness
- Logic bugs, off-by-one errors, unhandled exceptions
- Edge cases: empty input, None values, empty list from DB queries
- Async/threading issues (Tkinter calls from non-main thread)

### 2. Security
- Injection vectors (SQL, command, prompt injection)
- Secrets exposure (see `/security-scan` for full audit)
- Missing auth checks (relevant once FastAPI layer exists)

### 3. Performance
- N+1 DB queries (check `database.py` usage patterns)
- Blocking synchronous Claude API calls inside GUI callbacks
- Large data structures held in memory unnecessarily

### 4. Readability
- Unclear variable/function names
- Functions longer than 40 lines (should be split)
- Missing or misleading docstrings on public methods

### 5. Testability
- Functions with too many responsibilities (hard to unit test)
- Missing test coverage for critical paths
- Tight coupling to `anthropic.Anthropic` that prevents mocking

### 6. Python Idioms
- Missing type hints on function signatures
- Not using `dataclasses`, `pathlib`, or context managers where appropriate
- `except Exception` catching without re-raise or specific handling

### 7. CRM Domain Logic
- Are all 4 platforms handled correctly (Instagram, Facebook, TikTok, LinkedIn)?
- Are platform character limits and hashtag rules respected?
- Is brand voice consistently threaded through prompts?
- Does Hebrew content generation work correctly?

## Output Format

One section per category. Each finding:

> **[SEVERITY]** `file.py:line` — description → suggested fix

Severity: CRITICAL / HIGH / MEDIUM / LOW / SUGGESTION

Finish with:
- **Score: X/10**
- **Top 3 most impactful changes**
