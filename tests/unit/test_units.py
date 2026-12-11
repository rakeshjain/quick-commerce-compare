"""Unit tests for unit normalization."""

import pytest

from qcompare.core.units import UnitNormalizer


class TestUnitNormalizer:
    """Tests for UnitNormalizer."""

    @pytest.fixture
    def normalizer(self):
        return UnitNormalizer()

    def test_parse_weight_grams(self, normalizer):
        result = normalizer.parse_quantity("500g")
        assert result == (500.0, "g")

    def test_parse_weight_kilograms(self, normalizer):
        result = normalizer.parse_quantity("1kg")
        assert result == (1.0, "kg")

    def test_parse_volume_liters(self, normalizer):
        result = normalizer.parse_quantity("1L")
        assert result == (1.0, "l")

    def test_parse_volume_milliliters(self, normalizer):
        result = normalizer.parse_quantity("500ml")
        assert result == (500.0, "ml")

    def test_parse_count_pieces(self, normalizer):
        result = normalizer.parse_quantity("6pcs")
        assert result == (6.0, "pcs")

    def test_parse_none(self, normalizer):
        assert normalizer.parse_quantity(None) is None
        assert normalizer.parse_quantity("") is None
        assert normalizer.parse_quantity("invalid") is None

    def test_normalize_grams(self, normalizer):
        result = normalizer.normalize("500g")
        assert result is not None
        assert result.base_unit == "grams"
        assert result.amount == 500.0
        assert result.original_unit == "g"
        assert result.original_amount == 500.0

    def test_normalize_kilograms(self, normalizer):
        result = normalizer.normalize("1kg")
        assert result is not None
        assert result.base_unit == "grams"
        assert result.amount == 1000.0
        assert result.original_unit == "kg"
        assert result.original_amount == 1.0

    def test_normalize_liters(self, normalizer):
        result = normalizer.normalize("1L")
        assert result is not None
        assert result.base_unit == "milliliters"
        assert result.amount == 1000.0

    def test_normalize_milliliters(self, normalizer):
        result = normalizer.normalize("500ml")
        assert result is not None
        assert result.base_unit == "milliliters"
        assert result.amount == 500.0

    def test_normalize_count(self, normalizer):
        result = normalizer.normalize("6pcs")
        assert result is not None
        assert result.base_unit == "count"
        assert result.amount == 6.0

    def test_unit_price_grams(self, normalizer):
        # 500g for ₹68 = ₹0.136 per gram
        price = normalizer.unit_price(68, "500g")
        assert price is not None
        assert abs(price - 0.136) < 0.001

    def test_unit_price_liters(self, normalizer):
        # 1L for ₹68 = ₹0.068 per ml
        price = normalizer.unit_price(68, "1L")
        assert price is not None
        assert abs(price - 0.068) < 0.001

    def test_unit_price_count(self, normalizer):
        # 12pcs for ₹72 = ₹6 per piece
        price = normalizer.unit_price(72, "12pcs")
        assert price is not None
        assert price == 6.0

    def test_are_compatible_same_base(self, normalizer):
        assert normalizer.are_compatible("500g", "1kg") is True
        assert normalizer.are_compatible("500ml", "1L") is True
        assert normalizer.are_compatible("6pcs", "12pcs") is True

    def test_are_compatible_different_base(self, normalizer):
        assert normalizer.are_compatible("500g", "500ml") is False
        assert normalizer.are_compatible("1kg", "6pcs") is False

    def test_format_normalized(self, normalizer):
        from qcompare.core.models import NormalizedUnit
        n = NormalizedUnit(base_unit="grams", amount=500, original_unit="g", original_amount=500)
        assert normalizer.format_normalized(n) == "500 g"

        n = NormalizedUnit(base_unit="grams", amount=1000, original_unit="kg", original_amount=1)
        assert normalizer.format_normalized(n) == "1.00 kg"

        n = NormalizedUnit(base_unit="milliliters", amount=1000, original_unit="L", original_amount=1)
        assert normalizer.format_normalized(n) == "1.00 L"

        n = NormalizedUnit(base_unit="count", amount=6, original_unit="pcs", original_amount=6)
        assert normalizer.format_normalized(n) == "6 count"
