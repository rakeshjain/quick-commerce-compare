# Data Model

## Entity Relationship Diagram

```mermaid
erDiagram
    USER ||--o{ LOCATION : saves
    USER ||--o{ PREFERENCE : configures
    USER ||--o{ PRODUCT_EQUIVALENCE : defines
    USER ||--o{ PLAN : creates
    
    PLAN ||--o{ BASKET : contains
    BASKET }|--|| PROVIDER : from
    BASKET ||--o{ PRICE_QUOTE : items
    PRICE_QUOTE }|--|| NORMALIZED_UNIT : normalized_unit
    PRICE_QUOTE }|--|| GROCERY_ITEM : for
    BASKET }|--|| FEE_BREAKDOWN : fees
    
    PROVIDER ||--o{ CAPABILITY : supports
    PROVIDER ||--o{ REQUEST_TEMPLATE : defines
    PROVIDER ||--o{ FEE_OVERRIDE : overrides
    
    PLAN ||--o{ APPLY_RESULT : applied_via
    APPLY_RESULT }|--|| PROVIDER : for
    APPLY_RESULT ||--o{ PRICE_DRIFT_RECORD : detects
```

## Core Entities

### GroceryItem
User-requested product from the grocery list.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| name | str | Yes | Product name (e.g., "Amul butter") |
| brand | str \| None | No | Preferred brand |
| size | str \| None | No | Pack size (e.g., "500g", "1L") |
| quantity | int | No | Quantity desired (default: 1) |
| category | str \| None | No | Category hint (e.g., "dairy") |
| notes | str \| None | No | User notes |
| brand_strict | bool | No | Only match exact brand (default: false) |

**Validation:** `name` required, non-empty. `quantity` ≥ 1.

**Derived:** `display_name()` combines brand + name + size for searching.

---

### NormalizedUnit
Normalized unit representation for price comparison.

| Field | Type | Description |
|-------|------|-------------|
| base_unit | str | "grams", "milliliters", or "count" |
| amount | float | Amount in base unit |
| original_unit | str | Original unit from input |
| original_amount | float | Original amount |

**Conversion Rules** (from `data/units.yaml`):
- Weight → grams (g=1, kg=1000)
- Volume → milliliters (ml=1, L=1000)
- Count → count (pcs=1, pack=1)

---

### PriceQuote
Normalized price record from a provider.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| provider_id | str | Yes | Provider identifier |
| item_name | str | Yes | User's item name |
| matched_product_id | str \| None | No | Provider's product ID |
| matched_product_name | str | Yes | Product name from provider |
| unit_price | float | Yes | Price per base unit |
| normalized_unit | NormalizedUnit | Yes | Normalized unit details |
| total_price | float | Yes | unit_price × quantity |
| quantity | int | Yes | Quantity |
| currency | Currency | Yes | INR or USD |
| fetched_at | datetime | Yes | When quote was fetched |
| confidence | MatchConfidence | Yes | EXACT / NEEDS_REVIEW / NO_MATCH |
| needs_review | bool | Yes | True if confidence = NEEDS_REVIEW |
| raw_response | dict \| None | No | Provider's raw response |

**Provenance:** `fetched_at` + `provider_id` mandatory (Constitution V).

---

### FeeBreakdown
Detailed fee breakdown for a basket.

| Field | Type | Description |
|-------|------|-------------|
| subtotal | float | Sum of item prices |
| delivery_fee | float | Delivery charge |
| handling_fee | float | Handling surcharge |
| small_cart_fee | float | Small-cart surcharge |
| free_delivery_applied | bool | Free delivery threshold met |
| minimum_order_met | bool | Minimum order value met |
| total | float | subtotal + all fees |
| currency | Currency | INR or USD |

**Calculation Rules:**
1. Start with subtotal
2. If subtotal < minimum_order_value → flag
3. If subtotal ≥ free_delivery_threshold → delivery = 0
4. If subtotal < small_cart_fee_threshold → add small_cart_fee
5. Always add handling_fee
4. Total = subtotal + delivery + handling + small_cart_fee

---

### Basket
Collection of PriceQuotes for a single provider.

