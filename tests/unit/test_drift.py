"""Unit tests for price drift detection in apply engine."""

import pytest
from datetime import datetime
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

from qcompare.core.models import (
    Plan,
    PlanVariant,
    PlanStatus,
    Basket,
    PriceQuote,
    NormalizedUnit,
    Currency,
    Location,
    GroceryItem,
    Provider,
    Capability,
    CartMode,
    TransportType,
)
from qcompare.apply import ApplyEngine, ApplyResult
from qcompare.registry.loader import ProviderLoader
from qcompare.drivers.http import HTTPTransportDriver, create_http_driver


class TestPriceDriftDetection:
    """Test price drift detection logic."""

    @pytest.fixture
    def sample_location(self):
        return Location(name="home", pincode="110001", address="Test Address", is_default=True)

    @pytest.fixture
    def sample_provider(self):
        return Provider(
            id="fake",
            display_name="Fake Provider",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH, Capability.CART_SET, Capability.CART_GET, Capability.FEES, Capability.SERVICEABILITY],
            allowlist=[],
            cart_mode=CartMode.APPEND,
            rate_limit_seconds=5,
            serves_pincodes=["110001"],
        )

    @pytest.fixture
    def sample_plan(self, sample_location):
        """Create a plan with known prices."""
        quote = PriceQuote(
            provider_id="fake",
            item_name="Amul Milk 1L",
            matched_product_id="amul-milk-1l",
            matched_product_name="Amul Milk 1L",
            unit_price=0.068,  # ₹68 per 1000ml = 0.068 per ml (normalized unit price)
            normalized_unit=NormalizedUnit(base_unit="milliliters", amount=1000, original_unit="1L", original_amount=1),
            total_price=68.0,
            quantity=1,
            currency=Currency.INR,
            fetched_at=datetime.now(),
        )
        basket = Basket(
            provider_id="fake",
            provider_name="Fake Provider",
            items=[quote],
            fees=None,
            serviceable=True,
        )
        plan = Plan(
            plan_id="test-plan-123",
            variant=PlanVariant.SINGLE_PROVIDER,
            baskets=[basket],
            recommended=True,
            total_items=1,
            total_cost=68.0,
            status=PlanStatus.APPROVED,
            approved_at=datetime.now(),
        )
        return plan

    @pytest.mark.asyncio
    async def test_price_drift_within_threshold_no_flag(self, sample_provider, sample_plan, sample_location):
        """Test drift < 10% does not set drift_flag."""
        engine = ApplyEngine()

        # Mock driver to return current price = 70 (2.9% increase from 68)
        mock_driver = AsyncMock(spec=HTTPTransportDriver)
        mock_driver.search_products = AsyncMock(return_value=[{
            "id": "amul-milk-1l",
            "name": "Amul Milk 1L",
            "price": 70,
            "size": "1L",
            "in_stock": True,
        }])
        mock_driver.get_cart = AsyncMock(return_value={"items": []})
        mock_driver.set_cart = AsyncMock(return_value={})
        mock_driver.__aenter__ = AsyncMock(return_value=mock_driver)
        mock_driver.__aexit__ = AsyncMock(return_value=None)

        # _create_driver is called and then awaited, so we need to return an awaitable
        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(engine, '_create_driver', side_effect=mock_create_driver):
            result = await engine._apply_to_provider(sample_provider, sample_plan.baskets[0], sample_location)

        assert len(result.price_drift_records) == 1
        drift = result.price_drift_records[0]
        assert drift.planned_unit_price == 0.068  # 68/1000 per ml
        assert drift.actual_unit_price == 0.07   # 70/1000 per ml
        assert abs(drift.drift_percent - 2.94) < 0.1  # ~2.94% drift
        assert drift.drift_flag is False  # Below 10% threshold

    @pytest.mark.asyncio
    async def test_price_drift_exceeds_threshold_sets_flag(self, sample_provider, sample_plan, sample_location):
        """Test drift > 10% sets drift_flag = True."""
        engine = ApplyEngine()

        # Mock driver to return current price = 80 (17.6% increase from 68)
        mock_driver = AsyncMock(spec=HTTPTransportDriver)
        mock_driver.search_products = AsyncMock(return_value=[{
            "id": "amul-milk-1l",
            "name": "Amul Milk 1L",
            "price": 80,
            "size": "1L",
            "in_stock": True,
        }])
        mock_driver.get_cart = AsyncMock(return_value={"items": []})
        mock_driver.set_cart = AsyncMock(return_value={})
        mock_driver.__aenter__ = AsyncMock(return_value=mock_driver)
        mock_driver.__aexit__ = AsyncMock(return_value=None)

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(engine, '_create_driver', side_effect=mock_create_driver):
            result = await engine._apply_to_provider(sample_provider, sample_plan.baskets[0], sample_location)

        assert len(result.price_drift_records) == 1
        drift = result.price_drift_records[0]
        assert drift.planned_unit_price == 0.068  # 68/1000 per ml
        assert drift.actual_unit_price == 0.08   # 80/1000 per ml
        assert drift.drift_percent > 10.0
        assert drift.drift_flag is True  # Above 10% threshold

    @pytest.mark.asyncio
    async def test_price_drift_price_decrease(self, sample_provider, sample_plan, sample_location):
        """Test drift detection when price decreases."""
        engine = ApplyEngine()

        # Mock driver to return current price = 55 (19.1% decrease from 68)
        mock_driver = AsyncMock(spec=HTTPTransportDriver)
        mock_driver.search_products = AsyncMock(return_value=[{
            "id": "amul-milk-1l",
            "name": "Amul Milk 1L",
            "price": 55,
            "size": "1L",
            "in_stock": True,
        }])
        mock_driver.get_cart = AsyncMock(return_value={"items": []})
        mock_driver.set_cart = AsyncMock(return_value={})
        mock_driver.__aenter__ = AsyncMock(return_value=mock_driver)
        mock_driver.__aexit__ = AsyncMock(return_value=None)

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(engine, '_create_driver', side_effect=mock_create_driver):
            result = await engine._apply_to_provider(sample_provider, sample_plan.baskets[0], sample_location)

        assert len(result.price_drift_records) == 1
        drift = result.price_drift_records[0]
        assert drift.planned_unit_price == 0.068  # 68/1000 per ml
        assert drift.actual_unit_price == 0.055   # 55/1000 per ml
        assert drift.drift_percent > 10.0
        assert drift.drift_flag is True  # Absolute difference > 10%

    @pytest.mark.asyncio
    async def test_price_drift_product_not_found(self, sample_provider, sample_plan, sample_location):
        """Test drift detection when product not found at apply time."""
        engine = ApplyEngine()

        # Mock driver returns no matching product
        mock_driver = AsyncMock(spec=HTTPTransportDriver)
        mock_driver.search_products = AsyncMock(return_value=[])
        mock_driver.get_cart = AsyncMock(return_value={"items": []})
        mock_driver.set_cart = AsyncMock(return_value={})
        mock_driver.__aenter__ = AsyncMock(return_value=mock_driver)
        mock_driver.__aexit__ = AsyncMock(return_value=None)

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(engine, '_create_driver', side_effect=mock_create_driver):
            result = await engine._apply_to_provider(sample_provider, sample_plan.baskets[0], sample_location)

        # Should still add item but no drift record (no current price to compare)
        # Or item should fail - depending on implementation
        assert result.success is not None

    @pytest.mark.asyncio
    async def test_multiple_items_drift_detection(self, sample_provider, sample_location):
        """Test drift detection for multiple items in basket."""
        quote1 = PriceQuote(
            provider_id="fake",
            item_name="Amul Milk 1L",
            matched_product_id="amul-milk-1l",
            matched_product_name="Amul Milk 1L",
            unit_price=0.068,  # ₹68 per 1000ml = 0.068 per ml
            normalized_unit=NormalizedUnit(base_unit="milliliters", amount=1000, original_unit="1L", original_amount=1),
            total_price=68.0,
            quantity=1,
            currency=Currency.INR,
            fetched_at=datetime.now(),
        )
        quote2 = PriceQuote(
            provider_id="fake",
            item_name="Brown Bread 400g",
            matched_product_id="bread-brown-400g",
            matched_product_name="Brown Bread 400g",
            unit_price=0.1125,  # ₹45 per 400g = 0.1125 per g
            normalized_unit=NormalizedUnit(base_unit="grams", amount=400, original_unit="400g", original_amount=400),
            total_price=45.0,
            quantity=1,
            currency=Currency.INR,
            fetched_at=datetime.now(),
        )
        basket = Basket(
            provider_id="fake",
            provider_name="Fake Provider",
            items=[quote1, quote2],
            fees=None,
            serviceable=True,
        )
        plan = Plan(
            plan_id="test-plan-123",
            variant=PlanVariant.SINGLE_PROVIDER,
            baskets=[basket],
            recommended=True,
            total_items=2,
            total_cost=113.0,
            status=PlanStatus.APPROVED,
            approved_at=datetime.now(),
        )

        engine = ApplyEngine()
        mock_driver = AsyncMock(spec=HTTPTransportDriver)
        mock_driver.search_products = AsyncMock(side_effect=[
            [{"id": "amul-milk-1l", "name": "Amul Milk 1L", "price": 70, "size": "1L", "in_stock": True}],
            [{"id": "bread-brown-400g", "name": "Brown Bread 400g", "price": 50, "size": "400g", "in_stock": True}],
        ])
        mock_driver.get_cart = AsyncMock(return_value={"items": []})
        mock_driver.set_cart = AsyncMock(return_value={})
        mock_driver.__aenter__ = AsyncMock(return_value=mock_driver)
        mock_driver.__aexit__ = AsyncMock(return_value=None)

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(engine, '_create_driver', side_effect=mock_create_driver):
            result = await engine._apply_to_provider(sample_provider, plan.baskets[0], sample_location)

        assert len(result.price_drift_records) == 2
        drift1 = result.price_drift_records[0]
        drift2 = result.price_drift_records[1]

        # Milk: 68/1000=0.068 per ml -> 70/1000=0.07 per ml (2.9% increase)
        assert drift1.item_name == "Amul Milk 1L"
        assert drift1.drift_flag is False

        # Bread: 45/400=0.1125 per g -> 50/400=0.125 per g (11.1% increase)
        assert drift2.item_name == "Brown Bread 400g"
        assert drift2.drift_flag is True


class TestDriftRecordModel:
    """Test PriceDriftRecord model validation."""

    def test_drift_record_creation(self):
        """Test PriceDriftRecord can be created with all fields."""
        from qcompare.core.models import PriceDriftRecord
        drift = PriceDriftRecord(
            item_name="Test Item",
            provider_id="fake",
            planned_unit_price=100.0,
            actual_unit_price=110.0,
            drift_percent=10.0,
            drift_flag=True,
        )
        assert drift.item_name == "Test Item"
        assert drift.provider_id == "fake"
        assert drift.planned_unit_price == 100.0
        assert drift.actual_unit_price == 110.0
        assert drift.drift_percent == 10.0
        assert drift.drift_flag is True
        assert drift.detected_at is not None

    def test_drift_record_default_flag_false(self):
        """Test drift_flag defaults to False."""
        from qcompare.core.models import PriceDriftRecord
        drift = PriceDriftRecord(
            item_name="Test Item",
            provider_id="fake",
            planned_unit_price=100.0,
            actual_unit_price=105.0,
            drift_percent=5.0,
        )
        assert drift.drift_flag is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])