from decimal import Decimal

import pytest

from cartkit import cart_total, line_total, tier_for


class TestTierBoundaries:
    def test_below_first_tier(self):
        assert tier_for(5) == Decimal("0.00")

    def test_exactly_at_tier_threshold(self):
        # Reaching 10 units should earn the 5% tier.
        assert tier_for(10) == Decimal("0.05")

    def test_just_past_tier_threshold(self):
        assert tier_for(11) == Decimal("0.05")

    def test_exactly_at_top_tier(self):
        assert tier_for(100) == Decimal("0.20")


class TestRounding:
    def test_half_cent_rounds_up(self):
        # 2.675 must round up to 2.68, not down via banker's rounding.
        assert line_total(0.535, 5) == 2.68

    def test_plain_multiplication(self):
        assert line_total(2.50, 4) == 10.00


class TestCartTotal:
    def test_sums_lines(self):
        assert cart_total([(2.50, 4), (1.00, 2)]) == 12.00