| Field | Type | Description |
|-------|------|-------------|
| provider_id | str | Provider identifier |
| provider_name | str | Human-readable name |
| items | list[PriceQuote] | Quotes for each item |
| fees | FeeBreakdown \| None | Calculated fees |
| serviceable | bool | Whether provider serves location |
| serviceability_notes | str \| None | Reason if not serviceable |
| manual_add_needed | bool | Provider lacks cart_set |
| fetched_at | datetime | When basket computed |

**Properties:**
- `item_count`: Number of items
- `total_items_quantity`: Sum of quantities

---

### Plan
Immutable shopping strategy.

| Field | Type | Description |
|-------|------|-------------|
| plan_id | str | UUID prefix (8 chars) |
| variant | PlanVariant | SINGLE_PROVIDER / SPLIT_PER_ITEM |
| baskets | list[Basket] | Provider baskets |
| recommended | bool | Whether this plan is recommended |
| savings_vs_next_best | float | Savings vs other variant |
| total_items | int | Total item count |
| total_cost | float | Sum of basket totals |
| currency | Currency | INR or USD |
| status | PlanStatus | DRAFT / APPROVED / APPLIED / EXPIRED |
| created_at | datetime | Plan generation time |
| approved_at | datetime \| None | Approval timestamp |
| applied_at | datetime \| None | Apply timestamp |
| stale_after_minutes | int | Staleness threshold (default: 15) |
| max_retention_days | int | Cleanup threshold (default: 7) |
| hash | str | SHA-256 of plan content |

**State Transitions:** DRAFT → APPROVED → APPLIED (one-way, irreversible)

**Immutability:** Hash computed from variant + basket contents. Any mutation fails `verify_immutable()`.

**Staleness:** Plan stale if `approved_at + stale_after_minutes < now`.

---

### Location
Saved shopping location.

| Field | Type | Description |
|-------|------|-------------|
| name | str | User-defined key (e.g., "home") |
| pincode | str | 6-digit Indian pincode |
| address | str \| None | Full delivery address |
| provider_addresses | dict[str, str] | Per-provider address overrides |
| is_default | bool | Default location flag |

**Validation:** `pincode` matches `^[1-9][0-9]{5}$`.

---

### ProductEquivalence
User-defined cross-provider product mapping.

| Field | Type | Description |
|-------|------|-------------|
| canonical_name | str | Human label (e.g., "Amul butter 500g") |
| provider_products | dict[str, str] | provider_id → product_id |
| brand | str \| None | Brand name |
| size | str \| None | Size |

**Storage:** `~/.config/qcompare/matches.yaml`

---

### Preference
User configuration for comparison and planning.

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| split_savings_threshold | float | 10.0 | Min savings % for split recommendation |
| max_providers_per_basket | int | 3 | Cap on providers in split plan (1-10) |
| brand_strictness | dict[str, bool] | {} | Per-item brand strictness |
| default_location | str \| None | None | Default location ID |
| currency | Currency | INR | Default currency |

**Storage:** `~/.config/qcompare/config.yaml`

---

### Provider
Declarative provider configuration (from YAML).

| Field | Type | Description |
|-------|------|-------------|
| id | str | Unique ID (lowercase, hyphens) |
| display_name | str | Human-readable name |
| transport | TransportType | MCP / HTTP / BROWSER / CLI |
| capabilities | list[Capability] | Supported operations |
| allowlist | list[str] | Permitted tools/endpoints |
| request_templates | dict | Per-capability templates |
| response_mappings | dict | Field mappings |
| cart_mode | CartMode | APPEND / REPLACE |
| rate_limit_seconds | int | Min delay between requests (≥5) |
| serves_pincodes | list[str] | Served pincodes (empty = all) |
| currency | Currency | INR / USD |
| fee_overrides | dict | Fee rule overrides |
| max_file_size | int | Max file size (512KB) |
| status | ProviderStatus | ENABLED / DISABLED / ERROR |
| file_path | str \| None | Source file path |

---

### Capability (Enum)
- `SERVICEABILITY` - Check pincode serviceability
- `SEARCH` - Product search
- `CART_GET` - Read cart
- `CART_SET` - Write cart
- `FEES` - Calculate fees

---

