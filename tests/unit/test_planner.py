"""Unit tests for plan generation."""

from datetime import datetime
from unittest.mock import MagicMock

import pytest

from qcompare.core.fees import FeeCalculator
from qcompare.core.models import (
    Basket,
    Capability,
    Currency,
    FeeBreakdown,
    MatchConfidence,
    NormalizedUnit,
    PlanVariant,
    PriceQuote,
    Provider,
    TransportType,
)
from qcompare.core.planner import PlanGenerator
from qcompare.registry.loader import ProviderLoader


def create_mock_quote(item_name: str, provider_id: str, unit_price: float, currency: Currency = Currency.INR) -> PriceQuote:
    """Create a mock price quote for testing."""
    return PriceQuote(
        provider_id=provider_id,
        item_name=item_name,
        matched_product_name=f"{item_name} - {provider_id}",
        unit_price=unit_price,
        normalized_unit=NormalizedUnit(
            base_unit="grams",
            amount=500,
            original_unit="g",
            original_amount=500,
        ),
        total_price=unit_price * 500,
        quantity=1,
        currency=currency,
        fetched_at=datetime.utcnow(),
        confidence=MatchConfidence.EXACT,
    )


def create_mock_basket(provider_id: str, provider_name: str, quotes: list[PriceQuote]) -> Basket:
    """Create a mock basket for testing."""
    # Convert to valid provider ID format
    valid_id = provider_id.replace("_", "-")
    subtotal = sum(q.total_price for q in quotes)
    fees = FeeBreakdown(
        subtotal=subtotal,
        delivery_fee=20.0,
        handling_fee=5.0,
        small_cart_fee=0.0,
        free_delivery_applied=False,
        minimum_order_met=True,
        total=subtotal + 25.0,
        currency=quotes[0].currency if quotes else Currency.INR,
    )
    return Basket(
        provider_id=valid_id,
        provider_name=provider_name,
        items=quotes,
        fees=fees,
        serviceable=True,
    )


def create_mock_provider(provider_id: str) -> Provider:
    """Create a mock provider for testing."""
    # Convert provider_id to valid format (hyphens only)
    valid_id = provider_id.replace("_", "-")
    return Provider(
        id=valid_id,
        display_name=f"{valid_id.title()} Provider",
        transport=TransportType.HTTP,
        capabilities=[Capability.SEARCH, Capability.CART_SET, Capability.FEES],
        allowlist=[],
        cart_mode="append",
        rate_limit_seconds=5,
        serves_pincodes=[],
        currency=Currency.INR,
        fee_overrides={},
    )


