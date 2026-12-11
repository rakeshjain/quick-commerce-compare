"""Unit tests for plan immutability."""

from datetime import datetime

import pytest

from qcompare.core.models import (
    Basket,
    Currency,
    FeeBreakdown,
    MatchConfidence,
    NormalizedUnit,
    Plan,
    PlanStatus,
    PlanVariant,
    PriceQuote,
)


def create_mock_plan() -> Plan:
    """Create a mock plan for testing."""
    quote = PriceQuote(
        provider_id="provider_a",
        item_name="Milk",
        matched_product_name="Milk 500ml",
        unit_price=1.0,
        normalized_unit=NormalizedUnit(
            base_unit="milliliters",
            amount=500,
            original_unit="ml",
            original_amount=500,
        ),
        total_price=500.0,
        quantity=1,
        currency=Currency.INR,
        fetched_at=datetime.utcnow(),
        confidence=MatchConfidence.EXACT,
    )

    fees = FeeBreakdown(
        subtotal=500.0,
        delivery_fee=20.0,
        handling_fee=5.0,
        small_cart_fee=0.0,
        free_delivery_applied=False,
        minimum_order_met=True,
        total=525.0,
        currency=Currency.INR,
    )

    basket = Basket(
        provider_id="provider_a",
        provider_name="Provider A",
        items=[quote],
        fees=fees,
        serviceable=True,
    )

    plan = Plan(
        plan_id="test_plan_123",
        variant=PlanVariant.SINGLE_PROVIDER,
        baskets=[basket],
        total_items=1,
        total_cost=525.0,
        currency=Currency.INR,
        status=PlanStatus.DRAFT,
    )
    return plan


class TestPlanImmutability:
    """Tests for plan immutability via SHA-256 hash."""

    def test_plan_hash_computed_on_creation(self):
        """Test plan hash is computed when plan is created."""
        plan = create_mock_plan()
        assert plan.hash != ""
        assert len(plan.hash) == 16  # SHA-256 truncated to 16 chars

    def test_plan_verify_immutable_returns_true_for_unchanged_plan(self):
        """Test verify_immutable returns True for unmodified plan."""
        plan = create_mock_plan()
        assert plan.verify_immutable() is True

    def test_plan_verify_immutable_returns_false_after_mutation(self):
        """Test verify_immutable returns False after plan is modified."""
        plan = create_mock_plan()
        original_hash = plan.hash

        # Mutate the plan - change something that's in the hash (unit_price of an item)
        plan.baskets[0].items[0].unit_price = 600.0

        assert plan.verify_immutable() is False
        assert plan.hash == original_hash  # Hash doesn't auto-update

    def test_plan_hash_changes_when_basket_items_change(self):
        """Test hash changes when basket items are modified."""
        plan = create_mock_plan()
        original_hash = plan.hash

        # Add an item to basket
        quote = PriceQuote(
            provider_id="provider_a",
            item_name="Bread",
            matched_product_name="Bread 500g",
            unit_price=0.5,
            normalized_unit=NormalizedUnit(
                base_unit="grams",
                amount=500,
                original_unit="g",
                original_amount=500,
            ),
            total_price=250.0,
            quantity=1,
            currency=Currency.INR,
            fetched_at=datetime.utcnow(),
            confidence=MatchConfidence.EXACT,
        )
        plan.baskets[0].items.append(quote)

        assert plan.verify_immutable() is False

    def test_plan_hash_changes_when_variant_changes(self):
        """Test hash changes when variant is modified."""
        plan = create_mock_plan()
        original_hash = plan.hash

        plan.variant = PlanVariant.SPLIT_PER_ITEM

        assert plan.verify_immutable() is False

    def test_plan_hash_changes_when_provider_id_changes(self):
        """Test hash changes when provider_id in basket changes."""
        plan = create_mock_plan()
        original_hash = plan.hash

        plan.baskets[0].provider_id = "provider_b"

        assert plan.verify_immutable() is False


