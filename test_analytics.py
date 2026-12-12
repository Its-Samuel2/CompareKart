"""Checks for discount classification, landed cost and basket logic."""
import unittest

from src.analytics import classify_row
from src.pricing import landed_cost


PLATFORM = dict(min_order=99.0, free_delivery_above=199.0, delivery_fee=25.0,
                platform_fee=6.0, coupon_pct=0.05, coupon_cap=50.0)


class ClassificationTests(unittest.TestCase):
    def test_genuine_drop(self):
        status = classify_row(-0.12, reference_inflation=0.01, displayed_discount=0.10, persistence=0.8)
        self.assertEqual(status, "Genuine price drop")

    def test_short_promo_is_temporary(self):
        status = classify_row(-0.15, 0.0, 0.15, persistence=0.2)
        self.assertEqual(status, "Temporary promotion")

    def test_inflated_reference_is_misleading(self):
        status = classify_row(-0.01, reference_inflation=0.30, displayed_discount=0.28, persistence=0.1)
        self.assertEqual(status, "Misleading discount")

    def test_promo_with_inflated_reference_but_real_drop_is_not_misleading(self):
        status = classify_row(-0.20, 0.20, 0.35, persistence=0.8)
        self.assertEqual(status, "Genuine price drop")

    def test_increase(self):
        self.assertEqual(classify_row(0.10, 0.0, 0.0, 0.0), "Price increase")

    def test_missing_history(self):
        self.assertEqual(classify_row(float("nan"), 0.0, 0.0, 0.0), "Insufficient history")


class LandedCostTests(unittest.TestCase):
    def test_delivery_waived_above_threshold(self):
        cost = landed_cost(250.0, PLATFORM)
        self.assertEqual(cost.delivery, 0.0)
        self.assertEqual(cost.total, 250.0 + 6.0 - min(12.5, 50.0))

    def test_delivery_charged_below_threshold(self):
        cost = landed_cost(150.0, PLATFORM)
        self.assertEqual(cost.delivery, 25.0)
        self.assertFalse(cost.below_minimum)

    def test_minimum_order_blocks_coupon(self):
        cost = landed_cost(60.0, PLATFORM)
        self.assertTrue(cost.below_minimum)
        self.assertAlmostEqual(cost.minimum_gap, 39.0)
        self.assertEqual(cost.coupon, 0.0)
        self.assertEqual(cost.platform_fee, 0.0)


if __name__ == "__main__":
    unittest.main()
