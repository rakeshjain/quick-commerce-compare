"""Unit tests for product matching."""

import pytest
from qcompare.core.matching import ProductMatcher, MatchResult, MatchConfidence
from qcompare.core.models import GroceryItem, ProductEquivalence, Preference


class TestProductMatcher:
    """Tests for ProductMatcher."""

    @pytest.fixture
    def sample_products(self):
        return [
            {"id": "amul-milk-1l", "name": "Amul Milk 1L", "brand": "Amul", "price": 68, "size": "1L"},
            {"id": "amul-milk-500ml", "name": "Amul Milk 500ml", "brand": "Amul", "price": 36, "size": "500ml"},
            {"id": "mother-dairy-milk-1l", "name": "Mother Dairy Milk 1L", "brand": "Mother Dairy", "price": 66, "size": "1L"},
            {"id": "bread-brown-400g", "name": "Brown Bread 400g", "brand": "Modern", "price": 45, "size": "400g"},
            {"id": "eggs-12pcs", "name": "Eggs 12 pcs", "brand": "Farm Fresh", "price": 72, "size": "12pcs"},
        ]

    @pytest.fixture
    def matcher(self):
        return ProductMatcher()

    def test_exact_match(self, matcher, sample_products):
        item = GroceryItem(name="Amul Milk", brand="Amul", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        assert result.confidence == MatchConfidence.EXACT
        assert result.score >= 0.95
        assert result.needs_review is False
        assert result.product_id == "amul-milk-1l"

    def test_fuzzy_match_needs_review(self, matcher, sample_products):
        item = GroceryItem(name="Amul Milk", brand="Amul", size="1L", quantity=1)
        # Remove exact match, only similar remains
        products = [p for p in sample_products if p["id"] != "amul-milk-1l"]
        result = matcher.match(item, "fake", products)

        assert result is not None
        # Should match Mother Dairy Milk with lower confidence
        assert result.confidence in (MatchConfidence.EXACT, MatchConfidence.NEEDS_REVIEW)

    def test_no_match(self, matcher, sample_products):
        item = GroceryItem(name="Nonexistent Product", quantity=1)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        assert result.confidence == MatchConfidence.NO_MATCH
        assert result.score == 0.0

    def test_brand_strict_mode(self, matcher, sample_products):
        item = GroceryItem(name="Milk", brand="Amul", size="1L", quantity=1, brand_strict=True)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        # Should only match Amul products
        assert result.product_id in ("amul-milk-1l", "amul-milk-500ml")

    def test_brand_strict_no_match(self, matcher, sample_products):
        item = GroceryItem(name="Milk", brand="NonexistentBrand", size="1L", quantity=1, brand_strict=True)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        assert result.confidence == MatchConfidence.NO_MATCH

    def test_equivalence_override(self, matcher, sample_products):
        # Create equivalence mapping
        eq = ProductEquivalence(
            canonical_name="Milk 1L",
            provider_products={"fake": "mother-dairy-milk-1l"},
            brand="Amul",
            size="1L",
        )
        matcher.equivalences["milk 1l"] = eq

        item = GroceryItem(name="Milk 1L", brand="Amul", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        assert result.matched_via == "equivalence"
        assert result.confidence == MatchConfidence.EXACT
        assert result.product_id == "mother-dairy-milk-1l"

    def test_match_multiple(self, matcher, sample_products):
        item = GroceryItem(name="Milk", quantity=1)
        results = matcher.match_multiple(item, "fake", sample_products, limit=3)

        assert len(results) <= 3
        assert all(r.confidence != MatchConfidence.NO_MATCH for r in results)
        # Results should be sorted by score descending
        scores = [r.score for r in results]
        assert scores == sorted(scores, reverse=True)

    def test_preference_brand_strictness(self, sample_products):
        prefs = Preference(brand_strictness={"milk": True})
        matcher = ProductMatcher(preferences=prefs)

        item = GroceryItem(name="Milk", brand="Amul", size="1L", quantity=1)
        result = matcher.match(item, "fake", sample_products)

        assert result is not None
        assert result.product_id in ("amul-milk-1l", "amul-milk-500ml")