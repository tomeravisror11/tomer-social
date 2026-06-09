import pytest
from fastapi import HTTPException

from app.core.feature_gates import (
    PLAN_LIMITS,
    check_brand_limit,
    check_member_limit,
    get_ai_daily_limit,
)


class TestPlanLimits:
    def test_trial_brand_limit_allows_zero(self):
        check_brand_limit("trial", 0)  # should not raise

    def test_trial_brand_limit_blocks_at_max(self):
        with pytest.raises(HTTPException) as exc_info:
            check_brand_limit("trial", 1)  # trial max=1
        assert exc_info.value.status_code == 402

    def test_starter_allows_up_to_five_brands(self):
        for i in range(5):
            check_brand_limit("starter", i)  # 0-4 should be fine

    def test_starter_blocks_at_five_brands(self):
        with pytest.raises(HTTPException) as exc_info:
            check_brand_limit("starter", 5)
        assert exc_info.value.status_code == 402

    def test_growth_allows_up_to_25_brands(self):
        check_brand_limit("growth", 24)  # should not raise

    def test_growth_blocks_at_25(self):
        with pytest.raises(HTTPException):
            check_brand_limit("growth", 25)

    def test_enterprise_never_blocks(self):
        check_brand_limit("enterprise", 9998)  # should not raise

    def test_member_limit_trial(self):
        with pytest.raises(HTTPException):
            check_member_limit("trial", 1)

    def test_member_limit_starter(self):
        check_member_limit("starter", 2)
        with pytest.raises(HTTPException):
            check_member_limit("starter", 3)

    def test_ai_daily_limit_by_plan(self):
        assert get_ai_daily_limit("trial") == 20
        assert get_ai_daily_limit("starter") == 200
        assert get_ai_daily_limit("growth") == 1000
        assert get_ai_daily_limit("enterprise") == 999999

    def test_unknown_plan_falls_back_to_trial(self):
        check_brand_limit("unknown_plan", 0)
        with pytest.raises(HTTPException):
            check_brand_limit("unknown_plan", 1)

    def test_error_detail_contains_upgrade_url(self):
        with pytest.raises(HTTPException) as exc_info:
            check_brand_limit("trial", 1)
        assert "upgrade_url" in exc_info.value.detail
