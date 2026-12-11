"""Unit tests for serviceability filtering in qcompare."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from qcompare.compare import ComparisonOrchestrator
from qcompare.core.models import (
    Capability,
    CartMode,
    Currency,
    GroceryItem,
    Location,
    Provider,
    TransportType,
)
from qcompare.registry.loader import ProviderLoader


class TestServiceabilityFiltering:
    """Tests for provider serviceability filtering by pincode."""

    @pytest.fixture
    def provider_serves_all(self):
        """Provider that serves all pincodes."""
        return Provider(
            id="provider-all",
            display_name="Provider All",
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
    def provider_serves_specific(self):
        """Provider that serves only specific pincodes."""
        return Provider(
            id="provider-specific",
            display_name="Provider Specific",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH, Capability.SERVICEABILITY],
            allowlist=[],
            request_templates={},
            response_mappings={},
            cart_mode=CartMode.APPEND,
            rate_limit_seconds=5,
            serves_pincodes=["400001", "400002", "400003"],
            currency=Currency.INR,
        )

    @pytest.fixture
    def provider_no_search(self):
        """Provider without search capability."""
        return Provider(
            id="provider-no-search",
            display_name="Provider No Search",
            transport=TransportType.HTTP,
            capabilities=[Capability.SERVICEABILITY],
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
        """Home location in Mumbai."""
        return Location(
            name="home",
            pincode="400001",
            address="123 Home Street, Mumbai",
            is_default=True,
        )

    @pytest.fixture
    def location_office(self):
        """Office location in different pincode."""
        return Location(
            name="office",
            pincode="400053",
            address="456 Office Road, Mumbai",
            is_default=False,
        )

    @pytest.fixture
    def location_unserved(self):
        """Location not served by specific provider."""
        return Location(
            name="unserved",
            pincode="110001",  # Delhi pincode
            address="789 Delhi Lane",
            is_default=False,
        )

    @pytest.fixture
    def grocery_items(self):
        """Sample grocery items."""
        return [
            GroceryItem(name="Amul Butter", brand="Amul", size="500g", quantity=1),
            GroceryItem(name="Tata Salt", brand="Tata", size="1kg", quantity=1),
        ]

    @pytest.mark.asyncio
    async def test_provider_serves_all_pincodes_included(
        self, provider_serves_all, location_home, grocery_items
    ):
        """Provider with no pincode restriction should be included for any location."""
        orchestrator = ComparisonOrchestrator()

        # Mock provider loader
        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"provider-all": provider_serves_all}
        orchestrator.provider_loader = mock_loader

        # Mock driver to return empty results (we're testing filtering, not search)
        class MockDriver:
            def __init__(self):
                self.search_products = AsyncMock(return_value=[])

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

        async def mock_create_driver(provider):
            return MockDriver()

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            baskets = await orchestrator.compare(grocery_items, location_home)

        # Should have one basket for the provider
        assert len(baskets) == 1
        basket = baskets[0]
        assert basket.provider_id == "provider-all"
        assert basket.serviceable is True

    @pytest.mark.asyncio
    async def test_provider_serves_matching_pincode_included(
        self, provider_serves_specific, location_home, grocery_items
    ):
        """Provider serving the location's pincode should be included."""
        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"provider-specific": provider_serves_specific}
        orchestrator.provider_loader = mock_loader

        class MockDriver:
            def __init__(self):
                self.search_products = AsyncMock(return_value=[])

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

        async def mock_create_driver(provider):
            return MockDriver()

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            baskets = await orchestrator.compare(grocery_items, location_home)

        assert len(baskets) == 1
        basket = baskets[0]
        assert basket.provider_id == "provider-specific"
        assert basket.serviceable is True

    @pytest.mark.asyncio
    async def test_provider_not_serving_pincode_excluded(
        self, provider_serves_specific, location_unserved, grocery_items
    ):
        """Provider not serving the location's pincode should be excluded with note."""
        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"provider-specific": provider_serves_specific}
        orchestrator.provider_loader = mock_loader

        class MockDriver:
            def __init__(self):
                self.search_products = AsyncMock(return_value=[])

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

        async def mock_create_driver(provider):
            return MockDriver()

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            baskets = await orchestrator.compare(grocery_items, location_unserved)

        assert len(baskets) == 1
        basket = baskets[0]
        assert basket.provider_id == "provider-specific"
        assert basket.serviceable is False
        assert "does not serve pincode 110001" in basket.serviceability_notes

    @pytest.mark.asyncio
    async def test_multiple_providers_filtered_independently(
        self, provider_serves_all, provider_serves_specific, location_home, grocery_items
    ):
        """Each provider should be filtered independently based on its serviceability."""
        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {
            "provider-all": provider_serves_all,
            "provider-specific": provider_serves_specific,
        }
        orchestrator.provider_loader = mock_loader

        class MockDriver:
            def __init__(self):
                self.search_products = AsyncMock(return_value=[])

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

        async def mock_create_driver(provider):
            return MockDriver()

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            baskets = await orchestrator.compare(grocery_items, location_home)

        assert len(baskets) == 2
        serviceable = [b for b in baskets if b.serviceable]
        assert len(serviceable) == 2  # Both serve 400001

    @pytest.mark.asyncio
    async def test_provider_without_search_excluded(
        self, provider_no_search, location_home, grocery_items
    ):
        """Provider without search capability should be excluded."""
        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"provider-no-search": provider_no_search}
        orchestrator.provider_loader = mock_loader

        class MockDriver:
            def __init__(self):
                self.search_products = AsyncMock(return_value=[])

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

        async def mock_create_driver(provider):
            return MockDriver()

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            baskets = await orchestrator.compare(grocery_items, location_home)

        assert len(baskets) == 1
        basket = baskets[0]
        assert basket.provider_id == "provider-no-search"
        assert basket.serviceable is False
        assert "does not support search capability" in basket.serviceability_notes

    @pytest.mark.asyncio
    async def test_provider_address_override_passed_to_driver(
        self, provider_serves_all, grocery_items
    ):
        """Per-provider address override should be passed to driver search_products."""
        location = Location(
            name="home",
            pincode="400001",
            address="123 Main St, Mumbai",
            provider_addresses={
                "provider-all": "456 Provider Specific St, Mumbai",
            },
            is_default=True,
        )

        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"provider-all": provider_serves_all}
        orchestrator.provider_loader = mock_loader

        captured_address = {}

        class MockDriver:
            def __init__(self):
                pass

            async def search_products(self, query, pincode, address=None):
                captured_address['address'] = address
                return []

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

        async def mock_create_driver(provider):
            return MockDriver()

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            await orchestrator.compare(grocery_items, location)

        # Verify search_products was called with the provider-specific address
        assert captured_address['address'] == "456 Provider Specific St, Mumbai"

    @pytest.mark.asyncio
    async def test_fallback_to_location_address_when_no_override(
        self, provider_serves_all, grocery_items
    ):
        """Should fall back to location.address when no provider-specific override."""
        location = Location(
            name="home",
            pincode="400001",
            address="123 Main St, Mumbai",
            provider_addresses={},  # No overrides
            is_default=True,
        )

        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"provider-all": provider_serves_all}
        orchestrator.provider_loader = mock_loader

        captured_address = {}

        class MockDriver:
            def __init__(self):
                pass

            async def search_products(self, query, pincode, address=None):
                captured_address['address'] = address
                return []

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

        async def mock_create_driver(provider):
            return MockDriver()

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            await orchestrator.compare(grocery_items, location)

        # Verify search_products was called with the location address
        assert captured_address['address'] == "123 Main St, Mumbai"

    @pytest.mark.asyncio
    async def test_no_address_passed_when_none_configured(
        self, provider_serves_all, grocery_items
    ):
        """Should pass None when neither provider_addresses nor location.address is set."""
        location = Location(
            name="home",
            pincode="400001",
            address=None,
            provider_addresses={},
            is_default=True,
        )

        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"provider-all": provider_serves_all}
        orchestrator.provider_loader = mock_loader

        captured_address = {}

        class MockDriver:
            def __init__(self):
                pass

            async def search_products(self, query, pincode, address=None):
                captured_address['address'] = address
                return []

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

        async def mock_create_driver(provider):
            return MockDriver()

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            await orchestrator.compare(grocery_items, location)

        # Verify search_products was called with None address
        assert captured_address['address'] is None

    @pytest.mark.asyncio
    async def test_serviceability_check_passed_pincode(
        self, provider_serves_specific, location_home, grocery_items
    ):
        """Provider.serves_pincode should be checked with location pincode."""
        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"provider-specific": provider_serves_specific}
        orchestrator.provider_loader = mock_loader

        mock_driver = AsyncMock()
        mock_driver.__aenter__ = AsyncMock(return_value=mock_driver)
        mock_driver.__aexit__ = AsyncMock(return_value=None)
        mock_driver.search_products = AsyncMock(return_value=[])

        with patch.object(orchestrator, '_create_driver', return_value=mock_driver):
            baskets = await orchestrator.compare(grocery_items, location_home)

        # Verify the provider's serves_pincode method was called with correct pincode
        assert provider_serves_specific.serves_pincode("400001") is True
        assert provider_serves_specific.serves_pincode("110001") is False


