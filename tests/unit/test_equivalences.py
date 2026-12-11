"""Unit tests for product equivalences in qcompare."""

import pytest

from qcompare.core.matching import MatchConfidence, ProductMatcher
from qcompare.core.models import GroceryItem, Preference, ProductEquivalence


class TestProductEquivalences:
    """Tests for product equivalence matching functionality."""

    @pytest.fixture
    def sample_products_fake(self):
        return [
            {"id": "amul-milk-1l", "name": "Amul Milk 1L", "brand": "Amul", "price": 68, "size": "1L"},
            {"id": "amul-milk-500ml", "name": "Amul Milk 500ml", "brand": "Amul", "price": 36, "size": "500ml"},
            {"id": "mother-dairy-milk-1l", "name": "Mother Dairy Milk 1L", "brand": "Mother Dairy", "price": 66, "size": "1L"},
            {"id": "nestle-milk-1l", "name": "Nestle Milk 1L", "brand": "Nestle", "price": 70, "size": "1L"},
        ]

    @pytest.fixture
    def sample_products_zepto(self):
        return [
            {"id": "zepto-amul-milk-1l", "name": "Amul Milk 1L", "brand": "Amul", "price": 67, "size": "1L"},
            {"id": "zepto-mother-dairy-milk-1l", "name": "Mother Dairy Milk 1L", "brand": "Mother Dairy", "price": 65, "size": "1L"},
        ]

    @pytest.fixture
    def matcher(self):
        return ProductMatcher()

    def test_equivalence_match_override_fuzzy(self, matcher, sample_products_fake):
        """Equivalence should override fuzzy matching."""
        eq = ProductEquivalence(
            canonical_name="Milk 1L",
            provider_products={"fake": "mother-dairy-milk-1l"},
            brand="Amul",
            size="1L",
        )
        matcher.equivalences["milk 1l"] = eq

        item = GroceryItem(name="Milk 1L", brand="Amul", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products_fake)

        assert result is not None
        assert result.matched_via == "equivalence"
        assert result.confidence == MatchConfidence.EXACT
        assert result.score == 1.0
        assert result.needs_review is False
        assert result.product_id == "mother-dairy-milk-1l"

    def test_equivalence_different_brand(self, matcher, sample_products_fake):
        """Equivalence should work even when brand differs from item brand."""
        eq = ProductEquivalence(
            canonical_name="Milk 1L",
            provider_products={"fake": "nestle-milk-1l"},
            brand="Amul",  # Item brand is Amul, equivalence maps to Nestle
            size="1L",
        )
        matcher.equivalences["milk 1l"] = eq

        item = GroceryItem(name="Milk 1L", brand="Amul", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products_fake)

        assert result is not None
        assert result.matched_via == "equivalence"
        assert result.product_id == "nestle-milk-1l"

    def test_equivalence_without_brand_in_item(self, matcher, sample_products_fake):
        """Equivalence should work when item has no brand."""
        eq = ProductEquivalence(
            canonical_name="Milk 1L",
            provider_products={"fake": "nestle-milk-1l"},
            size="1L",
        )
        matcher.equivalences["milk 1l"] = eq

        item = GroceryItem(name="Milk 1L", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products_fake)

        assert result is not None
        assert result.matched_via == "equivalence"
        assert result.product_id == "nestle-milk-1l"

    def test_equivalence_provider_specific(self, matcher, sample_products_fake, sample_products_zepto):
        """Equivalence should map different products for different providers."""
        eq = ProductEquivalence(
            canonical_name="Milk 1L",
            provider_products={
                "fake": "mother-dairy-milk-1l",
                "zepto": "zepto-amul-milk-1l",
            },
            size="1L",
        )
        matcher.equivalences["milk 1l"] = eq

        item = GroceryItem(name="Milk 1L", brand="Amul", size="1L", quantity=1)

        # Test fake provider
        result_fake = matcher.match(item, "fake", sample_products_fake)
        assert result_fake is not None
        assert result_fake.product_id == "mother-dairy-milk-1l"

        # Test zepto provider
        result_zepto = matcher.match(item, "zepto", sample_products_zepto)
        assert result_zepto is not None
        assert result_zepto.product_id == "zepto-amul-milk-1l"

    def test_equivalence_no_mapping_for_provider(self, matcher, sample_products_fake):
        """Equivalence without mapping for provider should fall back to fuzzy."""
        eq = ProductEquivalence(
            canonical_name="Milk 1L",
            provider_products={"zepto": "zepto-amul-milk-1l"},  # No fake mapping
            size="1L",
        )
        matcher.equivalences["milk 1l"] = eq

        item = GroceryItem(name="Milk 1L", brand="Amul", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products_fake)

        assert result is not None
        # Should use fuzzy matching, not equivalence
        assert result.matched_via == "fuzzy"
        assert result.product_id in ("amul-milk-1l", "mother-dairy-milk-1l", "nestle-milk-1l")

    def test_equivalence_case_insensitive_canonical(self, matcher, sample_products_fake):
        """Equivalence canonical name matching should be case insensitive."""
        eq = ProductEquivalence(
            canonical_name="Milk 1L",
            provider_products={"fake": "mother-dairy-milk-1l"},
            size="1L",
        )
        matcher.equivalences["milk 1l"] = eq

        # Test different cases
        for name in ["Milk 1L", "milk 1l", "MILK 1L", "Milk 1l"]:
            item = GroceryItem(name=name, brand="Amul", size="1L", quantity=1)
            result = matcher.match(item, "fake", sample_products_fake)

            assert result is not None
            assert result.matched_via == "equivalence"
            assert result.product_id == "mother-dairy-milk-1l"

    def test_equivalence_priority_over_fuzzy(self, matcher, sample_products_fake):
        """Equivalence should take priority even when exact fuzzy match exists."""
        eq = ProductEquivalence(
            canonical_name="Amul Milk 1L",
            provider_products={"fake": "mother-dairy-milk-1l"},  # Map to different product
            size="1L",
        )
        matcher.equivalences["amul milk 1l"] = eq

        item = GroceryItem(name="Amul Milk 1L", brand="Amul", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products_fake)

        assert result is not None
        assert result.matched_via == "equivalence"
        # Should match Mother Dairy despite exact Amul match being available
        assert result.product_id == "mother-dairy-milk-1l"

    def test_multiple_equivalences(self, matcher, sample_products_fake):
        """Multiple equivalences should work independently."""
        eq1 = ProductEquivalence(
            canonical_name="Milk 1L",
            provider_products={"fake": "mother-dairy-milk-1l"},
            size="1L",
        )
        eq2 = ProductEquivalence(
            canonical_name="Bread 400g",
            provider_products={"fake": "bread-brown-400g"},
            size="400g",
        )
        matcher.equivalences["milk 1l"] = eq1
        matcher.equivalences["bread 400g"] = eq2

        # Test milk equivalence
        milk_item = GroceryItem(name="Milk 1L", brand="Amul", size="1L", quantity=1)
        milk_result = matcher.match(milk_item, "fake", sample_products_fake)
        assert milk_result.matched_via == "equivalence"
        assert milk_result.product_id == "mother-dairy-milk-1l"

    def test_equivalence_with_brand_strict(self, matcher, sample_products_fake):
        """Equivalence should override brand strictness (FR-025)."""
        prefs = Preference(brand_strictness={"milk": True})
        matcher = ProductMatcher(preferences=prefs)

        eq = ProductEquivalence(
            canonical_name="Milk 1L",
            provider_products={"fake": "mother-dairy-milk-1l"},
            brand="Amul",  # Different from target brand
            size="1L",
        )
        matcher.equivalences["milk 1l"] = eq

        item = GroceryItem(name="Milk 1L", brand="Amul", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products_fake)

        assert result is not None
        assert result.matched_via == "equivalence"
        assert result.product_id == "mother-dairy-milk-1l"

    def test_equivalence_exact_confidence(self, matcher, sample_products_fake):
        """Equivalence matches should always have EXACT confidence."""
        eq = ProductEquivalence(
            canonical_name="Milk 1L",
            provider_products={"fake": "mother-dairy-milk-1l"},
            size="1L",
        )
        matcher.equivalences["milk 1l"] = eq

        item = GroceryItem(name="Milk 1L", brand="Amul", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products_fake)

        assert result is not None
        assert result.confidence == MatchConfidence.EXACT
        assert result.score == 1.0
        assert result.needs_review is False