@pytest.fixture
def generator():
    """Create PlanGenerator with mocked dependencies."""
    fee_calculator = MagicMock(spec=FeeCalculator)
    provider_loader = MagicMock(spec=ProviderLoader)

    # Mock fee_calculator.calculate to return a simple FeeBreakdown
    def mock_calculate(provider, subtotal, target_currency=None):
        return FeeBreakdown(
            subtotal=subtotal,
            delivery_fee=20.0 if subtotal < 500 else 0.0,
            handling_fee=5.0,
            small_cart_fee=15.0 if subtotal < 200 else 0.0,
            free_delivery_applied=subtotal >= 500,
            minimum_order_met=subtotal >= 199,
            total=subtotal + (20.0 if subtotal < 500 else 0.0) + 5.0 + (15.0 if subtotal < 200 else 0.0),
            currency=target_currency or provider.currency,
        )
    fee_calculator.calculate.side_effect = mock_calculate

    # Mock provider_loader.get_provider
    def mock_get_provider(provider_id):
        return create_mock_provider(provider_id)
    provider_loader.get_provider = mock_get_provider

    return PlanGenerator(fee_calculator=fee_calculator, provider_loader=provider_loader)

    def test_single_provider_cheapest(self, generator):
        """Test single-provider plan picks cheapest basket."""
        # Provider A: ₹100 + ₹25 fees = ₹125
        quotes_a = [
            create_mock_quote("Milk", "provider_a", 1.0),  # 500 * 1.0 = 500
            create_mock_quote("Bread", "provider_a", 0.5),  # 500 * 0.5 = 250
        ]
        # Total = 750 + 25 = 775

        # Provider B: ₹120 + ₹25 fees = ₹145
        quotes_b = [
            create_mock_quote("Milk", "provider_b", 1.2),  # 500 * 1.2 = 600
            create_mock_quote("Bread", "provider_b", 0.6),  # 500 * 0.6 = 300
        ]
        # Total = 900 + 25 = 925

        basket_a = create_mock_basket("provider_a", "Provider A", quotes_a)
        basket_b = create_mock_basket("provider_b", "Provider B", quotes_b)

        plans = generator.generate_plans([basket_a, basket_b])

        # Should have 2 plans: single and split
        assert len(plans) == 2

        single_plan = next(p for p in plans if p.variant == PlanVariant.SINGLE_PROVIDER)
        assert single_plan is not None
        # Should pick provider_a as cheapest
        assert len(single_plan.baskets) == 1
        assert single_plan.baskets[0].provider_id == "provider_a"

    def test_split_plan_cheapest_per_item(self, generator):
        """Test split plan picks cheapest provider per item."""
        # Milk cheaper at A, Bread cheaper at B
        quotes_a = [
            create_mock_quote("Milk", "provider_a", 1.0),   # Cheaper milk
            create_mock_quote("Bread", "provider_a", 0.6),  # More expensive bread
        ]
        quotes_b = [
            create_mock_quote("Milk", "provider_b", 1.2),   # More expensive milk
            create_mock_quote("Bread", "provider_b", 0.5),  # Cheaper bread
        ]

        basket_a = create_mock_basket("provider_a", "Provider A", quotes_a)
        basket_b = create_mock_basket("provider_b", "Provider B", quotes_b)

        plans = generator.generate_plans([basket_a, basket_b])

        split_plan = next(p for p in plans if p.variant == PlanVariant.SPLIT_PER_ITEM)
        assert split_plan is not None
        # Should have 2 providers in split plan
        assert len(split_plan.baskets) == 2

        # Milk from A, Bread from B
        milk_basket = next(b for b in split_plan.baskets if b.provider_id == "provider_a")
        bread_basket = next(b for b in split_plan.baskets if b.provider_id == "provider_b")

        assert len(milk_basket.items) == 1
        assert milk_basket.items[0].item_name == "Milk"
        assert len(bread_basket.items) == 1
        assert bread_basket.items[0].item_name == "Bread"

    def test_recommendation_single_provider_when_no_split_savings(self, generator):
        """Test single provider recommended when split savings < threshold."""
        # Provider A is cheaper overall, split doesn't save much
        quotes_a = [
            create_mock_quote("Milk", "provider_a", 1.0),
            create_mock_quote("Bread", "provider_a", 0.5),
        ]
        quotes_b = [
            create_mock_quote("Milk", "provider_b", 1.1),  # Only slightly more
            create_mock_quote("Bread", "provider_b", 0.55),
        ]

        basket_a = create_mock_basket("provider_a", "Provider A", quotes_a)
        basket_b = create_mock_basket("provider_b", "Provider B", quotes_b)

        plans = generator.generate_plans([basket_a, basket_b])

        single_plan = next(p for p in plans if p.variant == PlanVariant.SINGLE_PROVIDER)
        split_plan = next(p for p in plans if p.variant == PlanVariant.SPLIT_PER_ITEM)

        # Single should be recommended (savings < 10% default threshold)
        assert single_plan.recommended is True
        assert split_plan.recommended is False

    def test_recommendation_split_when_savings_exceed_threshold(self, generator):
        """Test split recommended when savings >= threshold."""
        # Make split significantly cheaper - use different items with large price differences
        quotes_a = [
            create_mock_quote("Milk", "provider_a", 0.5),  # Very cheap milk
            create_mock_quote("Bread", "provider_a", 1.0),  # Expensive bread
        ]
        quotes_b = [
            create_mock_quote("Milk", "provider_b", 1.0),   # Expensive milk
            create_mock_quote("Bread", "provider_b", 0.3),  # Very cheap bread
        ]

        basket_a = create_mock_basket("provider_a", "Provider A", quotes_a)
        basket_b = create_mock_basket("provider_b", "Provider B", quotes_b)

        plans = generator.generate_plans([basket_a, basket_b])

        single_plan = next(p for p in plans if p.variant == PlanVariant.SINGLE_PROVIDER)
        split_plan = next(p for p in plans if p.variant == PlanVariant.SPLIT_PER_ITEM)

        # Split should save enough to be recommended (>10%)
        assert split_plan.recommended is True
        assert single_plan.recommended is False

    def test_max_providers_limit_in_split(self, generator):
        """Test split plan respects max_providers_per_basket limit."""
        # Create 4 providers, each cheapest for one item
        baskets = []
        for i in range(4):
            quotes = [create_mock_quote(f"Item{i}", f"provider_{i}", 1.0)]
            baskets.append(create_mock_basket(f"provider_{i}", f"Provider {i}", quotes))

        # Generator with max_providers=2
        generator.preferences.max_providers_per_basket = 2
        plans = generator.generate_plans(baskets)

        split_plan = next(p for p in plans if p.variant == PlanVariant.SPLIT_PER_ITEM)
        # Should only have 2 providers
        assert len(split_plan.baskets) == 2

    def test_empty_baskets_returns_empty_plans(self, generator):
        """Test empty baskets returns no plans."""
        plans = generator.generate_plans([])
        assert plans == []

    def test_non_serviceable_baskets_excluded(self, generator):
        """Test non-serviceable baskets are excluded from plans."""
        quotes = [create_mock_quote("Milk", "provider_a", 1.0)]
        basket_a = create_mock_basket("provider_a", "Provider A", quotes)
        basket_a.serviceable = False

        basket_b = create_mock_basket("provider_b", "Provider B", quotes)
        basket_b.serviceable = True

        plans = generator.generate_plans([basket_a, basket_b])

        # Only serviceable basket should be in plans
        assert len(plans) == 2
        single_plan = next(p for p in plans if p.variant == PlanVariant.SINGLE_PROVIDER)
        assert single_plan.baskets[0].provider_id == "provider_b"

    def test_manual_add_needed_flagged(self, generator):
        """Test search-only providers flagged in plan."""
        quotes = [create_mock_quote("Milk", "provider_a", 1.0)]
        basket_a = create_mock_basket("provider_a", "Provider A", quotes)
        basket_a.manual_add_needed = True

        plans = generator.generate_plans([basket_a])

        assert len(plans) == 2
        for plan in plans:
            assert plan.baskets[0].manual_add_needed is True


