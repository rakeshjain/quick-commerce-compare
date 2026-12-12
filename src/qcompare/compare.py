"""Comparison orchestrator for qcompare.

Coordinates searching across providers, normalizing prices, calculating fees,
and producing comparable baskets.
"""

import asyncio
from datetime import datetime
from typing import Any

from qcompare.config import load_preferences, log_warning
from qcompare.core.fees import FeeCalculator
from qcompare.core.matching import ProductMatcher
from qcompare.core.models import (
    Basket,
    Currency,
    GroceryItem,
    Location,
    MatchConfidence,
    PriceQuote,
    Provider,
)
from qcompare.core.units import UnitNormalizer
from qcompare.drivers.browser import create_browser_driver
from qcompare.drivers.cli import create_cli_driver
from qcompare.drivers.http import create_http_driver
from qcompare.drivers.mcp import create_mcp_driver
from qcompare.errors import ApplyError, ErrorCode, create_error, provider_down, QCompareError
from qcompare.registry.capability import can_search, is_search_only, requires_manual_add
from qcompare.registry.loader import ProviderLoader


class ComparisonOrchestrator:
    """Orchestrates price comparison across multiple providers."""

    def __init__(
        self,
        provider_loader: ProviderLoader | None = None,
        unit_normalizer: UnitNormalizer | None = None,
        product_matcher: ProductMatcher | None = None,
        fee_calculator: FeeCalculator | None = None,
        preferences: Any | None = None,
    ):
        self.provider_loader = provider_loader or ProviderLoader()
        self.unit_normalizer = unit_normalizer or UnitNormalizer()
        self.product_matcher = product_matcher or ProductMatcher(preferences=preferences or load_preferences())
        self.fee_calculator = fee_calculator or FeeCalculator()
        self.preferences = preferences or load_preferences()

    def _create_driver(self, provider: Provider):
        """Create appropriate driver for provider transport."""
        from qcompare.core.models import TransportType

        if provider.transport == TransportType.MCP:
            return create_mcp_driver(provider)
        elif provider.transport == TransportType.HTTP:
            return create_http_driver(provider)
        elif provider.transport == TransportType.BROWSER:
            return create_browser_driver(provider)
        elif provider.transport == TransportType.CLI:
            return create_cli_driver(provider)
        else:
            raise ValueError(f"Unknown transport type: {provider.transport}")

    async def _search_provider(
        self,
        provider: Provider,
        items: list[GroceryItem],
        location: Location,
    ) -> Basket:
        """Search a single provider for all items."""
        if not can_search(provider):
            return self._create_unavailable_basket(provider, "Provider does not support search capability")

        if not provider.serves_pincode(location.pincode):
            return self._create_unavailable_basket(provider, f"Provider does not serve pincode {location.pincode}")

        provider_address = location.provider_addresses.get(provider.id, location.address)
        driver = await self._create_driver(provider)
        quotes = []

        try:
            async with driver:
                for item in items:
                    quote = await self._search_and_match_item(driver, item, location.pincode, provider_address, provider)
                    if quote:
                        quotes.append(quote)

            return self._create_basket(provider, quotes, location.pincode)

        except Exception as e:
            return self._create_unavailable_basket(provider, f"Provider error: {str(e)}")

    def _create_unavailable_basket(self, provider: Provider, notes: str) -> Basket:
        """Create a basket for an unavailable provider."""
        return Basket(
            provider_id=provider.id,
            provider_name=provider.display_name,
            serviceable=False,
            serviceability_notes=notes,
            manual_add_needed=requires_manual_add(provider),
        )

    async def _search_and_match_item(
        self,
        driver,
        item: GroceryItem,
        pincode: str,
        address: str | None,
        provider: Provider,
    ) -> PriceQuote | None:
        """Search for a single item and create a price quote if matched."""
        search_query = item.display_name()
        results = await driver.search_products(search_query, pincode, address)

        if not results:
            return None

        match = self.product_matcher.match(item, provider.id, results)
        if not match or match.confidence == MatchConfidence.NO_MATCH:
            return None

        matched_product = next(
            (p for p in results if p.get("id") == match.product_id),
            None,
        )
        if not matched_product:
            return None

        return self._create_price_quote(item, matched_product, match, provider)

    def _create_price_quote(
        self,
        item: GroceryItem,
        matched_product: dict,
        match,
        provider: Provider,
    ) -> PriceQuote | None:
        """Create a price quote from a matched product."""
        price = float(matched_product.get("price", 0))
        size = matched_product.get("size", item.size)

        normalized = self.unit_normalizer.normalize(size)
        if not normalized:
            return None

        unit_price = self.unit_normalizer.unit_price(price, size)
        if unit_price is None:
            return None

        return PriceQuote(
            provider_id=provider.id,
            item_name=item.name,
            matched_product_id=match.product_id,
            matched_product_name=match.product_name,
            unit_price=unit_price,
            normalized_unit=normalized,
            total_price=unit_price * normalized.amount * item.quantity,
            quantity=item.quantity,
            currency=provider.currency,
            fetched_at=datetime.utcnow(),
            confidence=match.confidence,
            needs_review=match.needs_review,
            raw_response=matched_product,
        )

    def _create_basket(self, provider: Provider, quotes: list[PriceQuote], pincode: str) -> Basket:
        """Create a basket from quotes with fees and currency conversion."""
        subtotal = sum(q.total_price for q in quotes)
        target_currency = self.preferences.currency_override
        fees = self.fee_calculator.calculate(provider, subtotal, target_currency)

        if target_currency and target_currency != provider.currency:
            quotes = self._convert_quotes_currency(quotes, provider.currency, target_currency)

        return Basket(
            provider_id=provider.id,
            provider_name=provider.display_name,
            items=quotes,
            fees=fees,
            serviceable=True,
            manual_add_needed=requires_manual_add(provider),
            fetched_at=datetime.utcnow(),
        )

    def _convert_quotes_currency(
        self,
        quotes: list[PriceQuote],
        from_currency: Currency,
        to_currency: Currency,
    ) -> list[PriceQuote]:
        """Convert quote prices to target currency."""
        for quote in quotes:
            quote.unit_price = self.fee_calculator.convert_amount(
                quote.unit_price, from_currency, to_currency
            )
            quote.total_price = self.fee_calculator.convert_amount(
                quote.total_price, from_currency, to_currency
            )
            quote.currency = to_currency
        return quotes

    async def compare(
        self,
        items: list[GroceryItem],
        location: Location | None = None,
        enabled_provider_ids: list[str] | None = None,
    ) -> list[Basket]:
        """Compare prices across all enabled providers.

        Args:
            items: List of grocery items to compare
            location: Location to compare at (uses default if None)
            enabled_provider_ids: Optional list of provider IDs to include

        Returns:
            List of baskets from each provider
        """
        if not items:
            raise create_error(ErrorCode.VALIDATION_EMPTY_GROCERY_LIST, "No items provided", "Add at least one item")

        if location is None:
            from qcompare.config import get_default_location
            location = get_default_location()
            if not location:
                raise create_error(
                    ErrorCode.VALIDATION_INVALID_LOCATION,
                    "No location configured",
                    "Run 'qcompare locations add' to add a location",
                )

        # Load providers
        if enabled_provider_ids:
            providers = {
                pid: self.provider_loader.get_enabled_provider(pid)
                for pid in enabled_provider_ids
            }
            providers = {k: v for k, v in providers.items() if v}
        else:
            providers = self.provider_loader.load_enabled()

        if not providers:
            raise QCompareError(
                create_error(
                    ErrorCode.PROVIDER_MISSING_CAPABILITY,
                    "No enabled providers available",
                    "Add providers with 'qcompare providers add' or enable existing ones",
                )
            )

        # Search all providers in parallel
        tasks = [
            self._search_provider(provider, items, location)
            for provider in providers.values()
        ]

        baskets = await asyncio.gather(*tasks, return_exceptions=True)

        # Handle exceptions
        results = []
        for i, result in enumerate(baskets):
            if isinstance(result, Exception):
                provider_id = list(providers.keys())[i]
                results.append(Basket(
                    provider_id=provider_id,
                    provider_name=providers[provider_id].display_name,
                    serviceable=False,
                    serviceability_notes=f"Comparison failed: {result}",
                ))
            else:
                results.append(result)

        # Filter to serviceable baskets with items for fee calculation
        # But keep non-serviceable for reporting
        return results

    def enforce_provenance(self, baskets: list[Basket]) -> list[Basket]:
        """Reject any PriceQuotes without provenance (fetched_at, provider_id).

        Also checks for clock skew - future timestamps >5 min ahead are flagged.
        """
        from datetime import datetime, timedelta
        now = datetime.utcnow()
        max_future = timedelta(minutes=5)

        for basket in baskets:
            valid_items = []
            for item in basket.items:
                if not item.fetched_at or not item.provider_id:
                    # Silently drop items without provenance
                    continue

                # Check for clock skew - future timestamp >5 min ahead
                if item.fetched_at > now + max_future:
                    log_warning("clock_skew_detected", provider_id=item.provider_id,
                                item=item.item_name,
                                fetched_at=item.fetched_at.isoformat(),
                                now=now.isoformat(),
                                skew_minutes=(item.fetched_at - now).total_seconds() / 60)
                    # Still include the item but it's flagged

                valid_items.append(item)

            basket.items = valid_items
            if basket.fees:
                basket.fees.subtotal = sum(i.total_price for i in valid_items)
                basket.fees.total = basket.fees.subtotal + basket.fees.delivery_fee + basket.fees.handling_fee + basket.fees.small_cart_fee
        return baskets


async def compare_prices(
    items: list[GroceryItem],
    location: Location | None = None,
    provider_ids: list[str] | None = None,
) -> list[Basket]:
    """Convenience function for price comparison."""
    orchestrator = ComparisonOrchestrator()
    baskets = await orchestrator.compare(items, location, provider_ids)
    return orchestrator.enforce_provenance(baskets)
