# Core Models (`src/qcompare/core/models.py`)

## Purpose
Pydantic v2 models for all domain entities. Single source of truth for data structures.

## Enums

### `TransportType`
Communication mechanism for providers.
```python
MCP = "mcp"
HTTP = "http"
BROWSER = "browser"
CLI = "cli"
```

### `Capability`
Provider capabilities.
```python
SERVICEABILITY = "serviceability"
SEARCH = "search"
CART_GET = "cart_get"
CART_SET = "cart_set"
FEES = "fees"
```

### `CartMode`
Cart update mode.
```python
APPEND = "append"      # Add to existing cart
REPLACE = "replace"    # Clear cart, add plan items
```

### `ProviderStatus`
Provider registry status.
```python
ENABLED = "enabled"
DISABLED = "disabled"
ERROR = "error"
```

### `MatchConfidence`
Product match confidence levels.
```python
EXACT = "exact"              # Score >= 0.95
NEEDS_REVIEW = "needs_review" # Score 0.80-0.95
NO_MATCH = "no_match"        # Score < 0.80
```

### `PlanStatus`
Plan lifecycle state.
```python
DRAFT = "draft"
APPROVED = "approved"
APPLIED = "applied"
EXPIRED = "expired"
```

### `Currency`
Supported currencies.
```python
INR = "INR"
USD = "USD"
```

### `PlanVariant`
Plan generation variants.
```python
SINGLE_PROVIDER = "single_provider"
SPLIT_PER_ITEM = "split_per_item"
```

## Models

### `GroceryItem`
User's grocery list item.
```python
name: str                    # Required, min 1 char
brand: str | None            # Optional brand
size: str | None             # Optional size (e.g., "1L", "500g", "6pcs")
quantity: int = 1            # Default 1, ge=1
category: str | None         # Optional category hint
notes: str | None            # Optional user notes
brand_strict: bool = False   # Only match exact brand
```

**Methods:**
- `display_name()` -> str: Search-friendly name with brand + size

**Validation:**
- `name` cannot be empty or whitespace

### `NormalizedUnit`
Normalized unit representation.
```python
base_unit: str      # "grams", "milliliters", "count"
amount: float       # Amount in base unit
original_unit: str  # Original unit from input
original_amount: float # Original amount
```

### `PriceQuote`
Price quote from a provider for a specific item.
```python
provider_id: str
item_name: str
matched_product_id: str | None
matched_product_name: str
unit_price: float              # Price per normalized unit
normalized_unit: NormalizedUnit
total_price: float             # unit_price * quantity
quantity: int
currency: Currency = INR
fetched_at: datetime           # Required for provenance
confidence: MatchConfidence = EXACT
needs_review: bool = False
raw_response: dict | None      # Provider's raw response for debugging
```

**Properties:**
- `provenance` -> str: f"{provider_id}@{fetched_at.isoformat()}"

### `FeeBreakdown`
Detailed fee breakdown for a basket.
```python
subtotal: float
delivery_fee: float
handling_fee: float
small_cart_fee: float
free_delivery_applied: bool
minimum_order_met: bool
total: float
currency: Currency = INR
```

### `Basket`
Basket of items from a single provider with fees.
```python
provider_id: str
provider_name: str
items: list[PriceQuote] = []
fees: FeeBreakdown | None = None
serviceable: bool = True
serviceability_notes: str | None = None
manual_add_needed: bool = False  # Provider lacks cart_set
fetched_at: datetime
```

**Properties:**
- `item_count` -> int: Number of items
- `total_items_quantity` -> int: Sum of quantities

### `Plan`
Immutable shopping plan generated from comparison.
```python
plan_id: str = uuid4()[:8]     # Auto-generated 8-char ID
variant: PlanVariant
baskets: list[Basket] = []
recommended: bool = False
savings_vs_next_best: float = 0.0
total_items: int = 0
total_cost: float = 0.0
currency: Currency = INR
status: PlanStatus = DRAFT
created_at: datetime
approved_at: datetime | None = None
applied_at: datetime | None = None
stale_after_minutes: int = 15
max_retention_days: int = 7
hash: str = ""                 # SHA-256 of content
```