class TestPlanGeneratorEdgeCases:
    """Edge case tests for PlanGenerator."""

    def test_tie_break_by_provider_id(self, generator):
        """Test tie-breaking when providers have same price."""
        quotes_a = [create_mock_quote("Milk", "aaa-provider", 1.0)]
        quotes_b = [create_mock_quote("Milk", "bbb-provider", 1.0)]

        basket_a = create_mock_basket("aaa-provider", "Provider A", quotes_a)
        basket_b = create_mock_basket("bbb-provider", "Provider B", quotes_b)

        plans = generator.generate_plans([basket_a, basket_b])

        single_plan = next(p for p in plans if p.variant == PlanVariant.SINGLE_PROVIDER)
        # Should pick alphabetically first (aaa-provider)
        assert single_plan.baskets[0].provider_id == "aaa-provider"

    def test_split_plan_with_different_currencies(self, generator):
        """Test split plan handles different currencies."""
        quotes_a = [create_mock_quote("Milk", "provider-a", 1.0, Currency.INR)]
        quotes_b = [create_mock_quote("Bread", "provider-b", 0.01, Currency.USD)]  # ~0.8 INR

        basket_a = create_mock_basket("provider-a", "Provider A", quotes_a)
        basket_b = create_mock_basket("provider-b", "Provider B", quotes_b)

        plans = generator.generate_plans([basket_a, basket_b])

        split_plan = next(p for p in plans if p.variant == PlanVariant.SPLIT_PER_ITEM)
        # Should handle mixed currencies
        assert len(split_plan.baskets) == 2


class TestPlanGeneratorWithPreferences:
    """Tests with custom preferences."""

    def test_custom_threshold_overrides_default(self, generator):
        """Test custom threshold affects recommendation."""
        quotes_a = [
            create_mock_quote("Milk", "provider-a", 1.0),
            create_mock_quote("Bread", "provider-a", 0.5),
        ]
        quotes_b = [
            create_mock_quote("Milk", "provider-b", 1.2),
            create_mock_quote("Bread", "provider_b", 0.6),
        ]

        basket_a = create_mock_basket("provider-a", "Provider A", quotes_a)
        basket_b = create_mock_basket("provider-b", "Provider B", quotes_b)

        # Default threshold 10% - single recommended (provider-a is cheapest single)
        plans = generator.generate_plans([basket_a, basket_b])
        single = next(p for p in plans if p.variant == PlanVariant.SINGLE_PROVIDER)
        split = next(p for p in plans if p.variant == PlanVariant.SPLIT_PER_ITEM)
        assert single.recommended is True

        # Now make provider-b cheaper on bread: 0.3 vs 0.5
        quotes_b2 = [
            create_mock_quote("Milk", "provider-b", 1.2),
            create_mock_quote("Bread", "provider-b", 0.3),
        ]
        basket_b2 = create_mock_basket("provider-b", "Provider B", quotes_b2)

        plans2 = generator.generate_plans([basket_a, basket_b2])
        single2 = next(p for p in plans2 if p.variant == PlanVariant.SINGLE_PROVIDER)
        split2 = next(p for p in plans2 if p.variant == PlanVariant.SPLIT_PER_ITEM)

        # Single picks provider-b, split should be cheaper
        # At 10% threshold, split should be recommended
        assert split2.recommended is True
        assert single2.recommended is False