class TestEquivalenceLoading:
    """Tests for equivalence loading from config."""

    def test_load_equivalences_empty_file(self, tmp_path):
        """Loading from non-existent file should return empty dict."""
        import qcompare.config as config_module
        from qcompare.config import load_equivalences

        original = config_module.MATCHES_FILE
        config_module.MATCHES_FILE = tmp_path / "matches.yaml"

        try:
            result = load_equivalences()
            assert result == {}
        finally:
            config_module.MATCHES_FILE = original

    def test_load_equivalences_valid_yaml(self, tmp_path):
        """Loading from valid YAML should return parsed equivalences."""
        import qcompare.config as config_module
        from qcompare.config import load_equivalences

        matches_file = tmp_path / "matches.yaml"
        matches_file.write_text("""
equivalences:
  - canonical_name: "Milk 1L"
    provider_products:
      fake: "mother-dairy-milk-1l"
    brand: "Amul"
    size: "1L"
""")

        original = config_module.MATCHES_FILE
        config_module.MATCHES_FILE = matches_file

        try:
            result = load_equivalences()
            assert len(result) == 1
            eq = result["milk 1l"]
            assert eq.canonical_name == "Milk 1L"
            assert eq.provider_products["fake"] == "mother-dairy-milk-1l"
        finally:
            config_module.MATCHES_FILE = original

    def test_save_and_load_equivalences(self, tmp_path):
        """Saving and loading equivalences should round-trip correctly."""
        import qcompare.config as config_module
        from qcompare.config import (
            add_equivalence,
            load_equivalences,
            remove_equivalence,
        )

        matches_file = tmp_path / "matches.yaml"
        original = config_module.MATCHES_FILE
        config_module.MATCHES_FILE = matches_file

        try:
            eq = ProductEquivalence(
                canonical_name="Milk 1L",
                provider_products={"fake": "mother-dairy-milk-1l"},
                brand="Amul",
                size="1L",
            )
            add_equivalence(eq)

            loaded = load_equivalences()
            assert len(loaded) == 1
            assert loaded["milk 1l"].canonical_name == "Milk 1L"

            # Remove
            result = remove_equivalence("Milk 1L")
            assert result is True

            loaded = load_equivalences()
            assert len(loaded) == 0
        finally:
            config_module.MATCHES_FILE = original


