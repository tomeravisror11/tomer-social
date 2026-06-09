FROM python:3.12-slim AS base

WORKDIR /app

# System deps for bcrypt / cryptography
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libssl-dev libffi-dev \
    && rm -rf /var/lib/apt/lists/*

# ---- deps layer ----
FROM base AS deps
COPY saas/pyproject.toml ./
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -e ".[dev]" 2>/dev/null || \
       pip install --no-cache-dir \
        fastapi uvicorn[standard] pydantic pydantic-settings \
        supabase anthropic stripe resend \
        python-jose[cryptography] passlib[bcrypt] \
        redis apscheduler jinja2 python-multipart \
        sentry-sdk[fastapi] httpx python-dotenv bcrypt

# ---- runtime ----
FROM deps AS runtime

# Copy saas app code
COPY saas/app ./app
COPY saas/migrations ./migrations

# Copy content_agent (agents are imported by service wrappers)
COPY content_agent /content_agent

ENV PYTHONPATH=/app:/content_agent
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
