"""Provider schema definitions for qcompare.

Pydantic v2 models for provider file validation and JSON Schema generation.
"""

from typing import Any
from pydantic import BaseModel, Field, field_validator
from pydantic.json_schema import GenerateJsonSchema

from qcompare.core.models import (
    TransportType,
    Capability,
    CartMode,
    Currency,
)


class ProviderRequestTemplate(BaseModel):
    """Template for provider requests."""

    method: str = "POST"
    url: str
    headers: dict[str, str] = Field(default_factory=dict)
    body: str | None = None  # Template string with {{variables}}
    jsonpath: str | None = None  # JSONPath to extract from response


class ProviderResponseMapping(BaseModel):
    """Mapping from provider response to internal model."""

    product_id: str = Field(..., description="JSONPath to product ID")
    product_name: str = Field(..., description="JSONPath to product name")
    brand: str | None = Field(default=None, description="JSONPath to brand")
    price: str = Field(..., description="JSONPath to price")
    size: str | None = Field(default=None, description="JSONPath to size/pack")
    availability: str | None = Field(default=None, description="JSONPath to stock status")
    image_url: str = Field(default="", description="JSONPath to image URL")


class ProviderCartConfig(BaseModel):
    """Cart configuration for provider."""

    mode: CartMode = CartMode.APPEND
    add_endpoint: str | None = None
    get_endpoint: str | None = None
    clear_endpoint: str | None = None
    item_template: str | None = None  # Template for adding items


class ProviderFeeConfig(BaseModel):
    """Fee configuration for provider."""

    delivery: dict[str, Any] = Field(default_factory=dict)
    handling: dict[str, Any] = Field(default_factory=dict)
    small_cart_fee: dict[str, Any] = Field(default_factory=dict)
    free_delivery_threshold: float | None = None
    minimum_order_value: float | None = None
    currency: Currency = Currency.INR


class ProviderFile(BaseModel):
    """Complete provider file schema.

    This is the root model for provider YAML files.
    """

    id: str = Field(
        ...,
        pattern=r"^[a-z][a-z0-9-]*[a-z0-9]$",
        description="Unique provider ID (lowercase, hyphens allowed)",
    )
    display_name: str = Field(..., min_length=1, max_length=100)
    transport: TransportType
    capabilities: list[Capability] = Field(default_factory=list)
    allowlist: list[str] = Field(default_factory=list)
    request_templates: dict[str, dict[str, Any]] = Field(default_factory=dict)
    response_mappings: ProviderResponseMapping | None = None
    cart: ProviderCartConfig | None = None
    fees: ProviderFeeConfig | None = None
    rate_limit_seconds: int = Field(5, ge=5, description="Minimum seconds between requests")
    serves_pincodes: list[str] = Field(default_factory=list)
    currency: Currency = Currency.INR
    max_file_size: int = Field(512 * 1024, description="Max file size in bytes")

    @field_validator("capabilities")
    @classmethod
    def validate_capabilities(cls, v: list[Capability]) -> list[Capability]:
        if not v:
            raise ValueError("At least one capability is required")
        return v

    @field_validator("serves_pincodes")
    @classmethod
    def validate_pincodes(cls, v: list[str]) -> list[str]:
        for pincode in v:
            if not pincode.isdigit() or len(pincode) != 6 or pincode[0] == "0":
                raise ValueError(f"Invalid pincode: {pincode}. Must be 6 digits starting with 1-9")
        return v

    def to_provider_model(self, file_path: str) -> "ProviderModel":
        """Convert to internal Provider model."""
        from qcompare.core.models import Provider, Capability as CoreCapability, CartMode as CoreCartMode, ProviderStatus

        # Determine status from file path
        is_disabled = file_path.endswith(".disabled.yml") or file_path.endswith(".disabled.yaml")
        status = ProviderStatus.DISABLED if is_disabled else ProviderStatus.ENABLED

        return Provider(
            id=self.id,
            display_name=self.display_name,
            transport=self.transport,
            capabilities=self.capabilities,
            allowlist=self.allowlist,
            request_templates=self.request_templates,  # Already dict
            response_mappings=self.response_mappings.model_dump() if self.response_mappings else {},
            cart_mode=self.cart.mode if self.cart else CoreCartMode.APPEND,
            rate_limit_seconds=self.rate_limit_seconds,
            serves_pincodes=self.serves_pincodes,
            currency=self.currency,
            fee_overrides=self.fees.model_dump() if self.fees else {},
            max_file_size=self.max_file_size,
            file_path=file_path,
            status=status,
        )


class ProviderModel(BaseModel):
    """Internal provider model (extends ProviderFile with runtime fields)."""

    id: str
    display_name: str
    transport: TransportType
    capabilities: list[Capability]
    allowlist: list[str]
    request_templates: dict[str, Any]
    response_mappings: dict[str, Any]
    cart_mode: CartMode
    rate_limit_seconds: int
    serves_pincodes: list[str]
    currency: Currency
    fee_overrides: dict[str, Any]
    max_file_size: int
    file_path: str | None = None
    status: str = "enabled"


def generate_json_schema() -> dict[str, Any]:
    """Generate JSON Schema for provider files.

    Used for validation and IDE support.
    """
    return ProviderFile.model_json_schema()


def write_schema_file(output_path: str) -> None:
    """Write JSON Schema to file for external validation."""
    import json
    schema = generate_json_schema()
    with open(output_path, "w") as f:
        json.dump(schema, f, indent=2)