### CartMode (Enum)
- `APPEND` - Add to existing cart
- `REPLACE` - Clear cart, add plan items

---

### ApplyResult
Result of applying plan to a provider.

| Field | Type | Description |
|-------|------|-------------|
| provider_id | str | Provider identifier |
| success | bool | Overall success |
| items_added | list[str] | Successfully added items |
| items_failed | list[dict] | Failed items with errors |
| price_drift_records | list[PriceDriftRecord] | Price changes |
| final_cart | dict \| None | Final cart state |
| error | ApplyError \| None | Error if failed |

---

### PriceDriftRecord
Price change detected at apply time.

| Field | Type | Description |
|-------|------|-------------|
| item_name | str | Item name |
| provider_id | str | Provider identifier |
| planned_unit_price | float | Price in approved plan |
| actual_unit_price | float | Price at apply time |
| drift_percent | float | Percentage change |
| drift_flag | bool | True if \|drift\| > 10% |
| detected_at | datetime | Detection timestamp |

---

### ApplyError
Structured error for apply-time failures.

| Field | Type | Description |
|-------|------|-------------|
| error_code | ErrorCode | Machine-readable code |
| message | str | Human-readable description |
| remediation | str | Actionable fix |
| details | ErrorDetail \| None | Structured context |
| provider_id | str \| None | Provider that failed |
| item_name | str \| None | Item that failed |

---

## JSON Schema Examples

### GroceryItem
```json
{
  "name": "Amul Milk",
  "brand": "Amul",
  "size": "1L",
  "quantity": 1,
  "category": "dairy",
  "notes": "Full cream",
  "brand_strict": true
}
```

### PriceQuote
```json
{
  "provider_id": "blinkit",
  "item_name": "Amul Milk",
  "matched_product_id": "amul-milk-1l",
  "matched_product_name": "Amul Milk 1L",
  "unit_price": 0.068,
  "normalized_unit": {
    "base_unit": "milliliters",
    "amount": 1000,
    "original_unit": "L",
    "original_amount": 1
  },
  "total_price": 68.0,
  "quantity": 1,
  "currency": "INR",
  "fetched_at": "2026-12-10T10:30:00Z",
  "confidence": "exact",
  "needs_review": false,
  "raw_response": {"id": "amul-milk-1l", "name": "Amul Milk 1L", "price": 68, "size": "1L"}
}
```

### Plan
```json
{
  "plan_id": "a1b2c3d4",
  "variant": "split_per_item",
  "baskets": [...],
  "recommended": true,
  "savings_vs_next_best": 45.50,
  "total_items": 3,
  "total_cost": 156.75,
  "currency": "INR",
  "status": "approved",
  "created_at": "2026-12-10T10:30:00Z",
  "approved_at": "2026-12-10T10:31:00Z",
  "applied_at": null,
  "stale_after_minutes": 15,
  "max_retention_days": 7,
  "hash": "sha256..."
}
```

## Storage Locations

| Data | Location | Format |
|------|----------|--------|
| Locations, Preferences | `~/.config/qcompare/config.yaml` | YAML |
| Product Equivalences | `~/.config/qcompare/matches.yaml` | YAML |
| Approved Plans | `~/.config/qcompare/state/plans/{plan_id}.json` | JSON |
| Provider Files (user) | `~/.config/qcompare/providers/*.yaml` | YAML |
| Provider Files (bundled) | `providers/*.yaml` | YAML |
| Secrets | `~/.config/qcompare/state/secrets/*` | Plain text (600) |
| Browser Profiles | `~/.config/qcompare/browser_profiles/*` | Playwright data |

## Validation Rules

| Entity | Rules |
|--------|-------|
| GroceryItem | name required, quantity ≥ 1 |
| PriceQuote | provider_id + fetched_at mandatory |
| Plan | Hash verified on load; immutable after approval |
| Location | pincode: 6 digits, first 1-9 |
| Provider | id: lowercase, hyphens, alphanumeric boundaries |
| ProductEquivalence | canonical_name required; provider_products non-empty |

## Migration Notes

- Plan format v1: Includes hash for immutability
- No schema migrations needed (Pydantic handles evolution)
- Backward compatibility: Extra fields ignored, missing get defaults