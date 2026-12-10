"""Product matching engine for qcompare.

Uses RapidFuzz for fuzzy matching with configurable confidence thresholds.
Supports user-defined product equivalences and brand-strict mode.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import yaml
from rapidfuzz import fuzz, process

from qcompare.core.models import (
    GroceryItem,
    ProductEquivalence,
    MatchConfidence,
    Preference,
)


@dataclass
class MatchResult:
    """Result of product matching."""

    product_id: str
    product_name: str
    confidence: MatchConfidence
    score: float  # 0.0 - 1.0
    needs_review: bool
    matched_via: str  # "equivalence", "fuzzy", "brand_strict"


class ProductMatcher:
    """Matches grocery items to provider products."""

    # Confidence thresholds
    EXACT_THRESHOLD = 0.95
    REVIEW_THRESHOLD = 0.80

    def __init__(
        self,
        equivalences_file: Path | None = None,
        preferences: Preference | None = None,
    ):
        self.equivalences = self._load_equivalences(equivalences_file)
        self.preferences = preferences or Preference()

    def _load_equivalences(self, equivalences_file: Path | None) -> dict[str, ProductEquivalence]:
        """Load product equivalences from YAML file."""
        if equivalences_file is None:
            equivalences_file = Path.home() / ".config" / "qcompare" / "matches.yaml"

        if not equivalences_file.exists():
            return {}

        with open(equivalences_file) as f:
            data = yaml.safe_load(f) or {}

        equivalences = {}
        for item in data.get("equivalences", []):
            eq = ProductEquivalence(**item)
            equivalences[eq.canonical_name.lower()] = eq
        return equivalences

    def _check_equivalence(self, item: GroceryItem, provider_id: str) -> MatchResult | None:
        """Check if item matches a user-defined equivalence for this provider."""
        canonical_key = item.name.lower().strip()
        eq = self.equivalences.get(canonical_key)

        if not eq:
            return None

        product_id = eq.provider_products.get(provider_id)
        if not product_id:
            return None

        # Equivalence match is always exact
        return MatchResult(
            product_id=product_id,
            product_name=eq.canonical_name,
            confidence=MatchConfidence.EXACT,
            score=1.0,
            needs_review=False,
            matched_via="equivalence",
        )

    def _check_brand_strict(self, item: GroceryItem, provider_products: list[dict]) -> list[dict]:
        """Filter products by brand if brand_strict is enabled for this item."""
        if not item.brand_strict:
            return provider_products

        # Also check preferences for per-item brand strictness
        brand_strict = self.preferences.brand_strictness.get(item.name.lower(), False)
        if not brand_strict:
            return provider_products

        brand = (item.brand or "").lower()
        if not brand:
            return provider_products

        filtered = [
            p for p in provider_products
            if brand in (p.get("brand", "").lower() or p.get("name", "").lower())
        ]
        return filtered if filtered else provider_products  # Fall back to all if none match

    def match(
        self,
        item: GroceryItem,
        provider_id: str,
        provider_products: list[dict],
    ) -> MatchResult | None:
        """Match a grocery item to provider's product catalog.

        Args:
            item: GroceryItem to match
            provider_id: Provider identifier
            provider_products: List of product dicts from provider (must have 'id', 'name', optionally 'brand')

        Returns:
            MatchResult or None if no match found
        """
        # 1. Check user-defined equivalences first (highest priority)
        eq_match = self._check_equivalence(item, provider_id)
        if eq_match:
            return eq_match

        # 2. Filter by brand if strict mode
        filtered_products = self._check_brand_strict(item, provider_products)
        if not filtered_products:
            return None

        # 3. Fuzzy match on product name
        search_text = item.display_name().lower()
        product_names = [p.get("name", "").lower() for p in filtered_products]

        if not product_names:
            return None

        # Use RapidFuzz for best match
        best_match = process.extractOne(
            search_text,
            product_names,
            scorer=fuzz.token_sort_ratio,
            score_cutoff=int(self.REVIEW_THRESHOLD * 100),
        )

        if not best_match:
            return MatchResult(
                product_id="",
                product_name="",
                confidence=MatchConfidence.NO_MATCH,
                score=0.0,
                needs_review=False,
                matched_via="fuzzy",
            )

        matched_name, score, index = best_match
        matched_product = filtered_products[index]
        normalized_score = score / 100.0

        # Determine confidence level
        if normalized_score >= self.EXACT_THRESHOLD:
            confidence = MatchConfidence.EXACT
            needs_review = False
        elif normalized_score >= self.REVIEW_THRESHOLD:
            confidence = MatchConfidence.NEEDS_REVIEW
            needs_review = True
        else:
            confidence = MatchConfidence.NO_MATCH
            needs_review = False

        return MatchResult(
            product_id=matched_product.get("id", ""),
            product_name=matched_product.get("name", ""),
            confidence=confidence,
            score=normalized_score,
            needs_review=needs_review,
            matched_via="fuzzy",
        )

    def match_multiple(
        self,
        item: GroceryItem,
        provider_id: str,
        provider_products: list[dict],
        limit: int = 3,
    ) -> list[MatchResult]:
        """Get top N matches for an item."""
        filtered_products = self._check_brand_strict(item, provider_products)
        if not filtered_products:
            return []

        search_text = item.display_name().lower()
        product_names = [p.get("name", "").lower() for p in filtered_products]

        matches = process.extract(
            search_text,
            product_names,
            scorer=fuzz.token_sort_ratio,
            limit=limit,
            score_cutoff=int(self.REVIEW_THRESHOLD * 100),
        )

        results = []
        for matched_name, score, index in matches:
            matched_product = filtered_products[index]
            normalized_score = score / 100.0

            if normalized_score >= self.EXACT_THRESHOLD:
                confidence = MatchConfidence.EXACT
                needs_review = False
            else:
                confidence = MatchConfidence.NEEDS_REVIEW
                needs_review = True

            results.append(MatchResult(
                product_id=matched_product.get("id", ""),
                product_name=matched_product.get("name", ""),
                confidence=confidence,
                score=normalized_score,
                needs_review=needs_review,
                matched_via="fuzzy",
            ))

        return results