"""Integration tests for price comparison flow with fake provider."""

from unittest.mock import patch

import pytest

from qcompare.compare import compare_prices
from qcompare.core.models import GroceryItem, Location
from tests.fixtures.http_driver import create_test_http_driver


@pytest.fixture
def location():
    """Default test location."""
    return Location(
        name="home",
        pincode="110001",
        address="Test Address",
        is_default=True,
    )


@pytest.fixture
def sample_items():
    """Sample grocery items for testing."""
    return [
        GroceryItem(name="Amul Milk", brand="Amul", size="1L", quantity=1),
        GroceryItem(name="Brown Bread", brand="Modern", size="400g", quantity=1),
        GroceryItem(name="Eggs", brand="Farm Fresh", size="12pcs", quantity=1),
    ]


@pytest.fixture(autouse=True)
def patch_http_driver():
    """Patch HTTP driver to use test fixtures."""
    with patch("qcompare.drivers.http.create_http_driver", side_effect=create_test_http_driver):
        with patch("qcompare.compare.create_http_driver", side_effect=create_test_http_driver):
            yield


class TestCompareIntegration:
    """Integration tests for the full compare flow using fake provider."""

    async def test_compare_fake_provider_returns_baskets(self, sample_items, location):
        """Test that compare returns baskets from fake provider."""
        baskets = await compare_prices(sample_items, location)

        # Should have at least one basket (fake provider)
        assert len(baskets) >= 1

        # Find fake provider basket
        fake_basket = next((b for b in baskets if b.provider_id == "fake"), None)
        assert fake_basket is not None, "Fake provider basket not found"
        assert fake_basket.serviceable is True
        assert fake_basket.provider_name == "Fake Provider (Test)"

    async def test_compare_fake_provider_has_items(self, sample_items, location):
        """Test that fake provider basket has matched items."""
        baskets = await compare_prices(sample_items, location)
        fake_basket = next((b for b in baskets if b.provider_id == "fake"), None)

        assert fake_basket is not None
        # Should have matched items
        assert len(fake_basket.items) >= 1

        # Check first item has required fields
        item = fake_basket.items[0]
        assert item.provider_id == "fake"
        assert item.item_name in ["Amul Milk", "Brown Bread", "Eggs"]
        assert item.matched_product_id is not None
        assert item.matched_product_name is not None
        assert item.unit_price > 0
        assert item.normalized_unit is not None
        assert item.quantity == 1
        assert item.currency.value == "INR"
        assert item.fetched_at is not None
        assert item.confidence is not None

    async def test_compare_normalized_unit_prices(self, sample_items, location):
        """Test that unit prices are properly normalized."""
        baskets = await compare_prices(sample_items, location)
        fake_basket = next((b for b in baskets if b.provider_id == "fake"), None)

        assert fake_basket is not None

        for item in fake_basket.items:
            # Unit price should be per base unit (grams, ml, count)
            assert item.unit_price > 0

            # Normalized unit should have base_unit
            assert item.normalized_unit.base_unit in ["grams", "milliliters", "count"]
            assert item.normalized_unit.amount > 0

    async def test_compare_basket_totals_with_fees(self, sample_items, location):
        """Test that basket totals include fees."""
        baskets = await compare_prices(sample_items, location)
        fake_basket = next((b for b in baskets if b.provider_id == "fake"), None)

        assert fake_basket is not None
        assert fake_basket.fees is not None

        # Check fees structure
        fees = fake_basket.fees
        assert fees.subtotal > 0
        assert fees.delivery_fee >= 0
        assert fees.handling_fee >= 0
        assert fees.small_cart_fee >= 0
        assert fees.total == fees.subtotal + fees.delivery_fee + fees.handling_fee + fees.small_cart_fee

    async def test_compare_provenance_enforcement(self, sample_items, location):
        """Test that PriceQuotes have provenance (fetched_at, provider_id)."""
        baskets = await compare_prices(sample_items, location)
        fake_basket = next((b for b in baskets if b.provider_id == "fake"), None)

        assert fake_basket is not None

        for item in fake_basket.items:
            # Every item must have fetched_at and provider_id
            assert item.fetched_at is not None, "Missing fetched_at"
            assert item.provider_id == "fake", "Missing provider_id"
            assert item.matched_product_id is not None, "Missing matched_product_id"

    async def test_compare_graceful_degradation_unknown_provider(self, location):
        """Test graceful degradation when provider fails."""
        # Create a non-existent provider ID
        items = [GroceryItem(name="Milk", size="1L", quantity=1)]

        # This should raise an error since no enabled providers found
        from qcompare.errors import ErrorCode, QCompareError
        try:
            baskets = await compare_prices(items, location, provider_ids=["nonexistent"])
            # If it doesn't raise, should return empty list
            assert baskets == []
        except QCompareError as e:
            assert e.apply_error.error_code == ErrorCode.PROVIDER_MISSING_CAPABILITY

    async def test_compare_manual_add_needed_flag(self, sample_items, location):
        """Test that search-only providers are flagged correctly."""
        baskets = await compare_prices(sample_items, location)
        fake_basket = next((b for b in baskets if b.provider_id == "fake"), None)

        assert fake_basket is not None
        # Fake provider has cart_set capability, so manual_add_needed should be False
        assert fake_basket.manual_add_needed is False

    async def test_compare_provider_timestamps(self, sample_items, location):
        """Test that baskets have timestamps."""
        baskets = await compare_prices(sample_items, location)
        fake_basket = next((b for b in baskets if b.provider_id == "fake"), None)

        assert fake_basket is not None
        assert fake_basket.fetched_at is not None


class TestCompareCLI:
    """Test CLI compare command integration."""

    def test_cli_compare_help(self):
        """Test that CLI compare command exists."""
        from typer.testing import CliRunner

        from qcompare.interfaces.cli import app

        runner = CliRunner()
        result = runner.invoke(app, ["compare", "--help"])
        assert result.exit_code == 0
        assert "compare" in result.output.lower()


class TestCompareMCP:
    """Test MCP compare tool integration."""

    async def test_mcp_compare_tool(self, sample_items, location, patch_http_driver):
        """Test MCP compare tool."""
        from unittest.mock import patch
        from qcompare.interfaces.mcp_server import _tool_compare, _get_location
        from qcompare.config import get_default_location

        # Mock config functions to return our test location
        with patch("qcompare.interfaces.mcp_server.get_location") as mock_get_location, \
             patch("qcompare.interfaces.mcp_server.get_default_location") as mock_get_default_location:
            mock_get_location.return_value = location
            mock_get_default_location.return_value = location

            items_data = [{"name": item.name, "brand": item.brand, "size": item.size, "quantity": item.quantity} for item in sample_items]
            args = {"items": items_data, "location": location.name}

            result = await _tool_compare(args)

            assert result.is_error is False
            import json
            data = json.loads(result.content[0].text)
            assert isinstance(data, list)
            assert len(data) >= 1

            # Check fake provider in results
            fake_data = next((b for b in data if b["provider_id"] == "fake"), None)
            assert fake_data is not None
            assert fake_data["serviceable"] is True
            assert "items" in fake_data
            assert len(fake_data["items"]) >= 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
