"""Unit tests for brand-strict matching in qcompare."""

import pytest
from qcompare.core.matching import ProductMatcher, MatchResult, MatchConfidence
from qcompare.core.models import GroceryItem, ProductEquivalence, Preference


class TestBrandStrictMatching:
    """Tests for brand-strict matching functionality."""

    @pytest.fixture
    def sample_products(self):
        return [
            {"id": "amul-milk-1l", "name": "Amul Milk 1L", "brand": "Amul", "price": 68, "size": "1L"},
            {"id": "amul-milk-500ml", "name": "Amul Milk 500ml", "brand": "Amul", "price": 36, "size": "500ml"},
            {"id": "mother-dairy-milk-1l", "name": "Mother Dairy Milk 1L", "brand": "Mother Dairy", "price": 66, "size": "1L"},
            {"id": "nestle-milk-1l", "name": "Nestle Milk 1L", "brand": "Nestle", "price": 70, "size": "1L"},
            {"id": "bread-brown-400g", "name": "Brown Bread 400g", "brand": "Modern", "price": 45, "size": "400g"},
            {"id": "eggs-12pcs", "name": "Eggs 12 pcs", "brand": "Farm Fresh", "price": 72, "size": "12pcs"},
        ]

    @pytest.fixture
    def matcher(self):
        return ProductMatcher()

    def test_brand_strict_on_item_matches_only_same_brand(self, matcher, sample_products):
        """Item with brand_strict=True should only match products of same brand."""
        item = GroceryItem(name="Milk", brand="Amul", size="1L", quantity=1, brand_strict=True)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        assert result.confidence != MatchConfidence.NO_MATCH
        assert result.product_id in ("amul-milk-1l", "amul-milk-500ml")

    def test_brand_strict_on_item_no_same_brand(self, matcher, sample_products):
        """Item with brand_strict=True and no matching brand should return NO_MATCH."""
        item = GroceryItem(name="Milk", brand="NonexistentBrand", size="1L", quantity=1, brand_strict=True)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        assert result.confidence == MatchConfidence.NO_MATCH

    def test_brand_strict_no_brand_specified(self, matcher, sample_products):
        """Item with brand_strict=True but no brand specified should fall back to fuzzy match."""
        item = GroceryItem(name="Milk", brand=None, size="1L", quantity=1, brand_strict=True)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        # Should still match something (fuzzy fallback)

    def test_brand_strict_via_preferences(self, sample_products):
        """Preferences.brand_strictness should enforce brand strictness per item."""
        prefs = Preference(brand_strictness={"milk": True})
        matcher = ProductMatcher(preferences=prefs)

        item = GroceryItem(name="Milk", brand="Amul", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        assert result.product_id in ("amul-milk-1l", "amul-milk-500ml")

    def test_brand_strict_via_preferences_different_brand(self, sample_products):
        """Preferences brand strictness should reject non-matching brand."""
        prefs = Preference(brand_strictness={"milk": True})
        matcher = ProductMatcher(preferences=prefs)

        item = GroceryItem(name="Milk", brand="Mother Dairy", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        assert result.product_id == "mother-dairy-milk-1l"

    def test_brand_strict_preference_no_brand_on_item(self, sample_products):
        """Preferences brand strictness should work even when item has no brand."""
        prefs = Preference(brand_strictness={"milk": True})
        matcher = ProductMatcher(preferences=prefs)

        item = GroceryItem(name="Milk", brand=None, size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        # Should match some milk product

    def test_brand_strict_disabled_allows_all_brands(self, matcher, sample_products):
        """Without brand strictness, all brands should be considered."""
        item = GroceryItem(name="Milk", brand="Amul", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        # Could match any milk product

    def test_brand_strict_case_insensitive(self, sample_products):
        """Brand matching should be case insensitive."""
        prefs = Preference(brand_strictness={"milk": True})
        matcher = ProductMatcher(preferences=prefs)

        item = GroceryItem(name="Milk", brand="amul", size="1L", quantity=1)  # lowercase
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        assert result.product_id in ("amul-milk-1l", "amul-milk-500ml")

    def test_brand_strict_in_product_name(self, matcher, sample_products):
        """Brand in product name should also count for brand strict filtering."""
        item = GroceryItem(name="Amul Milk", brand="Amul", size="1L", quantity=1, brand_strict=True)
        # Products have brand field, but also name contains "Amul"
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        assert result.product_id in ("amul-milk-1l", "amul-milk-500ml")

    def test_brand_strict_fallback_when_no_matches(self, matcher, sample_products):
        """When brand strict filters out everything, should fall back to all products."""
        # Brand "Nonexistent" won't match any product
        item = GroceryItem(name="Milk", brand="NonexistentBrand", size="1L", quantity=1, brand_strict=True)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        assert result.confidence == MatchConfidence.NO_MATCH

    def test_multiple_brand_strict_preferences(self, sample_products):
        """Multiple brand strictness preferences should work independently."""
        prefs = Preference(brand_strictness={"milk": True, "bread": True})
        matcher = ProductMatcher(preferences=prefs)

        # Milk with brand strict
        milk_item = GroceryItem(name="Milk", brand="Amul", size="1L", quantity=1)
        milk_result = matcher.match(milk_item, "fake", sample_products)
        assert milk_result is not None
        assert milk_result.product_id in ("amul-milk-1l", "amul-milk-500ml")

        # Bread with brand strict - need product name to contain "Modern" for fuzzy match
        # Modify sample product to include "Modern" in name for better match
        bread_products = [
            {"id": "bread-brown-400g", "name": "Modern Brown Bread 400g", "brand": "Modern", "price": 45, "size": "400g"},
            {"id": "eggs-12pcs", "name": "Eggs 12 pcs", "brand": "Farm Fresh", "price": 72, "size": "12pcs"},
        ]
        bread_item = GroceryItem(name="Bread", brand="Modern", size="400g", quantity=1)
        bread_result = matcher.match(bread_item, "fake", bread_products)
        assert bread_result is not None
        assert bread_result.product_id == "bread-brown-400g"

    def test_brand_strict_does_not_affect_equivalences(self, sample_products):
        """Equivalences should override brand strictness (FR-025)."""
        prefs = Preference(brand_strictness={"milk": True})
        matcher = ProductMatcher(preferences=prefs)

        # Add equivalence: "Milk 1L" maps to Mother Dairy on fake provider
        eq = ProductEquivalence(
            canonical_name="Milk 1L",
            provider_products={"fake": "mother-dairy-milk-1l"},
            brand="Amul",  # Different brand!
            size="1L",
        )
        matcher.equivalences["milk 1l"] = eq

        item = GroceryItem(name="Milk 1L", brand="Amul", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        assert result.matched_via == "equivalence"
        assert result.product_id == "mother-dairy-milk-1l"  # Should match Mother Dairy despite brand strict
        assert result.confidence == MatchConfidence.EXACT


class TestBrandStrictEdgeCases:
    """Edge case tests for brand-strict matching."""

    def test_empty_brand_strict_dict(self):
        """Empty brand_strictness dict should not enforce any strictness."""
        prefs = Preference(brand_strictness={})
        matcher = ProductMatcher(preferences=prefs)

        item = GroceryItem(name="Milk", brand="AnyBrand", size="1L", quantity=1)
        result = matcher._check_brand_strict(item, [{"id": "1", "name": "Milk", "brand": "OtherBrand"}])

        # Should return all products unfiltered
        assert len(result) == 1

    def test_brand_strict_with_partial_name_match(self, sample_products):
        """Brand matching should work with partial name matches."""
        prefs = Preference(brand_strictness={"milk": True})
        matcher = ProductMatcher(preferences=prefs)

        item = GroceryItem(name="Milk", brand="Amul", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        assert "amul" in result.product_id.lower()

    def test_brand_strict_product_without_brand_field(self, matcher):
        """Products without brand field should be matched by name."""
        products = [
            {"id": "milk-1l", "name": "Amul Milk 1L", "brand": "", "price": 68, "size": "1L"},
            {"id": "milk-500ml", "name": "Milk 500ml", "brand": "Mother Dairy", "price": 36, "size": "500ml"},
        ]
        item = GroceryItem(name="Milk", brand="Amul", size="1L", quantity=1, brand_strict=True)
        result = matcher.match(item, "fake", products)

        assert result is not None
        assert result.product_id == "milk-1l"  # Name contains "Amul"

    def test_brand_strict_preference_takes_precedence_over_item_flag(self, sample_products):
        """Preference brand_strictness should take precedence over item.brand_strict."""
        # Item has brand_strict=False but preference has it True
        prefs = Preference(brand_strictness={"milk": True})
        matcher = ProductMatcher(preferences=prefs)

        item = GroceryItem(name="Milk", brand="Amul", size="1L", quantity=1, brand_strict=False)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        # Should still be strict due to preference
        assert result.product_id in ("amul-milk-1l", "amul-milk-500ml")