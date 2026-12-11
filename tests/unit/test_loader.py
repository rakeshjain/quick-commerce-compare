"""Unit tests for provider file loader."""

import pytest
from pathlib import Path
import tempfile
import yaml

from qcompare.registry.loader import (
    ProviderLoader,
    create_provider_loader,
    DEFAULT_BUNDLED_DIR,
    DEFAULT_USER_DIR,
)
from qcompare.registry.schema import ProviderFile
from qcompare.core.models import Provider, TransportType, Capability, CartMode, Currency


class TestProviderLoader:
    """Tests for ProviderLoader class."""

    def create_provider_file(self, dir_path: Path, provider_id: str, data: dict | None = None):
        """Helper to create a provider file."""
        default_data = {
            "id": provider_id,
            "display_name": f"{provider_id.title()} Provider",
            "transport": "http",
            "capabilities": ["search", "serviceability"],
            "allowlist": [],
            "rate_limit_seconds": 5,
            "serves_pincodes": [],
            "currency": "INR",
            "max_file_size": 524288,
            "request_templates": {
                "search": {
                    "method": "GET",
                    "url": "https://api.example.com/search?q={{item.name}}&pincode={{location.pincode}}",
                },
                "serviceability": {
                    "method": "GET",
                    "url": "https://api.example.com/serviceability?pincode={{location.pincode}}",
                },
            },
            "response_mappings": {
                "product_id": "$.id",
                "product_name": "$.name",
                "brand": "$.brand",
                "price": "$.price",
                "size": "$.size",
                "availability": "$.in_stock",
            },
            "cart": {"mode": "append"},
            "fees": {
                "delivery": {"type": "flat", "amount": 20},
                "handling": {"type": "flat", "amount": 5},
                "small_cart_fee": {"type": "flat", "amount": 15, "threshold": 200},
                "free_delivery_threshold": 499,
                "minimum_order_value": 199,
            },
        }
        if data:
            default_data.update(data)
        with open(dir_path / f"{provider_id}.yaml", "w") as f:
            yaml.dump(default_data, f)

    def test_load_all_from_bundled_dir(self):
        """Test loading providers from bundled directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            self.create_provider_file(bundled_dir, "provider-a")
            self.create_provider_file(bundled_dir, "provider-b")

            loader = ProviderLoader(bundled_dir=bundled_dir, user_dir=user_dir)
            providers = loader.load_all()

            assert len(providers) == 2
            assert "provider-a" in providers
            assert "provider-b" in providers

    def test_load_all_from_user_dir(self):
        """Test loading providers from user directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            self.create_provider_file(user_dir, "provider-c")

            loader = ProviderLoader(bundled_dir=bundled_dir, user_dir=user_dir)
            providers = loader.load_all()

            assert len(providers) == 1
            assert "provider-c" in providers

    def test_user_dir_precedence_over_bundled(self):
        """Test user directory provider takes precedence over bundled with same ID."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            self.create_provider_file(bundled_dir, "same-id", {"display_name": "Bundled"})
            self.create_provider_file(user_dir, "same-id", {"display_name": "User"})

            loader = ProviderLoader(bundled_dir=bundled_dir, user_dir=user_dir)
            providers = loader.load_all()

            assert len(providers) == 1
            assert providers["same-id"].display_name == "User"

    def test_load_enabled_only(self):
        """Test loading only enabled providers (disabled files are excluded)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            self.create_provider_file(bundled_dir, "enabled-provider")
            # Create disabled provider via .disabled.yaml suffix - should be excluded entirely
            disabled_data = {
                "id": "disabled-provider",
                "display_name": "Disabled Provider",
                "transport": "http",
                "capabilities": ["search", "serviceability"],
                "allowlist": [],
                "rate_limit_seconds": 5,
                "serves_pincodes": [],
                "currency": "INR",
                "max_file_size": 524288,
                "request_templates": {
                    "search": {"method": "GET", "url": "https://api.example.com/search"},
                    "serviceability": {"method": "GET", "url": "https://api.example.com/serviceability"},
                },
                "response_mappings": {
                    "product_id": "$.id", "product_name": "$.name", "brand": "$.brand",
                    "price": "$.price", "size": "$.size", "availability": "$.in_stock",
                },
                "cart": {"mode": "append"},
                "fees": {"delivery": {"type": "flat", "amount": 20}, "handling": {"type": "flat", "amount": 5},
                         "small_cart_fee": {"type": "flat", "amount": 15, "threshold": 200},
                         "free_delivery_threshold": 499, "minimum_order_value": 199},
            }
            with open(bundled_dir / "disabled-provider.disabled.yaml", "w") as f:
                yaml.dump(disabled_data, f)

            loader = ProviderLoader(bundled_dir=bundled_dir, user_dir=user_dir)
            all_providers = loader.load_all()
            enabled_providers = loader.load_enabled()

            # Disabled files are excluded entirely from load_all
            assert len(all_providers) == 1
            assert len(enabled_providers) == 1
            assert "enabled-provider" in enabled_providers

    def test_get_provider(self):
        """Test getting a specific provider by ID."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            self.create_provider_file(bundled_dir, "provider-a")

            loader = ProviderLoader(bundled_dir=bundled_dir, user_dir=user_dir)
            provider = loader.get_provider("provider-a")

            assert provider is not None
            assert provider.id == "provider-a"

    def test_get_enabled_provider(self):
        """Test getting an enabled provider by ID."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            self.create_provider_file(bundled_dir, "enabled-provider")
            # Create disabled provider via .disabled.yaml suffix
            disabled_data = {
                "id": "disabled-provider",
                "display_name": "Disabled Provider",
                "transport": "http",
                "capabilities": ["search", "serviceability"],
                "allowlist": [],
                "rate_limit_seconds": 5,
                "serves_pincodes": [],
                "currency": "INR",
                "max_file_size": 524288,
                "request_templates": {
                    "search": {"method": "GET", "url": "https://api.example.com/search"},
                    "serviceability": {"method": "GET", "url": "https://api.example.com/serviceability"},
                },
                "response_mappings": {
                    "product_id": "$.id", "product_name": "$.name", "brand": "$.brand",
                    "price": "$.price", "size": "$.size", "availability": "$.in_stock",
                },
                "cart": {"mode": "append"},
                "fees": {"delivery": {"type": "flat", "amount": 20}, "handling": {"type": "flat", "amount": 5},
                         "small_cart_fee": {"type": "flat", "amount": 15, "threshold": 200},
                         "free_delivery_threshold": 499, "minimum_order_value": 199},
            }
            with open(bundled_dir / "disabled-provider.disabled.yaml", "w") as f:
                yaml.dump(disabled_data, f)

            loader = ProviderLoader(bundled_dir=bundled_dir, user_dir=user_dir)

            enabled = loader.get_enabled_provider("enabled-provider")
            assert enabled is not None

            disabled = loader.get_enabled_provider("disabled-provider")
            assert disabled is None

    def test_list_providers(self):
        """Test listing all providers."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            self.create_provider_file(bundled_dir, "provider-a")
            self.create_provider_file(bundled_dir, "provider-b")

            loader = ProviderLoader(bundled_dir=bundled_dir, user_dir=user_dir)
            providers = loader.list_providers()

            assert len(providers) == 2

    def test_list_enabled_providers(self):
        """Test listing only enabled providers."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            self.create_provider_file(bundled_dir, "provider-a")
            # Create disabled provider via .disabled.yaml suffix
            disabled_data = {
                "id": "provider-b",
                "display_name": "Provider B",
                "transport": "http",
                "capabilities": ["search", "serviceability"],
                "allowlist": [],
                "rate_limit_seconds": 5,
                "serves_pincodes": [],
                "currency": "INR",
                "max_file_size": 524288,
                "request_templates": {
                    "search": {"method": "GET", "url": "https://api.example.com/search"},
                    "serviceability": {"method": "GET", "url": "https://api.example.com/serviceability"},
                },
                "response_mappings": {
                    "product_id": "$.id", "product_name": "$.name", "brand": "$.brand",
                    "price": "$.price", "size": "$.size", "availability": "$.in_stock",
                },
                "cart": {"mode": "append"},
                "fees": {"delivery": {"type": "flat", "amount": 20}, "handling": {"type": "flat", "amount": 5},
                         "small_cart_fee": {"type": "flat", "amount": 15, "threshold": 200},
                         "free_delivery_threshold": 499, "minimum_order_value": 199},
            }
            with open(bundled_dir / "provider-b.disabled.yaml", "w") as f:
                yaml.dump(disabled_data, f)

            loader = ProviderLoader(bundled_dir=bundled_dir, user_dir=user_dir)
            enabled = loader.list_enabled_providers()

            assert len(enabled) == 1
            assert enabled[0].id == "provider-a"

    def test_is_provider_disabled_by_suffix(self):
        """Test detecting disabled provider files by .disabled.yaml suffix."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            self.create_provider_file(bundled_dir, "provider-a")

            loader = ProviderLoader(bundled_dir=bundled_dir, user_dir=user_dir)

            # Regular file
            regular_file = bundled_dir / "provider-a.yaml"
            assert loader.is_provider_disabled(regular_file) is False

            # Disabled file
            disabled_file = bundled_dir / "provider-a.disabled.yaml"
            assert loader.is_provider_disabled(disabled_file) is True

            # Disabled file with .yml
            disabled_file_yml = bundled_dir / "provider-a.disabled.yml"
            assert loader.is_provider_disabled(disabled_file_yml) is True

    def test_get_provider_file_path(self):
        """Test getting provider file path."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            self.create_provider_file(bundled_dir, "provider-a")
            self.create_provider_file(user_dir, "provider-b")

            loader = ProviderLoader(bundled_dir=bundled_dir, user_dir=user_dir)

            # User dir takes precedence
            path_a = loader.get_provider_file_path("provider-a")
            assert path_a is not None
            assert "bundled" in str(path_a)

            path_b = loader.get_provider_file_path("provider-b")
            assert path_b is not None
            assert "user" in str(path_b)

    def test_validate_provider_file_method(self):
        """Test validate_provider_file method on loader."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            self.create_provider_file(bundled_dir, "provider-a")

            loader = ProviderLoader(bundled_dir=bundled_dir, user_dir=user_dir)
            provider_file = loader.validate_provider_file(bundled_dir / "provider-a.yaml")

            assert provider_file is not None
            assert provider_file.id == "provider-a"

    def test_validate_provider_file_method_invalid(self):
        """Test validate_provider_file method raises for invalid file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            loader = ProviderLoader(bundled_dir=bundled_dir, user_dir=user_dir)

            with pytest.raises(Exception):
                loader.validate_provider_file(bundled_dir / "nonexistent.yaml")


