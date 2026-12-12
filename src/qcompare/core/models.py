"""Core Pydantic models for qcompare.

All data entities used across the application.
"""

import hashlib
import json
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


class TransportType(StrEnum):
    """Transport mechanisms for provider communication."""

    MCP = "mcp"
    HTTP = "http"
    BROWSER = "browser"
    CLI = "cli"


class Capability(StrEnum):
    """Provider capabilities."""

    SERVICEABILITY = "serviceability"
    SEARCH = "search"
    CART_GET = "cart_get"
    CART_SET = "cart_set"
    FEES = "fees"


class CartMode(StrEnum):
    """Cart set mode: append or replace."""

    APPEND = "append"
    REPLACE = "replace"


class ProviderStatus(StrEnum):
    """Provider status in registry."""

    ENABLED = "enabled"
    DISABLED = "disabled"
    ERROR = "error"


class MatchConfidence(StrEnum):
    """Product match confidence levels."""

    EXACT = "exact"  # >= 0.95
    NEEDS_REVIEW = "needs_review"  # 0.80 - 0.95
    NO_MATCH = "no_match"  # < 0.80


class PlanStatus(StrEnum):
    """Plan lifecycle status."""

    DRAFT = "draft"
    APPROVED = "approved"
    APPLIED = "applied"
    EXPIRED = "expired"


class Currency(StrEnum):
    """Supported currencies."""

    INR = "INR"
    USD = "USD"


class GroceryItem(BaseModel):
    """User's grocery list item."""

    name: str = Field(..., min_length=1, description="Product name (e.g., 'Amul Milk')")
    brand: str | None = Field(None, description="Brand name if specified")
    size: str | None = Field(None, description="Size/pack specification (e.g., '1L', '500g', '6pcs')")
    quantity: int = Field(1, ge=1, description="Quantity needed")
    category: str | None = Field(None, description="Category hint (e.g., 'dairy', 'snacks')")
    notes: str | None = Field(None, description="User notes")
    brand_strict: bool = Field(False, description="Only match this exact brand")

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Item name cannot be empty or whitespace")
        return v.strip()

    def display_name(self) -> str:
        """Generate search-friendly display name."""
        # If brand is already in name, don't duplicate
        name_lower = self.name.lower()
        brand_lower = (self.brand or "").lower()

        parts = [self.name]
        if self.brand and brand_lower not in name_lower:
            parts.insert(0, self.brand)
        if self.size:
            parts.append(self.size)
        return " ".join(parts)


class NormalizedUnit(BaseModel):
    """Normalized unit representation."""

    base_unit: str  # grams, milliliters, count
    amount: float  # Amount in base unit
    original_unit: str  # Original unit string from input
    original_amount: float  # Original amount


class PriceQuote(BaseModel):
    """Price quote from a provider for a specific item."""

    provider_id: str
    item_name: str
    matched_product_id: str | None = None
    matched_product_name: str
    unit_price: float  # Price per normalized unit
    normalized_unit: NormalizedUnit
    total_price: float  # unit_price * quantity
    quantity: int
    currency: Currency = Currency.INR
    fetched_at: datetime = Field(default_factory=datetime.utcnow)
    confidence: MatchConfidence = MatchConfidence.EXACT
    needs_review: bool = False
    raw_response: dict[str, Any] | None = None  # Provider's raw response for debugging

    @property
    def provenance(self) -> str:
        return f"{self.provider_id}@{self.fetched_at.isoformat()}"


class FeeBreakdown(BaseModel):
    """Detailed fee breakdown for a basket."""

    subtotal: float
    delivery_fee: float
    handling_fee: float
    small_cart_fee: float
    free_delivery_applied: bool
    minimum_order_met: bool
    total: float
    currency: Currency = Currency.INR


class Basket(BaseModel):
    """Basket of items from a single provider with fees."""

    provider_id: str
    provider_name: str
    items: list[PriceQuote] = Field(default_factory=list)
    fees: FeeBreakdown | None = None
    serviceable: bool = True
    serviceability_notes: str | None = None
    manual_add_needed: bool = False  # Provider lacks cart_set capability
    fetched_at: datetime = Field(default_factory=datetime.utcnow)

    @property
    def item_count(self) -> int:
        return len(self.items)

    @property
    def total_items_quantity(self) -> int:
        return sum(item.quantity for item in self.items)


class PlanVariant(StrEnum):
    """Plan generation variants."""

    SINGLE_PROVIDER = "single_provider"
    SPLIT_PER_ITEM = "split_per_item"


