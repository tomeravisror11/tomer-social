import os
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from jose import jwt

os.environ.setdefault("ANTHROPIC_API_KEY", "test-key")
os.environ.setdefault("SUPABASE_URL", "https://test.supabase.co")
os.environ.setdefault("SUPABASE_ANON_KEY", "test-anon")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "test-service")
os.environ.setdefault("JWT_SECRET", "test-jwt-secret-32-chars-long-xx")

from app.config import Settings
from app.core.auth_service import build_jwt, hash_password, make_tenant_slug, verify_password


@pytest.fixture
def settings():
    return Settings(
        ANTHROPIC_API_KEY="test",
        SUPABASE_URL="https://x.supabase.co",
        SUPABASE_ANON_KEY="anon",
        SUPABASE_SERVICE_KEY="service",
        JWT_SECRET="super-secret-key-for-testing-32x",
        JWT_EXPIRE_MINUTES=60,
    )


class TestPasswordHashing:
    def test_hash_is_not_plaintext(self):
        h = hash_password("mypassword")
        assert h != "mypassword"
        assert h.startswith("$2b$")

    def test_verify_correct_password(self):
        h = hash_password("correct")
        assert verify_password("correct", h) is True

    def test_verify_wrong_password(self):
        h = hash_password("correct")
        assert verify_password("wrong", h) is False


class TestSlugify:
    def test_basic_slugify(self):
        assert make_tenant_slug("Acme Corp") == "acme-corp"

    def test_special_chars_removed(self):
        assert make_tenant_slug("My Company! Ltd.") == "my-company-ltd"

    def test_max_50_chars(self):
        long_name = "A" * 100
        result = make_tenant_slug(long_name)
        assert len(result) <= 50

    def test_empty_name_fallback(self):
        result = make_tenant_slug("")
        assert result == "tenant"


class TestBuildJWT:
    def test_jwt_contains_required_claims(self, settings):
        user_id = uuid4()
        tenant_id = uuid4()
        token, expires_in = build_jwt(
            settings, user_id=user_id, tenant_id=tenant_id,
            role="owner", email="test@test.com",
        )
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        assert payload["sub"] == str(user_id)
        assert payload["tenant_id"] == str(tenant_id)
        assert payload["role"] == "owner"
        assert payload["email"] == "test@test.com"

    def test_jwt_does_not_contain_password(self, settings):
        token, _ = build_jwt(
            settings, user_id=uuid4(), tenant_id=uuid4(),
            role="member", email="x@y.com",
        )
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        assert "password" not in payload
        assert "hashed_password" not in payload

    def test_trial_ends_at_included_when_provided(self, settings):
        trial_ends = datetime.now(timezone.utc) + timedelta(days=14)
        token, _ = build_jwt(
            settings, user_id=uuid4(), tenant_id=uuid4(),
            role="owner", email="x@y.com", trial_ends_at=trial_ends,
        )
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        assert "trial_ends_at" in payload

    def test_expires_in_matches_setting(self, settings):
        _, expires_in = build_jwt(
            settings, user_id=uuid4(), tenant_id=uuid4(),
            role="member", email="x@y.com",
        )
        assert expires_in == settings.JWT_EXPIRE_MINUTES * 60