class TestCreateProviderLoader:
    """Tests for create_provider_loader factory function."""

    def test_creates_loader_with_defaults(self):
        """Test factory creates loader with default directories."""
        loader = create_provider_loader()
        assert isinstance(loader, ProviderLoader)
        assert loader.bundled_dir == DEFAULT_BUNDLED_DIR
        assert loader.user_dir == DEFAULT_USER_DIR


class TestProviderFilePathResolution:
    """Tests for provider file path resolution with disabled suffix."""

    def test_disabled_yaml_suffix_excludes_from_load(self):
        """Test .disabled.yaml files are not loaded."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            # Create disabled file
            disabled_data = {
                "id": "disabled-provider",
                "display_name": "Disabled Provider",
                "transport": "http",
                "capabilities": ["search"],
                "allowlist": [],
                "rate_limit_seconds": 5,
                "serves_pincodes": [],
                "currency": "INR",
            }
            with open(bundled_dir / "disabled-provider.disabled.yaml", "w") as f:
                yaml.dump(disabled_data, f)

            loader = ProviderLoader(bundled_dir=bundled_dir, user_dir=user_dir)
            providers = loader.load_all()

            assert len(providers) == 0

    def test_disabled_yml_suffix_excludes_from_load(self):
        """Test .disabled.yml files are not loaded."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            disabled_data = {
                "id": "disabled-provider",
                "display_name": "Disabled Provider",
                "transport": "http",
                "capabilities": ["search"],
                "allowlist": [],
                "rate_limit_seconds": 5,
                "serves_pincodes": [],
                "currency": "INR",
            }
            with open(bundled_dir / "disabled-provider.disabled.yml", "w") as f:
                yaml.dump(disabled_data, f)

            loader = ProviderLoader(bundled_dir=bundled_dir, user_dir=user_dir)
            providers = loader.load_all()

            assert len(providers) == 0

    def test_regular_file_still_loads_when_disabled_exists(self):
        """Test regular .yaml file still loads when .disabled.yaml also exists."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            provider_data = {
                "id": "test-provider",
                "display_name": "Test Provider",
                "transport": "http",
                "capabilities": ["search"],
                "allowlist": [],
                "rate_limit_seconds": 5,
                "serves_pincodes": [],
                "currency": "INR",
            }

            # Both regular and disabled
            with open(bundled_dir / "test-provider.yaml", "w") as f:
                yaml.dump(provider_data, f)
            with open(bundled_dir / "test-provider.disabled.yaml", "w") as f:
                yaml.dump(provider_data, f)

            loader = ProviderLoader(bundled_dir=bundled_dir, user_dir=user_dir)
            providers = loader.load_all()

            assert len(providers) == 1
            assert "test-provider" in providers