class TestEquivalenceEdgeCases:
    """Edge case tests for product equivalences."""

    def test_equivalence_empty_provider_products(self, matcher, sample_products_fake):
        """Equivalence with empty provider_products should be ignored."""
        eq = ProductEquivalence(
            canonical_name="Milk 1L",
            provider_products={},
            size="1L",
        )
        matcher.equivalences["milk 1l"] = eq

        item = GroceryItem(name="Milk 1L", brand="Amul", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products_fake)

        # Should fall back to fuzzy
        assert result is not None
        assert result.matched_via == "fuzzy"

    def test_equivalence_without_size(self, matcher, sample_products_fake):
        """Equivalence without size should still work."""
        eq = ProductEquivalence(
            canonical_name="Milk 1L",
            provider_products={"fake": "mother-dairy-milk-1l"},
        )
        matcher.equivalences["milk 1l"] = eq

        item = GroceryItem(name="Milk 1L", brand="Amul", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products_fake)

        assert result is not None
        assert result.matched_via == "equivalence"
        assert result.product_id == "mother-dairy-milk-1l"

    def test_equivalence_partial_match_name(self, matcher, sample_products_fake):
        """Equivalence canonical name should match item name exactly (not partial)."""
        eq = ProductEquivalence(
            canonical_name="Milk 1L",
            provider_products={"fake": "mother-dairy-milk-1l"},
            size="1L",
        )
        matcher.equivalences["milk 1l"] = eq

        # Should match
        item1 = GroceryItem(name="Milk 1L", quantity=1)
        result1 = matcher.match(item1, "fake", sample_products_fake)
        assert result1.matched_via == "equivalence"

        # Should NOT match (different canonical name)
        item2 = GroceryItem(name="Milk", quantity=1)
        result2 = matcher.match(item2, "fake", sample_products_fake)
        assert result2.matched_via == "fuzzy"

    def test_equivalence_with_special_characters(self, matcher, sample_products_fake):
        """Equivalence with special characters in canonical name."""
        eq = ProductEquivalence(
            canonical_name="Amul's Milk 1L (Full Cream)",
            provider_products={"fake": "mother-dairy-milk-1l"},
            size="1L",
        )
        matcher.equivalences["amul's milk 1l (full cream)"] = eq

        item = GroceryItem(name="Amul's Milk 1L (Full Cream)", brand="Amul", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products_fake)

        assert result is not None
        assert result.matched_via == "equivalence"
        assert result.product_id == "mother-dairy-milk-1l"

    def test_equivalence_whitespace_normalization(self, matcher, sample_products_fake):
        """Equivalence canonical name should be stripped of whitespace."""
        eq = ProductEquivalence(
            canonical_name="  Milk 1L  ",
            provider_products={"fake": "mother-dairy-milk-1l"},
            size="1L",
        )
        matcher.equivalences["milk 1l"] = eq

        item = GroceryItem(name="Milk 1L", quantity=1)
        result = matcher.match(item, "fake", sample_products_fake)

        assert result is not None
        assert result.matched_via == "equivalence"
        assert result.product_id == "mother-dairy-milk-1l"
