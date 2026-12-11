"""Integration tests for search-only partial providers in qcompare."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from qcompare.core.models import (
    Provider,
    Location,
    GroceryItem,
    Capability,
    TransportType,
    CartMode,
    Currency,
    PriceQuote,
    NormalizedUnit,
    MatchConfidence,
    FeeBreakdown,
    Basket,
)
from qcompare.compare import compare_prices, ComparisonOrchestrator
from qcompare.core.planner import PlanGenerator
from qcompare.registry.loader import ProviderLoader
from qcompare.registry.capability import is_search_only, requires_manual_add


class TestSearchOnlyProvider:
    """Tests for search-only partial providers."""

    @pytest.fixture
    def search_only_provider(self):
        """Provider with only search capability (no cart_set)."""
        return Provider(
            id="search-only",
            display_name="Search Only Provider",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH, Capability.SERVICEABILITY],
            allowlist=[],
            request_templates={},
            response_mappings={},
            cart_mode=CartMode.APPEND,
            rate_limit_seconds=5,
            serves_pincodes=[],
            currency=Currency.INR,
        )

    @pytest.fixture
    def full_provider(self):
        """Provider with all capabilities including cart_set."""
        return Provider(
            id="full-provider",
            display_name="Full Provider",
            transport=TransportType.HTTP,
            capabilities=[
                Capability.SEARCH,
                Capability.SERVICEABILITY,
                Capability.CART_GET,
                Capability.CART_SET,
                Capability.FEES,
            ],
            allowlist=[],
            request_templates={},
            response_mappings={},
            cart_mode=CartMode.APPEND,
            rate_limit_seconds=5,
            serves_pincodes=[],
            currency=Currency.INR,
        )

    @pytest.fixture
    def location_home(self):
        """Home location."""
        return Location(
            name="home",
            pincode="400001",
            address="123 Home Street, Mumbai",
            is_default=True,
        )

    @pytest.fixture
    def grocery_items(self):
        """Sample grocery items."""
        return [
            GroceryItem(name="Amul Milk", brand="Amul", size="1L", quantity=1),
            GroceryItem(name="Brown Bread", brand="Modern", size="400g", quantity=1),
        ]

    def _create_mock_driver(self, search_results=None):
        """Create a mock driver with configurable search results."""
        if search_results is None:
            search_results = [
                {"id": "prod-1", "name": "Amul Milk 1L", "price": 68, "size": "1L", "brand": "Amul", "in_stock": True},
                {"id": "prod-2", "name": "Brown Bread 400g", "price": 45, "size": "400g", "brand": "Modern", "in_stock": True},
            ]

        class MockDriver:
            def __init__(self):
                self.search_products = AsyncMock(return_value=search_results)

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

        return MockDriver()

    @pytest.mark.asyncio
    async def test_search_only_provider_flagged_in_comparison(
        self, search_only_provider, location_home, grocery_items
    ):
        """Search-only provider should appear in comparison with manual_add_needed=True."""
        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"search-only": search_only_provider}
        orchestrator.provider_loader = mock_loader

        mock_driver = self._create_mock_driver()

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            baskets = await orchestrator.compare(grocery_items, location_home)

        assert len(baskets) == 1
        basket = baskets[0]
        assert basket.provider_id == "search-only"
        assert basket.serviceable is True
        assert basket.manual_add_needed is True

    @pytest.mark.asyncio
    async def test_full_provider_not_flagged(
        self, full_provider, location_home, grocery_items
    ):
        """Full provider with cart_set should NOT be flagged."""
        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"full-provider": full_provider}
        orchestrator.provider_loader = mock_loader

        mock_driver = self._create_mock_driver()

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            baskets = await orchestrator.compare(grocery_items, location_home)

        assert len(baskets) == 1
        basket = baskets[0]
        assert basket.provider_id == "full-provider"
        assert basket.serviceable is True
        assert basket.manual_add_needed is False

    @pytest.mark.asyncio
    async def test_mixed_providers_search_only_flagged(
        self, search_only_provider, full_provider, location_home, grocery_items
    ):
        """When both types present, only search-only should be flagged."""
        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {
            "search-only": search_only_provider,
            "full-provider": full_provider,
        }
        orchestrator.provider_loader = mock_loader

        mock_driver = self._create_mock_driver()

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            baskets = await orchestrator.compare(grocery_items, location_home)

        assert len(baskets) == 2

        search_basket = next(b for b in baskets if b.provider_id == "search-only")
        full_basket = next(b for b in baskets if b.provider_id == "full-provider")

        assert search_basket.manual_add_needed is True
        assert full_basket.manual_add_needed is False

    @pytest.mark.asyncio
    async def test_is_search_only_utility(self, search_only_provider, full_provider):
        """is_search_only utility should correctly identify search-only providers."""
        assert is_search_only(search_only_provider) is True
        assert is_search_only(full_provider) is False

    @pytest.mark.asyncio
    async def test_requires_manual_add_utility(self, search_only_provider, full_provider):
        """requires_manual_add utility should match is_search_only."""
        assert requires_manual_add(search_only_provider) is True
        assert requires_manual_add(full_provider) is False

    @pytest.mark.asyncio
    async def test_plan_generator_notes_manual_add(
        self, search_only_provider, full_provider, location_home, grocery_items
    ):
        """Plan generator should handle search-only providers correctly."""
        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {
            "search-only": search_only_provider,
            "full-provider": full_provider,
        }
        orchestrator.provider_loader = mock_loader

        mock_driver = self._create_mock_driver()

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            baskets = await orchestrator.compare(grocery_items, location_home)

        # Generate plans
        generator = PlanGenerator()
        plans = generator.generate_plans(baskets)

        assert len(plans) >= 1

        # Check that search-only provider is marked in plan
        for plan in plans:
            for basket in plan.baskets:
                if basket.provider_id == "search-only":
                    assert basket.manual_add_needed is True
                elif basket.provider_id == "full-provider":
                    assert basket.manual_add_needed is False

    @pytest.mark.asyncio
    async def test_single_provider_plan_with_search_only(
        self, search_only_provider, location_home, grocery_items
    ):
        """Single provider plan should work with only search-only provider."""
        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"search-only": search_only_provider}
        orchestrator.provider_loader = mock_loader

        mock_driver = self._create_mock_driver()

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            baskets = await orchestrator.compare(grocery_items, location_home)

        # Generate plans
        generator = PlanGenerator()
        plans = generator.generate_plans(baskets)

        # Should still generate a plan (single provider)
        assert len(plans) >= 1

        single_plan = next((p for p in plans if p.variant.value == "single_provider"), None)
        assert single_plan is not None

        # Plan should include search-only provider
        assert len(single_plan.baskets) == 1
        assert single_plan.baskets[0].provider_id == "search-only"
        assert single_plan.baskets[0].manual_add_needed is True

    @pytest.mark.asyncio
    async def test_compare_prices_convenience_function(
        self, search_only_provider, location_home, grocery_items
    ):
        """Test compare_prices convenience function with search-only provider."""
        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"search-only": search_only_provider}

        mock_driver = self._create_mock_driver()

        def create_new_mock_driver():
            class NewMockDriver:
                def __init__(self):
                    pass

                async def search_products(self, query, pincode, address=None):
                    return [
                        {"id": "prod-1", "name": "Amul Milk 1L", "price": 68, "size": "1L", "brand": "Amul", "in_stock": True},
                        {"id": "prod-2", "name": "Brown Bread 400g", "price": 45, "size": "400g", "brand": "Modern", "in_stock": True},
                    ]

                async def __aenter__(self):
                    return self

                async def __aexit__(self, *args):
                    return None
            return NewMockDriver()

        async def mock_create_driver(provider):
            return create_new_mock_driver()

        with patch('qcompare.compare.ProviderLoader', return_value=mock_loader):
            with patch('qcompare.compare.ComparisonOrchestrator._create_driver', side_effect=mock_create_driver):
                baskets = await compare_prices(grocery_items, location_home)

        assert len(baskets) == 1
        assert baskets[0].provider_id == "search-only"
        assert baskets[0].manual_add_needed is True


class TestPartialProviderCapability:
    """Tests for partial provider capability detection."""

    def test_provider_with_search_no_cart_set(self):
        """Provider with search but no cart_set should be search-only."""
        provider = Provider(
            id="test",
            display_name="Test",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH, Capability.SERVICEABILITY],
            allowlist=[],
            request_templates={},
            response_mappings={},
            cart_mode=CartMode.APPEND,
            rate_limit_seconds=5,
            serves_pincodes=[],
            currency=Currency.INR,
        )
        assert is_search_only(provider) is True
        assert requires_manual_add(provider) is True

    def test_provider_with_search_and_cart_set(self):
        """Provider with search and cart_set should NOT be search-only."""
        provider = Provider(
            id="test",
            display_name="Test",
            transport=TransportType.HTTP,
            capabilities=[
                Capability.SEARCH,
                Capability.SERVICEABILITY,
                Capability.CART_SET,
            ],
            allowlist=[],
            request_templates={},
            response_mappings={},
            cart_mode=CartMode.APPEND,
            rate_limit_seconds=5,
            serves_pincodes=[],
            currency=Currency.INR,
        )
        assert is_search_only(provider) is False
        assert requires_manual_add(provider) is False

    def test_provider_without_search(self):
        """Provider without search should NOT be search-only."""
        provider = Provider(
            id="test",
            display_name="Test",
            transport=TransportType.HTTP,
            capabilities=[Capability.SERVICEABILITY, Capability.CART_SET],
            allowlist=[],
            request_templates={},
            response_mappings={},
            cart_mode=CartMode.APPEND,
            rate_limit_seconds=5,
            serves_pincodes=[],
            currency=Currency.INR,
        )
        assert is_search_only(provider) is False
        assert requires_manual_add(provider) is False  # Has cart_set, so no manual add needed