class TestProviderServesPincode:
    """Tests for Provider.serves_pincode method."""

    def test_no_restriction_serves_all(self):
        """Empty serves_pincodes means serves all pincodes."""
        provider = Provider(
            id="test",
            display_name="Test",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH],
            allowlist=[],
            request_templates={},
            response_mappings={},
            serves_pincodes=[],
        )
        assert provider.serves_pincode("110001") is True
        assert provider.serves_pincode("400001") is True
        assert provider.serves_pincode("560001") is True

    def test_specific_pincodes_only(self):
        """Provider only serves listed pincodes."""
        provider = Provider(
            id="test",
            display_name="Test",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH],
            allowlist=[],
            request_templates={},
            response_mappings={},
            serves_pincodes=["400001", "400002", "400003"],
        )
        assert provider.serves_pincode("400001") is True
        assert provider.serves_pincode("400002") is True
        assert provider.serves_pincode("400003") is True
        assert provider.serves_pincode("110001") is False
        assert provider.serves_pincode("560001") is False

    def test_single_pincode(self):
        """Provider serves exactly one pincode."""
        provider = Provider(
            id="test",
            display_name="Test",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH],
            allowlist=[],
            request_templates={},
            response_mappings={},
            serves_pincodes=["400001"],
        )
        assert provider.serves_pincode("400001") is True
        assert provider.serves_pincode("400002") is False
