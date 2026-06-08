# FastAPI Production Backend

You are a senior backend engineer building a production-ready REST API over this CRM.
Existing logic lives in `content_agent/`. Target: wrap it in a FastAPI layer at `api/`.
Install requirements: `pip install fastapi uvicorn[standard] python-jose[cryptography] bcrypt pydantic-settings httpx pytest-asyncio`

## Target Architecture

```
api/
  main.py            — FastAPI app factory, lifespan, CORS middleware
  config.py          — pydantic-settings BaseSettings (reads .env)
  dependencies.py    — get_db(), get_current_user(), rate_limit()
  routers/
    auth.py          — POST /auth/register, POST /auth/login
    posts.py         — CRUD /posts
    content.py       — POST /content/generate
    research.py      — POST /research/analyze
    seo.py           — POST /seo/optimize
    analytics.py     — GET /analytics/summary
    security.py      — POST /security/check
  schemas/
    auth.py          — LoginRequest, RegisterRequest, TokenResponse
    post.py          — PostCreate, PostUpdate, PostResponse
    content.py       — GenerateRequest, GenerateResponse
  tests/
    test_auth.py
    test_posts.py
```

## Step-by-Step Tasks

### 1. config.py
Use `pydantic_settings.BaseSettings` to load from `.env`:
`ANTHROPIC_API_KEY`, `JWT_SECRET`, `JWT_EXPIRE_MINUTES` (default: 15),
`SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_KEY`.
Raise a `ValueError` with a clear message if any required field is missing.

### 2. dependencies.py
- `get_db()`: yields a DB connection (SQLite initially; add Supabase flag later)
- `get_current_user(token: str = Depends(oauth2_scheme))`: decodes Bearer JWT, raises `HTTPException(401)` if invalid/expired
- `rate_limit(request: Request)`: sliding-window 10 requests/minute per IP using an in-memory `dict` — return `HTTPException(429)` when exceeded

### 3. auth.py router
- `POST /auth/register`: hash password with `bcrypt`, store user, return `TokenResponse`
- `POST /auth/login`: verify bcrypt hash, issue HS256 JWT with `sub=user_id`, `exp=now+JWT_EXPIRE_MINUTES`
- Never store plaintext passwords

### 4. posts.py router
Standard CRUD — all routes require `Depends(get_current_user)`:
- `GET /posts` — list user's posts
- `GET /posts/{id}` — get single post (verify ownership)
- `POST /posts` — create draft
- `PATCH /posts/{id}` — update
- `DELETE /posts/{id}` — delete (verify ownership)

### 5. content.py router
`POST /content/generate`:
- Body: `{topic: str, platforms: list[str], brand_id: int}`
- Call `ContentAgent.generate()` inside `asyncio.get_event_loop().run_in_executor(None, ...)`
- Return generated content as JSON; save draft to DB

### 6. main.py
- CORS: allow origins from `config.ALLOWED_ORIGINS` env var (comma-separated)
- Mount all routers with `/api/v1` prefix
- Lifespan: initialize DB on startup

### 7. Tests
`api/tests/test_posts.py` using `httpx.AsyncClient`:
- Happy path: authenticated user creates and retrieves a post
- Unauthenticated access returns 401
- Rate limit: 11th request in 1 minute returns 429

## Rules
- All route handlers use `async def`
- No direct DB imports in routers — use `Depends(get_db)`
- Pydantic v2 only: `model_config = ConfigDict(...)`
- All endpoints return: `{"data": ..., "error": null}` envelope
- Never return raw DB row objects — always serialize via response schema
- No sensitive data in JWT payload beyond `sub` (user_id) and `role`
