"""Unit checks for pack parsing, SKU identity and unit pricing."""
import unittest

from src.normalization import normalize_sku, parse_pack, unit_price, unit_price_per_100


class PackTests(unittest.TestCase):
    def test_grams(self):
        pack = parse_pack("500 g")
        self.assertEqual(pack.total_qty, 500)
        self.assertEqual(pack.unit, "g")

    def test_multipack(self):
        pack = parse_pack("12 x 70 g")
        self.assertEqual(pack.total_qty, 840)
        self.assertEqual(pack.count, 12)

    def test_litre_to_ml(self):
        self.assertEqual(parse_pack("1 L").total_qty, 1000)

    def test_tablets(self):
        pack = parse_pack("15 tablets")
        self.assertEqual(pack.unit, "count")
        self.assertEqual(pack.total_qty, 15)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            parse_pack("family pack")


class UnitPriceTests(unittest.TestCase):
    def test_per_kg(self):
        self.assertAlmostEqual(unit_price(160, 1000, "g"), 160.0)
        self.assertAlmostEqual(unit_price(80, 500, "g"), 160.0)

    def test_per_litre(self):
        self.assertAlmostEqual(unit_price(60, 500, "ml"), 120.0)

    def test_per_piece(self):
        self.assertAlmostEqual(unit_price(210, 3, "count"), 70.0)

    def test_per_100(self):
        self.assertAlmostEqual(unit_price_per_100(80, 500, "g"), 16.0)

    def test_zero_qty_rejected(self):
        with self.assertRaises(ValueError):
            unit_price(10, 0, "g")


class IdentityTests(unittest.TestCase):
    def test_variants_do_not_collide(self):
        a = normalize_sku("Amul", "Milk", "Toned", "500 ml")
        b = normalize_sku("Amul", "Milk", "Full cream", "500 ml")
        self.assertNotEqual(a, b)

    def test_same_product_same_key(self):
        a = normalize_sku("Amul", "Taaza Toned Milk", "Toned, pouch", "500 ml")
        b = normalize_sku("amul", "taaza toned milk", "toned pouch", "500ml")
        self.assertEqual(a, b)

    def test_pack_changes_key(self):
        a = normalize_sku("Fortune", "Oil", "Refined", "1 L")
        b = normalize_sku("Fortune", "Oil", "Refined", "5 L")
        self.assertNotEqual(a, b)


if __name__ == "__main__":
    unittest.main()