class Plan(BaseModel):
    """Immutable shopping plan generated from comparison."""

    plan_id: str = Field(default_factory=lambda: str(uuid4())[:8])
    variant: PlanVariant
    baskets: list[Basket] = Field(default_factory=list)
    recommended: bool = False
    savings_vs_next_best: float = 0.0
    total_items: int = 0
    total_cost: float = 0.0
    currency: Currency = Currency.INR
    status: PlanStatus = PlanStatus.DRAFT
    created_at: datetime = Field(default_factory=datetime.utcnow)
    approved_at: datetime | None = None
    applied_at: datetime | None = None
    stale_after_minutes: int = 15
    max_retention_days: int = 7
    hash: str = ""

    def __init__(self, **data):
        super().__init__(**data)
        if not self.hash:
            self.hash = self._compute_hash()

    def _compute_hash(self) -> str:
        """Compute SHA-256 hash of plan content for immutability."""
        content = {
            "variant": self.variant.value,
            "baskets": [
                {
                    "provider_id": b.provider_id,
                    "items": [
                        {
                            "item_name": item.item_name,
                            "unit_price": item.unit_price,
                            "quantity": item.quantity,
                            "matched_product_id": item.matched_product_id,
                        }
                        for item in b.items
                    ],
                }
                for b in self.baskets
            ],
        }
        return hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()[:16]

    def verify_immutable(self) -> bool:
        """Verify plan hasn't been mutated since creation."""
        return self.hash == self._compute_hash()

    def mark_approved(self) -> None:
        if self.status != PlanStatus.DRAFT:
            raise ValueError("Only draft plans can be approved")
        self.status = PlanStatus.APPROVED
        self.approved_at = datetime.utcnow()

    def mark_applied(self) -> None:
        if self.status != PlanStatus.APPROVED:
            raise ValueError("Only approved plans can be applied")
        self.status = PlanStatus.APPLIED
        self.applied_at = datetime.utcnow()

    def is_stale(self) -> bool:
        if self.approved_at is None:
            return False
        elapsed = (datetime.utcnow() - self.approved_at).total_seconds() / 60
        return elapsed > self.stale_after_minutes


class CartAction(BaseModel):
    """Action to perform on provider cart."""

    provider_id: str
    item_name: str
    product_id: str
    quantity: int
    action: str  # "add", "update", "remove"
    expected_price: float | None = None


class Location(BaseModel):
    """User location with pincode and per-provider addresses."""

    name: str = Field(..., min_length=1, description="Location name (e.g., 'home', 'office')")
    pincode: str = Field(..., pattern=r"^[1-9][0-9]{5}$", description="6-digit Indian pincode")
    address: str | None = Field(None, description="Full address for delivery")
    provider_addresses: dict[str, str] = Field(default_factory=dict, description="Per-provider address overrides")
    is_default: bool = False

    @field_validator("pincode")
    @classmethod
    def validate_pincode(cls, v: str) -> str:
        if not v.isdigit() or len(v) != 6 or v[0] == "0":
            raise ValueError("Pincode must be 6 digits starting with 1-9")
        return v


class ProductEquivalence(BaseModel):
    """User-defined product equivalence across providers."""

    canonical_name: str
    provider_products: dict[str, str] = Field(
        default_factory=dict,
        description="Map of provider_id -> product_id that represents this canonical product",
    )
    brand: str | None = None
    size: str | None = None


class Preference(BaseModel):
    """User preferences for comparison and planning."""

    split_savings_threshold: float = Field(10.0, ge=0, description="Minimum savings % to recommend split plan")
    max_providers_per_basket: int = Field(3, ge=1, le=10, description="Max providers in a single basket")
    brand_strictness: dict[str, bool] = Field(default_factory=dict, description="Per-item brand strictness")
    default_location: str | None = None
    currency: Currency = Currency.INR
    currency_override: Currency | None = Field(None, description="Force all prices to this currency for comparison")
    price_drift_threshold: float = Field(10.0, ge=0, description="Price drift % threshold to flag at apply time")


class PriceDriftRecord(BaseModel):
    """Record of price drift detected at apply time."""

    item_name: str
    provider_id: str
    planned_unit_price: float
    actual_unit_price: float
    drift_percent: float
    drift_flag: bool = Field(False, description="True if |drift| > 10%")
    detected_at: datetime = Field(default_factory=datetime.utcnow)


class Provider(BaseModel):
    """Provider configuration loaded from YAML file."""

    id: str = Field(..., pattern=r"^[a-z][a-z0-9-]*[a-z0-9]$")
    display_name: str
    transport: TransportType
    capabilities: list[Capability] = Field(default_factory=list)
    allowlist: list[str] = Field(default_factory=list, description="Allowed MCP tool names or HTTP endpoints")
    request_templates: dict[str, dict[str, Any]] = Field(default_factory=dict)
    response_mappings: dict[str, str] = Field(default_factory=dict)
    cart_mode: CartMode = CartMode.APPEND
    rate_limit_seconds: int = Field(5, ge=5, description="Minimum seconds between requests")
    serves_pincodes: list[str] = Field(default_factory=list, description="Pincodes this provider serves")
    currency: Currency = Currency.INR
    fee_overrides: dict[str, Any] = Field(default_factory=dict)
    max_file_size: int = Field(512 * 1024, description="Max provider file size in bytes")
    status: ProviderStatus = ProviderStatus.ENABLED
    file_path: str | None = None  # Populated by loader

    def has_capability(self, cap: Capability) -> bool:
        return cap in self.capabilities

    def serves_pincode(self, pincode: str) -> bool:
        if not self.serves_pincodes:
            return True  # No restriction = serves all
        return pincode in self.serves_pincodes
