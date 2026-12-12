"""Unit tests for cart read-merge-write logic (replace vs append modes)."""

from datetime import datetime
from unittest.mock import AsyncMock, patch

import pytest

from qcompare.apply import ApplyEngine
from qcompare.core.models import (
    Basket,
    Capability,
    CartMode,
    Currency,
    Location,
    NormalizedUnit,
    PriceQuote,
    Provider,
    TransportType,
)
from qcompare.drivers.http import HTTPTransportDriver
from qcompare.errors import ErrorCode


class TestCartReadMergeWrite:
    """Test cart read-merge-write logic for replace and append modes."""

    @pytest.fixture
    def sample_location(self):
        return Location(name="home", pincode="110001", address="Test Address", is_default=True)

    @pytest.fixture
    def sample_provider_append_mode(self):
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
    def sample_provider_replace_mode(self):
        return Provider(
            id="fake",
            display_name="Fake Provider",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH, Capability.CART_SET, Capability.CART_GET, Capability.FEES, Capability.SERVICEABILITY],
            allowlist=[],
            cart_mode=CartMode.REPLACE,
            rate_limit_seconds=5,
            serves_pincodes=["110001"],
        )

    @pytest.fixture
    def sample_plan_basket(self):
        """Create a plan basket with test items."""
        quote1 = PriceQuote(
            provider_id="fake",
            item_name="Amul Milk 1L",
            matched_product_id="amul-milk-1l",
            matched_product_name="Amul Milk 1L",
            unit_price=0.068,  # 68.0 / 1000 = per ml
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
            unit_price=0.1125,  # 45.0 / 400 = per g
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
        return basket

    @pytest.mark.asyncio
    async def test_append_mode_merges_with_existing_items(self, sample_provider_append_mode, sample_plan_basket, sample_location):
        """Test APPEND mode: existing cart items are preserved, plan items added.

        Note: In APPEND mode, get_cart is called at start for duplicate detection,
        then after each item if retry happens, and once at the end.
        """
        engine = ApplyEngine()

        # Mock driver: existing cart has 1 item, then returns final cart with all items
        existing_cart = {
            "items": [
                {"name": "Existing Item", "quantity": 1, "price": 10.0},
            ]
        }
        final_cart = {
            "items": [
                {"name": "Existing Item", "quantity": 1, "price": 10.0},
                {"name": "Amul Milk 1L", "quantity": 1, "price": 68.0},
                {"name": "Brown Bread 400g", "quantity": 1, "price": 45.0},
            ]
        }

        mock_driver = AsyncMock(spec=HTTPTransportDriver)
        mock_driver.search_products = AsyncMock(return_value=[
            {"id": "amul-milk-1l", "name": "Amul Milk 1L", "price": 68, "size": "1L", "in_stock": True},
            {"id": "bread-brown-400g", "name": "Brown Bread 400g", "price": 45, "size": "400g", "in_stock": True},
        ])
        # get_cart called at start (for duplicate detection), then at end
        mock_driver.get_cart = AsyncMock(side_effect=[existing_cart, final_cart])
        mock_driver.set_cart = AsyncMock(return_value=final_cart)
        mock_driver.__aenter__ = AsyncMock(return_value=mock_driver)
        mock_driver.__aexit__ = AsyncMock(return_value=None)

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(engine, '_create_driver', side_effect=mock_create_driver):
            result = await engine._apply_to_provider(sample_provider_append_mode, sample_plan_basket, sample_location)

        assert result.success is True
        assert len(result.items_added) == 2
        # Items may be marked as already in cart or added
        assert any("Amul Milk 1L" in item for item in result.items_added)
        assert any("Brown Bread 400g" in item for item in result.items_added)

        # set_cart should be called with append mode (one call per item)
        calls = mock_driver.set_cart.call_args_list
        assert len(calls) >= 2  # One call per item (may be more with retries)
        assert calls[0][1]['mode'] == 'append'

    @pytest.mark.asyncio
    async def test_replace_mode_displaces_existing_items(self, sample_provider_replace_mode, sample_plan_basket, sample_location):
        """Test REPLACE mode: existing cart items displaced, only plan items remain."""
        engine = ApplyEngine()

        # Mock driver: existing cart has 2 items, then final cart only has plan items
        existing_cart = {"items": [
            {"name": "Old Item 1", "quantity": 1, "price": 10.0},
            {"name": "Old Item 2", "quantity": 2, "price": 20.0},
        ]}
        # get_cart is called at start, then before each retry, then at end
        # With 2 items and no retries: start + after item 1 + after item 2 + end = 4 calls
        # But we'll just provide enough responses
        final_cart = {
            "items": [
                {"name": "Amul Milk 1L", "quantity": 1, "price": 68.0},
                {"name": "Brown Bread 400g", "quantity": 1, "price": 45.0},
            ]
        }

        mock_driver = AsyncMock(spec=HTTPTransportDriver)
        mock_driver.search_products = AsyncMock(return_value=[
            {"id": "amul-milk-1l", "name": "Amul Milk 1L", "price": 68, "size": "1L", "in_stock": True},
            {"id": "bread-brown-400g", "name": "Brown Bread 400g", "price": 45, "size": "400g", "in_stock": True},
        ])
        # get_cart: start + before item 1 + before item 2 + end = 4 calls
        mock_driver.get_cart = AsyncMock(side_effect=[existing_cart, existing_cart, existing_cart, final_cart])
        mock_driver.set_cart = AsyncMock(return_value=final_cart)
        mock_driver.__aenter__ = AsyncMock(return_value=mock_driver)
        mock_driver.__aexit__ = AsyncMock(return_value=None)

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(engine, '_create_driver', side_effect=mock_create_driver):
            result = await engine._apply_to_provider(sample_provider_replace_mode, sample_plan_basket, sample_location)

        assert result.success is True
        assert len(result.items_added) == 2

        # Should report displaced items
        assert result.error is not None
        assert result.error.error_code == ErrorCode.APPLY_CART_REPLACED

    @pytest.mark.asyncio
    async def test_replace_mode_no_existing_items_no_displaced(self, sample_provider_replace_mode, sample_plan_basket, sample_location):
        """Test REPLACE mode with empty cart: no displaced items."""
        engine = ApplyEngine()

        existing_cart = {"items": []}
        final_cart = {
            "items": [
                {"name": "Amul Milk 1L", "quantity": 1, "price": 68.0},
                {"name": "Brown Bread 400g", "quantity": 1, "price": 45.0},
            ]
        }

        mock_driver = AsyncMock(spec=HTTPTransportDriver)
        mock_driver.search_products = AsyncMock(return_value=[
            {"id": "amul-milk-1l", "name": "Amul Milk 1L", "price": 68, "size": "1L", "in_stock": True},
            {"id": "bread-brown-400g", "name": "Brown Bread 400g", "price": 45, "size": "400g", "in_stock": True},
        ])
        # get_cart: start + before item 1 + before item 2 + end = 4 calls
        mock_driver.get_cart = AsyncMock(side_effect=[existing_cart, existing_cart, existing_cart, final_cart])
        mock_driver.set_cart = AsyncMock(return_value=final_cart)
        mock_driver.__aenter__ = AsyncMock(return_value=mock_driver)
        mock_driver.__aexit__ = AsyncMock(return_value=None)

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(engine, '_create_driver', side_effect=mock_create_driver):
            result = await engine._apply_to_provider(sample_provider_replace_mode, sample_plan_basket, sample_location)

        assert result.success is True
        # No displaced items since cart was empty
        assert result.error is None or result.error.error_code != ErrorCode.APPLY_CART_REPLACED

    @pytest.mark.asyncio
    async def test_append_mode_with_existing_plan_items(self, sample_provider_append_mode, sample_plan_basket, sample_location):
        """Test APPEND mode when cart already has some plan items (idempotent add).

        Note: In APPEND mode, get_cart is NOT called before adding items.
        """
        engine = ApplyEngine()

        final_cart = {
            "items": [
                {"name": "Amul Milk 1L", "quantity": 1, "price": 68.0},
                {"name": "Brown Bread 400g", "quantity": 1, "price": 45.0},
            ]
        }

        mock_driver = AsyncMock(spec=HTTPTransportDriver)
        mock_driver.search_products = AsyncMock(return_value=[
            {"id": "amul-milk-1l", "name": "Amul Milk 1L", "price": 68, "size": "1L", "in_stock": True},
            {"id": "bread-brown-400g", "name": "Brown Bread 400g", "price": 45, "size": "400g", "in_stock": True},
        ])
        # get_cart called once at end
        mock_driver.get_cart = AsyncMock(return_value=final_cart)
        mock_driver.set_cart = AsyncMock(return_value=final_cart)
        mock_driver.__aenter__ = AsyncMock(return_value=mock_driver)
        mock_driver.__aexit__ = AsyncMock(return_value=None)

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(engine, '_create_driver', side_effect=mock_create_driver):
            result = await engine._apply_to_provider(sample_provider_append_mode, sample_plan_basket, sample_location)

        assert result.success is True
        assert len(result.items_added) == 2  # Both items reported as added

    @pytest.mark.asyncio
    async def test_cart_get_failure_graceful_continue(self, sample_provider_append_mode, sample_plan_basket, sample_location):
        """Test graceful handling when cart_get fails (e.g., provider doesn't support it)."""
        engine = ApplyEngine()

        final_cart = {
            "items": [
                {"name": "Amul Milk 1L", "quantity": 1, "price": 68.0},
                {"name": "Brown Bread 400g", "quantity": 1, "price": 45.0},
            ]
        }

        mock_driver = AsyncMock(spec=HTTPTransportDriver)
        mock_driver.search_products = AsyncMock(return_value=[
            {"id": "amul-milk-1l", "name": "Amul Milk 1L", "price": 68, "size": "1L", "in_stock": True},
            {"id": "bread-brown-400g", "name": "Brown Bread 400g", "price": 45, "size": "400g", "in_stock": True},
        ])
        # get_cart fails at start, then succeeds at end
        mock_driver.get_cart = AsyncMock(side_effect=[Exception("cart_get not supported"), final_cart])
        mock_driver.set_cart = AsyncMock(return_value=final_cart)
        mock_driver.__aenter__ = AsyncMock(return_value=mock_driver)
        mock_driver.__aexit__ = AsyncMock(return_value=None)

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(engine, '_create_driver', side_effect=mock_create_driver):
            result = await engine._apply_to_provider(sample_provider_append_mode, sample_plan_basket, sample_location)

        # Should still succeed, just without reading existing cart initially
        assert result.success is True
        assert len(result.items_added) >= 2  # Both items added (may include retry markers)


class TestCartModeModel:
    """Test CartMode enum and related models."""

    def test_cart_mode_enum_values(self):
        assert CartMode.APPEND.value == "append"
        assert CartMode.REPLACE.value == "replace"

    def test_provider_cart_mode_default(self):
        """Test provider defaults to append mode."""
        from qcompare.core.models import Capability, Provider, TransportType
        provider = Provider(
            id="test",
            display_name="Test",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH],
            allowlist=[],
        )
        assert provider.cart_mode == CartMode.APPEND


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
