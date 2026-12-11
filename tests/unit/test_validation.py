"""Unit tests for provider file validation."""

import pytest
from pathlib import Path
import tempfile
import yaml

from qcompare.registry.validation import (
    validate_provider_file,
    validate_provider_files,
    ValidationResult,
)
from qcompare.errors import ErrorCode, ApplyError


class TestProviderFileValidation:
    """Tests for validate_provider_file function."""

    def test_valid_provider_file(self):
        """Test validation passes for valid provider file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            provider = {
                "id": "test-provider",
                "display_name": "Test Provider",
                "transport": "http",
                "capabilities": ["search", "serviceability"],
                "allowlist": [],
                "rate_limit_seconds": 5,
                "serves_pincodes": ["110001"],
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
            yaml.dump(provider, f)
            temp_path = Path(f.name)

        try:
            result = validate_provider_file(temp_path)
            assert result.valid is True
            assert result.provider is not None
            assert result.provider.id == "test-provider"
            assert result.provider.display_name == "Test Provider"
        finally:
            temp_path.unlink()

    def test_file_not_found(self):
        """Test validation fails for non-existent file."""
        result = validate_provider_file(Path("/nonexistent/path.yaml"))
        assert result.valid is False
        assert len(result.errors) == 1
        assert result.errors[0].error_code == ErrorCode.PROVIDER_FILE_NOT_FOUND

    def test_file_too_large(self):
        """Test validation fails for file exceeding size limit."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            # Write content larger than 512KB
            f.write("x" * 600000)
            temp_path = Path(f.name)

        try:
            result = validate_provider_file(temp_path)
            assert result.valid is False
            assert len(result.errors) == 1
            assert result.errors[0].error_code == ErrorCode.PROVIDER_FILE_TOO_LARGE
        finally:
            temp_path.unlink()

    def test_invalid_yaml_syntax(self):
        """Test validation fails for invalid YAML."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("invalid: yaml: [unclosed")
            temp_path = Path(f.name)

        try:
            result = validate_provider_file(temp_path)
            assert result.valid is False
            assert len(result.errors) == 1
            assert result.errors[0].error_code == ErrorCode.PROVIDER_FILE_INVALID
        finally:
            temp_path.unlink()

    def test_empty_file(self):
        """Test validation fails for empty file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            temp_path = Path(f.name)

        try:
            result = validate_provider_file(temp_path)
            assert result.valid is False
            assert len(result.errors) == 1
            assert result.errors[0].error_code == ErrorCode.PROVIDER_FILE_INVALID
        finally:
            temp_path.unlink()

    def test_missing_required_fields(self):
        """Test validation fails when required fields are missing."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            provider = {
                "id": "test-provider",
                # Missing display_name, transport, capabilities
            }
            yaml.dump(provider, f)
            temp_path = Path(f.name)

        try:
            result = validate_provider_file(temp_path)
            assert result.valid is False
            assert len(result.errors) == 1
            assert result.errors[0].error_code == ErrorCode.PROVIDER_FILE_INVALID
            assert "capabilities" in str(result.errors[0].details) or "transport" in str(result.errors[0].details)
        finally:
            temp_path.unlink()

    def test_rate_limit_too_low(self):
        """Test validation fails when rate_limit_seconds < 5."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            provider = {
                "id": "test-provider",
                "display_name": "Test Provider",
                "transport": "http",
                "capabilities": ["search"],
                "allowlist": [],
                "rate_limit_seconds": 3,  # Too low
                "serves_pincodes": [],
                "currency": "INR",
            }
            yaml.dump(provider, f)
            temp_path = Path(f.name)

        try:
            result = validate_provider_file(temp_path)
            assert result.valid is False
            assert len(result.errors) == 1
            assert result.errors[0].error_code == ErrorCode.PROVIDER_FILE_INVALID
            assert "rate_limit_seconds" in str(result.errors[0].details)
        finally:
            temp_path.unlink()

    def test_empty_capabilities(self):
        """Test validation fails when capabilities is empty."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            provider = {
                "id": "test-provider",
                "display_name": "Test Provider",
                "transport": "http",
                "capabilities": [],  # Empty
                "allowlist": [],
                "rate_limit_seconds": 5,
                "serves_pincodes": [],
                "currency": "INR",
            }
            yaml.dump(provider, f)
            temp_path = Path(f.name)

        try:
            result = validate_provider_file(temp_path)
            assert result.valid is False
            assert len(result.errors) == 1
            assert result.errors[0].error_code == ErrorCode.PROVIDER_FILE_INVALID
            assert "capabilities" in str(result.errors[0].details)
        finally:
            temp_path.unlink()

    def test_invalid_transport(self):
        """Test validation fails for invalid transport type."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            provider = {
                "id": "test-provider",
                "display_name": "Test Provider",
                "transport": "invalid_transport",
                "capabilities": ["search"],
                "allowlist": [],
                "rate_limit_seconds": 5,
                "serves_pincodes": [],
                "currency": "INR",
            }
            yaml.dump(provider, f)
            temp_path = Path(f.name)

        try:
            result = validate_provider_file(temp_path)
            assert result.valid is False
            assert len(result.errors) == 1
            assert result.errors[0].error_code == ErrorCode.PROVIDER_FILE_INVALID
        finally:
            temp_path.unlink()

    def test_invalid_currency(self):
        """Test validation fails for invalid currency."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            provider = {
                "id": "test-provider",
                "display_name": "Test Provider",
                "transport": "http",
                "capabilities": ["search"],
                "allowlist": [],
                "rate_limit_seconds": 5,
                "serves_pincodes": [],
                "currency": "INVALID",
            }
            yaml.dump(provider, f)
            temp_path = Path(f.name)

        try:
            result = validate_provider_file(temp_path)
            assert result.valid is False
            assert len(result.errors) == 1
            assert result.errors[0].error_code == ErrorCode.PROVIDER_FILE_INVALID
        finally:
            temp_path.unlink()

    def test_validation_result_error_messages(self):
        """Test ValidationResult.error_messages property."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("invalid: yaml: [unclosed")
            temp_path = Path(f.name)

        try:
            result = validate_provider_file(temp_path)
            assert len(result.error_messages) == 1
            assert isinstance(result.error_messages[0], str)
        finally:
            temp_path.unlink()


class TestValidateProviderFiles:
    """Tests for validate_provider_files function."""

    def test_user_dir_takes_precedence_over_bundled(self):
        """Test user directory provider takes precedence over bundled."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            # Same provider ID in both directories
            provider_data = {
                "id": "test-provider",
                "display_name": "Bundled Provider",
                "transport": "http",
                "capabilities": ["search"],
                "allowlist": [],
                "rate_limit_seconds": 5,
                "serves_pincodes": [],
                "currency": "INR",
            }

            with open(bundled_dir / "test-provider.yaml", "w") as f:
                yaml.dump(provider_data, f)

            user_provider = provider_data.copy()
            user_provider["display_name"] = "User Provider"
            with open(user_dir / "test-provider.yaml", "w") as f:
                yaml.dump(user_provider, f)

            providers, errors = validate_provider_files(bundled_dir, user_dir)

            assert len(errors) == 0
            assert "test-provider" in providers
            assert providers["test-provider"].display_name == "User Provider"

    def test_duplicate_in_same_directory_reported(self):
        """Test duplicate provider IDs in same directory are reported."""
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

            with open(bundled_dir / "test-provider.yaml", "w") as f:
                yaml.dump(provider_data, f)
            with open(bundled_dir / "test-provider.yml", "w") as f:
                yaml.dump(provider_data, f)

            providers, errors = validate_provider_files(bundled_dir, user_dir)

            assert len(errors) == 1
            assert errors[0].error_code == ErrorCode.PROVIDER_DUPLICATE_ID

    def test_disabled_files_skipped(self):
        """Test .disabled.yml files are skipped."""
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

            with open(bundled_dir / "test-provider.disabled.yaml", "w") as f:
                yaml.dump(provider_data, f)

            providers, errors = validate_provider_files(bundled_dir, user_dir)

            assert len(providers) == 0
            assert len(errors) == 0

    def test_invalid_files_collected_as_errors(self):
        """Test invalid provider files are collected as errors but don't stop processing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bundled_dir = Path(tmpdir) / "bundled"
            user_dir = Path(tmpdir) / "user"
            bundled_dir.mkdir()
            user_dir.mkdir()

            # Valid provider
            valid_provider = {
                "id": "valid-provider",
                "display_name": "Valid Provider",
                "transport": "http",
                "capabilities": ["search"],
                "allowlist": [],
                "rate_limit_seconds": 5,
                "serves_pincodes": [],
                "currency": "INR",
            }
            with open(bundled_dir / "valid.yaml", "w") as f:
                yaml.dump(valid_provider, f)

            # Invalid provider (missing required fields)
            invalid_provider = {"id": "invalid"}
            with open(bundled_dir / "invalid.yaml", "w") as f:
                yaml.dump(invalid_provider, f)

            providers, errors = validate_provider_files(bundled_dir, user_dir)

            assert len(providers) == 1
            assert "valid-provider" in providers
            assert len(errors) == 1
            assert errors[0].error_code == ErrorCode.PROVIDER_FILE_INVALID


class TestValidateAndLoadProvider:
    """Tests for validate_and_load_provider function."""

    def test_raises_on_invalid_file(self):
        """Test validate_and_load_provider raises QCompareError for invalid file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("invalid: yaml: [unclosed")
            temp_path = Path(f.name)

        try:
            from qcompare.registry.validation import validate_and_load_provider
            from qcompare.errors import QCompareError, ErrorCode
            with pytest.raises(QCompareError) as exc_info:
                validate_and_load_provider(temp_path)
            assert exc_info.value.apply_error.error_code == ErrorCode.PROVIDER_FILE_INVALID
        finally:
            temp_path.unlink()

    def test_returns_provider_for_valid_file(self):
        """Test validate_and_load_provider returns provider for valid file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            provider = {
                "id": "test-provider",
                "display_name": "Test Provider",
                "transport": "http",
                "capabilities": ["search"],
                "allowlist": [],
                "rate_limit_seconds": 5,
                "serves_pincodes": [],
                "currency": "INR",
            }
            yaml.dump(provider, f)
            temp_path = Path(f.name)

        try:
            from qcompare.registry.validation import validate_and_load_provider
            result = validate_and_load_provider(temp_path)
            assert result.id == "test-provider"
            assert result.display_name == "Test Provider"
        finally:
            temp_path.unlink()