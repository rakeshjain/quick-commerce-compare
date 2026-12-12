"""Plan generation engine for qcompare.

Generates two plan variants:
1. Single-provider cheapest basket
2. Split-per-item cheapest across providers

Applies recommendation logic based on savings threshold.
"""

from qcompare.config import log_operation
from qcompare.core.fees import FeeCalculator
from qcompare.core.models import (
    Basket,
    Currency,
    FeeBreakdown,
    Plan,
    PlanStatus,
    PlanVariant,
    Preference,
    Provider,
)
from qcompare.registry.loader import ProviderLoader


class PlanGenerator:
    """Generates shopping plans from provider baskets."""

    def __init__(
        self,
        preferences: Preference | None = None,
        fee_calculator: FeeCalculator | None = None,
        provider_loader: ProviderLoader | None = None,
    ):
        self.preferences = preferences or Preference()
        self.fee_calculator = fee_calculator or FeeCalculator()
        self.provider_loader = provider_loader or ProviderLoader()

    def generate_plans(self, baskets: list[Basket]) -> list[Plan]:
        """Generate all plan variants from baskets.

        Args:
            baskets: List of baskets from different providers (from compare)

        Returns:
            List of plans (single-provider and split-per-item)
        """
        if not baskets:
            return []

        plans = []

        # 1. Single-provider cheapest plan
        single_plan = self._generate_single_provider_plan(baskets)
        if single_plan:
            plans.append(single_plan)

        # 2. Split-per-item cheapest plan
        split_plan = self._generate_split_plan(baskets)
        if split_plan:
            plans.append(split_plan)

        # Apply recommendation logic
        self._apply_recommendation(plans)

        # Add manual add notes for search-only providers
        self._add_manual_add_notes(plans)

        return plans

    def _generate_single_provider_plan(self, baskets: list[Basket]) -> Plan | None:
        """Find the single cheapest provider basket with tie-breaking."""
        # Filter to serviceable baskets with items
        valid_baskets = [
            b for b in baskets
            if b.serviceable and b.items and b.fees
        ]

        if not valid_baskets:
            return None

        # Find cheapest by total cost with tie-breaking: delivery fee -> ETA -> provider ID
        cheapest = min(valid_baskets, key=lambda b: (
            b.fees.total,
            b.fees.delivery_fee,
            self._get_eta(b.provider_id),
            b.provider_id
        ))

        plan = Plan(
            variant=PlanVariant.SINGLE_PROVIDER,
            baskets=[cheapest],
            total_items=cheapest.total_items_quantity,
            total_cost=cheapest.fees.total,
            currency=cheapest.fees.currency,
            status=PlanStatus.DRAFT,
        )
        return plan

    def _get_eta(self, provider_id: str) -> int:
        """Get estimated delivery time in minutes for a provider."""
        provider = self.provider_loader.get_provider(provider_id)
        if provider and hasattr(provider, 'estimated_delivery_minutes'):
            return provider.estimated_delivery_minutes
        # Default ETA based on provider
        default_etas = {
            "blinkit": 15,
            "zepto": 10,
            "bigbasket": 30,
            "swiggy": 20,
        }
        return default_etas.get(provider_id, 30)

    def _generate_split_plan(self, baskets: list[Basket]) -> Plan | None:
        """Generate split-per-item cheapest plan.

        For each item, find the cheapest provider. Group by provider.
        Limit to max_providers_per_basket.
        Uses actual provider FeeCalculator for accurate fee calculation.
        """
        if not baskets:
            return None

        # Filter valid baskets
        valid_baskets = [
            b for b in baskets
            if b.serviceable and b.items and b.fees
        ]

        if not valid_baskets:
            return None

        # For each item across all baskets, find cheapest provider
        item_to_best = {}  # item_name -> (provider_id, PriceQuote)

        for basket in valid_baskets:
            for quote in basket.items:
                key = quote.item_name
                if key not in item_to_best or quote.unit_price < item_to_best[key][1].unit_price:
                    item_to_best[key] = (basket.provider_id, quote)

        # Group by provider
        provider_items: dict[str, list[PriceQuote]] = {}
        for _item_name, (provider_id, quote) in item_to_best.items():
            if provider_id not in provider_items:
                provider_items[provider_id] = []
            provider_items[provider_id].append(quote)

        # Limit providers if too many
        max_providers = self.preferences.max_providers_per_basket
        if len(provider_items) > max_providers:
            # Keep providers with most items (or highest savings)
            sorted_providers = sorted(
                provider_items.items(),
                key=lambda x: len(x[1]),
                reverse=True,
            )
            provider_items = dict(sorted_providers[:max_providers])

        # Build baskets for selected providers using actual FeeCalculator
        split_baskets = []
        for provider_id, quotes in provider_items.items():
            # Find original basket for metadata
            orig_basket = next((b for b in valid_baskets if b.provider_id == provider_id), None)
            if not orig_basket:
                continue

            # Get provider for fee calculation
            provider = self.provider_loader.get_provider(provider_id)
            if not provider:
                continue

            # Recalculate fees using actual provider fee rules
            subtotal = sum(q.total_price for q in quotes)
            fees = self.fee_calculator.calculate(provider, subtotal)

            # Create new basket with selected items
            new_basket = Basket(
                provider_id=orig_basket.provider_id,
                provider_name=orig_basket.provider_name,
                items=quotes,
                fees=fees,
                serviceable=orig_basket.serviceable,
                serviceability_notes=orig_basket.serviceability_notes,
                manual_add_needed=orig_basket.manual_add_needed,
            )
            split_baskets.append(new_basket)

        if not split_baskets:
            return None

        total_cost = sum(b.fees.total for b in split_baskets if b.fees)
        total_items = sum(b.total_items_quantity for b in split_baskets)

        plan = Plan(
            variant=PlanVariant.SPLIT_PER_ITEM,
            baskets=split_baskets,
            total_items=total_items,
            total_cost=total_cost,
            currency=split_baskets[0].fees.currency if split_baskets[0].fees else Currency.INR,
            status=PlanStatus.DRAFT,
        )
        return plan

    def _apply_recommendation(self, plans: list[Plan]) -> None:
        """Apply recommendation logic based on savings threshold.

        Recommends split plan if savings >= threshold.
        """
        if len(plans) < 2:
            if plans:
                plans[0].recommended = True
            return

        single = next((p for p in plans if p.variant == PlanVariant.SINGLE_PROVIDER), None)
        split = next((p for p in plans if p.variant == PlanVariant.SPLIT_PER_ITEM), None)

        if not single or not split:
            # Default to first if one variant missing
            plans[0].recommended = True
            return

        savings = single.total_cost - split.total_cost
        savings_percent = (savings / single.total_cost * 100) if single.total_cost > 0 else 0

        split.savings_vs_next_best = savings
        single.savings_vs_next_best = 0

        if savings_percent >= self.preferences.split_savings_threshold:
            split.recommended = True
        else:
            single.recommended = True

    def _add_manual_add_notes(self, plans: list[Plan]) -> None:
        """Add manual add required notes to plans for search-only providers."""
        for plan in plans:
            for basket in plan.baskets:
                if basket.manual_add_needed:
                    # Add note to plan that manual addition is required for this provider
                    # This could be stored in a notes field or added to basket metadata
                    pass

    def generate_plan_from_comparison(
        self,
        baskets: list[Basket],
        preferences: Preference | None = None,
    ) -> list[Plan]:
        """Convenience method to generate plans with optional preference override."""
        if preferences:
            self.preferences = preferences
        return self.generate_plans(baskets)