class TestPlanStatusTransitions:
    """Tests for plan state transitions."""

    def test_mark_approved_from_draft(self):
        """Test plan can be marked approved from draft."""
        plan = create_mock_plan()
        assert plan.status == PlanStatus.DRAFT

        plan.mark_approved()
        assert plan.status == PlanStatus.APPROVED
        assert plan.approved_at is not None

    def test_mark_approved_fails_if_not_draft(self):
        """Test mark_approved raises error if not in draft status."""
        plan = create_mock_plan()
        plan.status = PlanStatus.APPROVED

        with pytest.raises(ValueError, match="Only draft plans can be approved"):
            plan.mark_approved()

    def test_mark_applied_from_approved(self):
        """Test plan can be marked applied from approved."""
        plan = create_mock_plan()
        plan.mark_approved()

        plan.mark_applied()
        assert plan.status == PlanStatus.APPLIED
        assert plan.applied_at is not None

    def test_mark_applied_fails_if_not_approved(self):
        """Test mark_applied raises error if not approved."""
        plan = create_mock_plan()

        with pytest.raises(ValueError, match="Only approved plans can be applied"):
            plan.mark_applied()


class TestPlanStaleness:
    """Tests for plan staleness detection."""

    def test_is_stale_returns_false_for_unapproved_plan(self):
        """Test unapproved plans are never stale."""
        plan = create_mock_plan()
        assert plan.is_stale() is False

    def test_is_stale_returns_false_for_recently_approved_plan(self):
        """Test recently approved plans are not stale."""
        plan = create_mock_plan()
        plan.mark_approved()

        # Default stale_after_minutes is 15
        assert plan.is_stale() is False

    def test_is_stale_returns_true_for_old_approved_plan(self):
        """Test old approved plans are stale."""
        plan = create_mock_plan()
        plan.mark_approved()
        plan.stale_after_minutes = 1  # 1 minute

        # Manually set approved_at to 2 minutes ago
        from datetime import timedelta
        plan.approved_at = datetime.utcnow() - timedelta(minutes=2)

        assert plan.is_stale() is True

    def test_custom_stale_after_minutes(self):
        """Test custom stale_after_minutes setting."""
        plan = create_mock_plan()
        plan.stale_after_minutes = 30
        plan.mark_approved()

        assert plan.is_stale() is False


class TestPlanRetention:
    """Tests for plan retention/cleanup."""

    def test_max_retention_days_default(self):
        """Test default max_retention_days is 7."""
        plan = create_mock_plan()
        assert plan.max_retention_days == 7

    def test_custom_max_retention_days(self):
        """Test custom max_retention_days can be set."""
        plan = create_mock_plan()
        plan.max_retention_days = 14
        assert plan.max_retention_days == 14


class TestPlanContentHash:
    """Tests for plan content hashing details."""

    def test_hash_includes_all_basket_items(self):
        """Test hash includes all basket items and their details."""
        plan = create_mock_plan()

        # Add second item
        quote2 = PriceQuote(
            provider_id="provider_a",
            item_name="Bread",
            matched_product_name="Bread 500g",
            unit_price=0.5,
            normalized_unit=NormalizedUnit(
                base_unit="grams",
                amount=500,
                original_unit="g",
                original_amount=500,
            ),
            total_price=250.0,
            quantity=1,
            currency=Currency.INR,
            fetched_at=datetime.utcnow(),
            confidence=MatchConfidence.EXACT,
        )
        plan.baskets[0].items.append(quote2)

        hash1 = plan._compute_hash()

        # Change quantity of first item
        plan.baskets[0].items[0].quantity = 2
        hash2 = plan._compute_hash()

        assert hash1 != hash2

    def test_hash_includes_variant(self):
        """Test hash includes plan variant."""
        plan = create_mock_plan()
        hash1 = plan._compute_hash()

        plan.variant = PlanVariant.SPLIT_PER_ITEM
        hash2 = plan._compute_hash()

        assert hash1 != hash2

    def test_hash_includes_provider_ids(self):
        """Test hash includes provider IDs."""
        plan = create_mock_plan()
        hash1 = plan._compute_hash()

        plan.baskets[0].provider_id = "different_provider"
        hash2 = plan._compute_hash()

        assert hash1 != hash2

    def test_hash_excludes_metadata_fields(self):
        """Test hash excludes metadata like created_at, status, plan_id."""
        plan = create_mock_plan()
        hash1 = plan._compute_hash()

        plan.created_at = datetime.utcnow()
        plan.status = PlanStatus.APPROVED
        plan.plan_id = "different_id"
        hash2 = plan._compute_hash()

        # Hash should be same (metadata not included)
        assert hash1 == hash2