**Methods:**
- `_compute_hash()` -> str: SHA-256 of plan content
- `verify_immutable()` -> bool: Check hash matches
- `mark_approved()`: Transition DRAFT -> APPROVED
- `mark_applied()`: Transition APPROVED -> APPLIED
- `is_stale()` -> bool: Check if approved_at > stale_after_minutes

**Immutability:**
- Hash computed on creation from variant + baskets content
- Any mutation changes hash, `verify_immutable()` returns False
- State transitions enforced: DRAFT -> APPROVED -> APPLIED (one-way)

### `CartAction`
Action to perform on provider cart.
```python
provider_id: str
item_name: str
product_id: str
quantity: int
action: str                    # "add", "update", "remove"
expected_price: float | None
```

### `Location`
User location with pincode and per-provider addresses.
```python
name: str                      # Required, min 1 char
pincode: str                   # Required, 6-digit Indian pincode (^[1-9][0-9]{5}$)
address: str | None = None
provider_addresses: dict[str, str] = {}  # Per-provider overrides
is_default: bool = False
```

**Validation:**
- `pincode` must be 6 digits starting with 1-9

### `ProductEquivalence`
User-defined product equivalence across providers.
```python
canonical_name: str
provider_products: dict[str, str] = {}  # provider_id -> product_id
brand: str | None = None
size: str | None = None
```

### `Preference`
User preferences for comparison and planning.
```python
split_savings_threshold: float = 10.0    # Min savings % for split recommendation
max_providers_per_basket: int = 3        # Max providers in split plan (1-10)
brand_strictness: dict[str, bool] = {}   # Per-item brand strictness
default_location: str | None = None
currency: Currency = INR
```

### `PriceDriftRecord`
Record of price drift detected at apply time.
```python
item_name: str
provider_id: str
planned_unit_price: float
actual_unit_price: float
drift_percent: float
drift_flag: bool = False    # True if |drift| > 10%
detected_at: datetime
```

### `Provider`
Provider configuration loaded from YAML file.
```python
id: str                      # Pattern: ^[a-z][a-z0-9-]*[a-z0-9]$
display_name: str
transport: TransportType
capabilities: list[Capability] = []
allowlist: list[str] = []
request_templates: dict[str, dict] = {}
response_mappings: dict[str, str] = {}
cart_mode: CartMode = APPEND
rate_limit_seconds: int = 5  # >= 5
serves_pincodes: list[str] = []
currency: Currency = INR
fee_overrides: dict[str, Any] = {}
max_file_size: int = 524288  # 512KB
status: ProviderStatus = ENABLED
file_path: str | None = None
```

**Methods:**
- `has_capability(cap: Capability)` -> bool
- `serves_pincode(pincode: str)` -> bool: True if empty list or pincode in list

## Relationships

```mermaid
erDiagram
    Plan ||--o{ Basket : contains
    Basket ||--o{ PriceQuote : items
    PriceQuote }|--|| NormalizedUnit : normalized_unit
    PriceQuote }|--|| Provider : provider_id
    Basket }|--|| FeeBreakdown : fees
    Plan }|--|| Location : location_id
    Plan }|--|| Preference : preferences
    GroceryItem }|--|| ProductEquivalence : matches
    Provider }|--|| Location : serves_pincodes
```

## Gotchas

1. **Plan immutability**: Hash computed in `__init__`. Don't mutate plans after creation.
2. **Provenance required**: `PriceQuote.fetched_at` and `provider_id` mandatory; `ComparisonOrchestrator.enforce_provenance()` rejects missing.
3. **Currency handling**: All prices assumed INR. Multi-currency not fully implemented.
4. **Provider status**: `file_path` used to determine if `.disabled.yml` (DISABLED) or regular (ENABLED).
5. **Pincode validation**: Strict regex `^[1-9][0-9]{5}$` - no leading zeros, exactly 6 digits.