"""Integration tests for multi-location compare in qcompare."""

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
from qcompare.registry.loader import ProviderLoader


class TestMultiLocationCompare:
    """Integration tests for comparing prices across multiple locations."""

    @pytest.fixture
    def fake_provider(self):
        """Fake provider that serves all pincodes."""
        return Provider(
            id="fake",
            display_name="Fake Provider",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH, Capability.SERVICEABILITY, Capability.CART_GET, Capability.CART_SET, Capability.FEES],
            allowlist=[],
            request_templates={},
            response_mappings={},
            cart_mode=CartMode.APPEND,
            rate_limit_seconds=5,
            serves_pincodes=[],
            currency=Currency.INR,
        )

    @pytest.fixture
    def mumbai_provider(self):
        """Provider that only serves Mumbai pincodes."""
        return Provider(
            id="mumbai-only",
            display_name="Mumbai Only",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH, Capability.SERVICEABILITY, Capability.CART_GET, Capability.CART_SET, Capability.FEES],
            allowlist=[],
            request_templates={},
            response_mappings={},
            cart_mode=CartMode.APPEND,
            rate_limit_seconds=5,
            serves_pincodes=["400001", "400002", "400003", "400053"],
            currency=Currency.INR,
        )

    @pytest.fixture
    def delhi_provider(self):
        """Provider that only serves Delhi pincodes."""
        return Provider(
            id="delhi-only",
            display_name="Delhi Only",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH, Capability.SERVICEABILITY, Capability.CART_GET, Capability.CART_SET, Capability.FEES],
            allowlist=[],
            request_templates={},
            response_mappings={},
            cart_mode=CartMode.APPEND,
            rate_limit_seconds=5,
            serves_pincodes=["110001", "110002", "110003"],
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
        """Office location in Mumbai (different pincode)."""
        return Location(
            name="office",
            pincode="400053",
            address="456 Office Road, Mumbai",
            is_default=False,
        )

    @pytest.fixture
    def location_delhi(self):
        """Location in Delhi."""
        return Location(
            name="delhi",
            pincode="110001",
            address="789 Delhi Lane, New Delhi",
            is_default=False,
        )

    @pytest.fixture
    def grocery_items(self):
        """Sample grocery items for testing."""
        return [
            GroceryItem(name="Amul Butter", brand="Amul", size="500g", quantity=1),
            GroceryItem(name="Tata Salt", brand="Tata", size="1kg", quantity=1),
            GroceryItem(name="Nestle Milk", brand="Nestle", size="1L", quantity=2),
        ]

    def _create_mock_driver(self, search_results=None):
        """Create a mock driver with configurable search results."""
        if search_results is None:
            # Default: return some mock products
            search_results = [
                {"id": "prod-1", "name": "Amul Butter 500g", "price": 60.0, "size": "500g", "brand": "Amul", "in_stock": True},
                {"id": "prod-2", "name": "Tata Salt 1kg", "price": 25.0, "size": "1kg", "brand": "Tata", "in_stock": True},
                {"id": "prod-3", "name": "Nestle Milk 1L", "price": 55.0, "size": "1L", "brand": "Nestle", "in_stock": True},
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
    async def test_compare_at_home_location(self, fake_provider, location_home, grocery_items):
        """Compare prices at home location (Mumbai)."""
        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"fake": fake_provider}
        orchestrator.provider_loader = mock_loader

        mock_driver = self._create_mock_driver()

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            baskets = await orchestrator.compare(grocery_items, location_home)

        assert len(baskets) == 1
        basket = baskets[0]
        assert basket.provider_id == "fake"
        assert basket.serviceable is True
        assert basket.provider_name == "Fake Provider"

    @pytest.mark.asyncio
    async def test_compare_at_office_location(self, fake_provider, location_office, grocery_items):
        """Compare prices at office location (different Mumbai pincode)."""
        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"fake": fake_provider}
        orchestrator.provider_loader = mock_loader

        mock_driver = self._create_mock_driver()

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            baskets = await orchestrator.compare(grocery_items, location_office)

        assert len(baskets) == 1
        basket = baskets[0]
        assert basket.provider_id == "fake"
        assert basket.serviceable is True

    @pytest.mark.asyncio
    async def test_provider_filtered_by_serviceability_mumbai(
        self, mumbai_provider, delhi_provider, location_home, grocery_items
    ):
        """Mumbai provider included, Delhi provider excluded for Mumbai location."""
        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {
            "mumbai-only": mumbai_provider,
            "delhi-only": delhi_provider,
        }
        orchestrator.provider_loader = mock_loader

        mock_driver = self._create_mock_driver()

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            baskets = await orchestrator.compare(grocery_items, location_home)

        assert len(baskets) == 2

        mumbai_basket = next(b for b in baskets if b.provider_id == "mumbai-only")
        delhi_basket = next(b for b in baskets if b.provider_id == "delhi-only")

        assert mumbai_basket.serviceable is True
        assert delhi_basket.serviceable is False
        assert "does not serve pincode 400001" in delhi_basket.serviceability_notes

    @pytest.mark.asyncio
    async def test_provider_filtered_by_serviceability_delhi(
        self, mumbai_provider, delhi_provider, location_delhi, grocery_items
    ):
        """Delhi provider included, Mumbai provider excluded for Delhi location."""
        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {
            "mumbai-only": mumbai_provider,
            "delhi-only": delhi_provider,
        }
        orchestrator.provider_loader = mock_loader

        mock_driver = self._create_mock_driver()

        async def mock_create_driver(provider):
            return mock_driver

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            baskets = await orchestrator.compare(grocery_items, location_delhi)

        assert len(baskets) == 2

        mumbai_basket = next(b for b in baskets if b.provider_id == "mumbai-only")
        delhi_basket = next(b for b in baskets if b.provider_id == "delhi-only")

        assert mumbai_basket.serviceable is False
        assert "does not serve pincode 110001" in mumbai_basket.serviceability_notes
        assert delhi_basket.serviceable is True

    @pytest.mark.asyncio
    async def test_provider_address_override_used(
        self, fake_provider, grocery_items
    ):
        """Per-provider address override should be passed to driver."""
        location = Location(
            name="home",
            pincode="400001",
            address="123 Main St, Mumbai",
            provider_addresses={
                "fake": "456 Provider Specific Ave, Mumbai",
            },
            is_default=True,
        )

        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"fake": fake_provider}
        orchestrator.provider_loader = mock_loader

        captured_address = {}

        class MockDriver:
            def __init__(self):
                pass

            async def search_products(self, query, pincode, address=None):
                captured_address['address'] = address
                return [
                    {"id": "prod-1", "name": "Amul Butter 500g", "price": 60.0, "size": "500g", "brand": "Amul", "in_stock": True},
                    {"id": "prod-2", "name": "Tata Salt 1kg", "price": 25.0, "size": "1kg", "brand": "Tata", "in_stock": True},
                    {"id": "prod-3", "name": "Nestle Milk 1L", "price": 55.0, "size": "1L", "brand": "Nestle", "in_stock": True},
                ]

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

        async def mock_create_driver(provider):
            return MockDriver()

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            await orchestrator.compare(grocery_items, location)

        # Verify search_products was called with provider-specific address
        assert captured_address['address'] == "456 Provider Specific Ave, Mumbai"

    @pytest.mark.asyncio
    async def test_fallback_to_location_address(
        self, fake_provider, grocery_items
    ):
        """Should use location.address when no provider-specific override."""
        location = Location(
            name="home",
            pincode="400001",
            address="123 Main St, Mumbai",
            provider_addresses={},
            is_default=True,
        )

        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"fake": fake_provider}
        orchestrator.provider_loader = mock_loader

        captured_address = {}

        class MockDriver:
            def __init__(self):
                pass

            async def search_products(self, query, pincode, address=None):
                captured_address['address'] = address
                return [
                    {"id": "prod-1", "name": "Amul Butter 500g", "price": 60.0, "size": "500g", "brand": "Amul", "in_stock": True},
                    {"id": "prod-2", "name": "Tata Salt 1kg", "price": 25.0, "size": "1kg", "brand": "Tata", "in_stock": True},
                    {"id": "prod-3", "name": "Nestle Milk 1L", "price": 55.0, "size": "1L", "brand": "Nestle", "in_stock": True},
                ]

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

        async def mock_create_driver(provider):
            return MockDriver()

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            await orchestrator.compare(grocery_items, location)

        # Verify search_products was called with location address
        assert captured_address['address'] == "123 Main St, Mumbai"

    @pytest.mark.asyncio
    async def test_no_address_when_none_configured(
        self, fake_provider, grocery_items
    ):
        """Should pass None when no address is configured."""
        location = Location(
            name="home",
            pincode="400001",
            address=None,
            provider_addresses={},
            is_default=True,
        )

        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"fake": fake_provider}
        orchestrator.provider_loader = mock_loader

        captured_address = {}

        class MockDriver:
            def __init__(self):
                pass

            async def search_products(self, query, pincode, address=None):
                captured_address['address'] = address
                return [
                    {"id": "prod-1", "name": "Amul Butter 500g", "price": 60.0, "size": "500g", "brand": "Amul", "in_stock": True},
                    {"id": "prod-2", "name": "Tata Salt 1kg", "price": 25.0, "size": "1kg", "brand": "Tata", "in_stock": True},
                    {"id": "prod-3", "name": "Nestle Milk 1L", "price": 55.0, "size": "1L", "brand": "Nestle", "in_stock": True},
                ]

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
    async def test_different_addresses_for_different_locations(
        self, fake_provider, location_home, location_office, grocery_items
    ):
        """Different locations should use their respective addresses."""
        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"fake": fake_provider}
        orchestrator.provider_loader = mock_loader

        captured_addresses = []

        def create_new_mock_driver():
            class NewMockDriver:
                def __init__(self):
                    pass

                async def search_products(self, query, pincode, address=None):
                    captured_addresses.append(address)
                    return [
                        {"id": "prod-1", "name": "Amul Butter 500g", "price": 60.0, "size": "500g", "brand": "Amul", "in_stock": True},
                        {"id": "prod-2", "name": "Tata Salt 1kg", "price": 25.0, "size": "1kg", "brand": "Tata", "in_stock": True},
                        {"id": "prod-3", "name": "Nestle Milk 1L", "price": 55.0, "size": "1L", "brand": "Nestle", "in_stock": True},
                    ]

                async def __aenter__(self):
                    return self

                async def __aexit__(self, *args):
                    return None
            return NewMockDriver()

        async def mock_create_driver(provider):
            return create_new_mock_driver()

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            # Compare at home - grocery_items has 3 items, so 3 calls
            await orchestrator.compare(grocery_items, location_home)
            home_addresses = captured_addresses[-3:]  # Last 3 calls

            # Compare at office - 3 more calls
            await orchestrator.compare(grocery_items, location_office)
            office_addresses = captured_addresses[-3:]  # Last 3 calls

        # Verify all calls for home used home address
        for addr in home_addresses:
            assert addr == "123 Home Street, Mumbai"

        # Verify all calls for office used office address
        for addr in office_addresses:
            assert addr == "456 Office Road, Mumbai"

    @pytest.mark.asyncio
    async def test_multiple_providers_different_service_areas(
        self, location_home, grocery_items
    ):
        """Multiple providers with different service areas correctly filtered."""
        provider_a = Provider(
            id="provider-a",
            display_name="Provider A",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH, Capability.SERVICEABILITY],
            allowlist=[],
            request_templates={},
            response_mappings={},
            cart_mode=CartMode.APPEND,
            rate_limit_seconds=5,
            serves_pincodes=["400001", "400002"],
            currency=Currency.INR,
        )
        provider_b = Provider(
            id="provider-b",
            display_name="Provider B",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH, Capability.SERVICEABILITY],
            allowlist=[],
            request_templates={},
            response_mappings={},
            cart_mode=CartMode.APPEND,
            rate_limit_seconds=5,
            serves_pincodes=["400002", "400003"],
            currency=Currency.INR,
        )
        provider_c = Provider(
            id="provider-c",
            display_name="Provider C",
            transport=TransportType.HTTP,
            capabilities=[Capability.SEARCH, Capability.SERVICEABILITY],
            allowlist=[],
            request_templates={},
            response_mappings={},
            cart_mode=CartMode.APPEND,
            rate_limit_seconds=5,
            serves_pincodes=[],  # Serves all
            currency=Currency.INR,
        )

        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {
            "provider-a": provider_a,
            "provider-b": provider_b,
            "provider-c": provider_c,
        }
        orchestrator.provider_loader = mock_loader

        def create_new_mock_driver():
            class NewMockDriver:
                def __init__(self):
                    pass

                async def search_products(self, query, pincode, address=None):
                    return [
                        {"id": "prod-1", "name": "Amul Butter 500g", "price": 60.0, "size": "500g", "brand": "Amul", "in_stock": True},
                        {"id": "prod-2", "name": "Tata Salt 1kg", "price": 25.0, "size": "1kg", "brand": "Tata", "in_stock": True},
                        {"id": "prod-3", "name": "Nestle Milk 1L", "price": 55.0, "size": "1L", "brand": "Nestle", "in_stock": True},
                    ]

                async def __aenter__(self):
                    return self

                async def __aexit__(self, *args):
                    return None
            return NewMockDriver()

        async def mock_create_driver(provider):
            return create_new_mock_driver()

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            # Location in 400001 - only A and C should be serviceable
            baskets = await orchestrator.compare(grocery_items, location_home)

        assert len(baskets) == 3

        serviceable = [b for b in baskets if b.serviceable]
        not_serviceable = [b for b in baskets if not b.serviceable]

        assert len(serviceable) == 2  # A and C
        assert len(not_serviceable) == 1  # B

        serviceable_ids = {b.provider_id for b in serviceable}
        assert "provider-a" in serviceable_ids
        assert "provider-c" in serviceable_ids

        assert not_serviceable[0].provider_id == "provider-b"
        assert "does not serve pincode 400001" in not_serviceable[0].serviceability_notes

    @pytest.mark.asyncio
    async def test_compare_prices_convenience_function(
        self, fake_provider, location_home, grocery_items
    ):
        """Test the compare_prices convenience function with location."""
        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {"fake": fake_provider}

        def create_new_mock_driver():
            class NewMockDriver:
                def __init__(self):
                    pass

                async def search_products(self, query, pincode, address=None):
                    return [
                        {"id": "prod-1", "name": "Amul Butter 500g", "price": 60.0, "size": "500g", "brand": "Amul", "in_stock": True},
                        {"id": "prod-2", "name": "Tata Salt 1kg", "price": 25.0, "size": "1kg", "brand": "Tata", "in_stock": True},
                        {"id": "prod-3", "name": "Nestle Milk 1L", "price": 55.0, "size": "1L", "brand": "Nestle", "in_stock": True},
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
        assert baskets[0].serviceable is True

    @pytest.mark.asyncio
    async def test_serviceability_notes_in_output(
        self, mumbai_provider, delhi_provider, location_delhi, grocery_items
    ):
        """Non-serviceable providers should have clear serviceability notes."""
        orchestrator = ComparisonOrchestrator()

        mock_loader = MagicMock(spec=ProviderLoader)
        mock_loader.load_enabled.return_value = {
            "mumbai-only": mumbai_provider,
            "delhi-only": delhi_provider,
        }
        orchestrator.provider_loader = mock_loader

        def create_new_mock_driver():
            class NewMockDriver:
                def __init__(self):
                    pass

                async def search_products(self, query, pincode, address=None):
                    return [
                        {"id": "prod-1", "name": "Amul Butter 500g", "price": 60.0, "size": "500g", "brand": "Amul", "in_stock": True},
                        {"id": "prod-2", "name": "Tata Salt 1kg", "price": 25.0, "size": "1kg", "brand": "Tata", "in_stock": True},
                        {"id": "prod-3", "name": "Nestle Milk 1L", "price": 55.0, "size": "1L", "brand": "Nestle", "in_stock": True},
                    ]

                async def __aenter__(self):
                    return self

                async def __aexit__(self, *args):
                    return None
            return NewMockDriver()

        async def mock_create_driver(provider):
            return create_new_mock_driver()

        with patch.object(orchestrator, '_create_driver', side_effect=mock_create_driver):
            baskets = await orchestrator.compare(grocery_items, location_delhi)

        mumbai_basket = next(b for b in baskets if b.provider_id == "mumbai-only")

        assert mumbai_basket.serviceable is False
        assert mumbai_basket.serviceability_notes is not None
        assert "110001" in mumbai_basket.serviceability_notes
        assert "does not serve pincode" in mumbai_basket.serviceability_notes


class TestLocationManagement:
    """Integration tests for location management via CLI."""

    @pytest.fixture
    def temp_config_dir(self, tmp_path):
        """Temporary config directory for testing."""
        return tmp_path / "qcompare"

    def test_location_add_and_list(self, temp_config_dir):
        """Test adding and listing locations."""
        from qcompare.config import (
            save_location,
            load_locations,
            get_location,
            CONFIG_DIR,
            CONFIG_FILE,
        )
        import os

        # Override config directory for test
        original_config_dir = CONFIG_DIR
        original_config_file = CONFIG_FILE

        import qcompare.config as config_module
        config_module.CONFIG_DIR = temp_config_dir
        config_module.CONFIG_FILE = temp_config_dir / "config.yaml"
        config_module.STATE_DIR = temp_config_dir / "state"
        config_module.PLANS_DIR = temp_config_dir / "state" / "plans"

        try:
            # Add a location
            from qcompare.core.models import Location
            loc = Location(
                name="home",
                pincode="400001",
                address="123 Home Street",
                is_default=True,
            )
            save_location(loc)

            # List locations
            locations = load_locations()
            assert len(locations) == 1
            assert locations[0].name == "home"
            assert locations[0].pincode == "400001"
            assert locations[0].address == "123 Home Street"
            assert locations[0].is_default is True

            # Get specific location
            retrieved = get_location("home")
            assert retrieved is not None
            assert retrieved.name == "home"

        finally:
            # Restore original config
            config_module.CONFIG_DIR = original_config_dir
            config_module.CONFIG_FILE = original_config_file

    def test_location_remove(self, temp_config_dir):
        """Test removing a location."""
        from qcompare.config import (
            save_location,
            load_locations,
            remove_location,
            get_location,
        )
        from qcompare.core.models import Location
        import qcompare.config as config_module

        original_config_dir = config_module.CONFIG_DIR
        original_config_file = config_module.CONFIG_FILE
        config_module.CONFIG_DIR = temp_config_dir
        config_module.CONFIG_FILE = temp_config_dir / "config.yaml"
        config_module.STATE_DIR = temp_config_dir / "state"
        config_module.PLANS_DIR = temp_config_dir / "state" / "plans"

        try:
            # Add location
            loc = Location(name="home", pincode="400001", is_default=True)
            save_location(loc)

            # Remove location
            result = remove_location("home")
            assert result is True

            # Verify removed
            locations = load_locations()
            assert len(locations) == 0

            retrieved = get_location("home")
            assert retrieved is None

        finally:
            config_module.CONFIG_DIR = original_config_dir
            config_module.CONFIG_FILE = original_config_file

    def test_location_default_switching(self, temp_config_dir):
        """Test switching default location."""
        from qcompare.config import (
            save_location,
            load_locations,
            set_default_location,
            get_default_location,
        )
        from qcompare.core.models import Location
        import qcompare.config as config_module

        original_config_dir = config_module.CONFIG_DIR
        original_config_file = config_module.CONFIG_FILE
        config_module.CONFIG_DIR = temp_config_dir
        config_module.CONFIG_FILE = temp_config_dir / "config.yaml"
        config_module.STATE_DIR = temp_config_dir / "state"
        config_module.PLANS_DIR = temp_config_dir / "state" / "plans"

        try:
            # Add two locations
            save_location(Location(name="home", pincode="400001", is_default=True))
            save_location(Location(name="office", pincode="400053", is_default=False))

            # Default should be home
            default = get_default_location()
            assert default.name == "home"

            # Switch default to office
            result = set_default_location("office")
            assert result is True

            # Default should now be office
            default = get_default_location()
            assert default.name == "office"

            # Home should no longer be default
            locations = load_locations()
            home_loc = next(l for l in locations if l.name == "home")
            office_loc = next(l for l in locations if l.name == "office")
            assert home_loc.is_default is False
            assert office_loc.is_default is True

        finally:
            config_module.CONFIG_DIR = original_config_dir
            config_module.CONFIG_FILE = original_config_file