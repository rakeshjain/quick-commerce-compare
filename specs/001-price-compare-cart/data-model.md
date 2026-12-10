# Data Model

**Date**: 2026-12-10

---

## GroceryItem

User-requested product from the grocery list.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| name | str | Yes | Product name (e.g., "Amul butter") |
| brand | str \| None | No | Preferred brand (e.g., "Amul") |
| size | str | No | Pack size description (e.g., "500g", "1L") |
| quantity | int | No | Quantity desired (default: 1) |
| brand_strict | bool | No | If true, only match exact brand (default: false) |

**Validation**: `name` is required. `quantity` ≥ 1.

**Derived**: `normalized_size` → computed by `units.py` from `size` (e.g., "500g" → {value: 500, unit: "grams"}).

---

## Provider

Declarative provider configuration (loaded from YAML files).

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| id | str | Yes | Unique identifier (e.g., "blinkit", "zepto") |
| display_name | str | Yes | Human-readable name (e.g., "Blinkit") |
| transport | TransportConfig | Yes | How to communicate with this provider |
| capabilities | Set[Capability] | Yes | Supported operations |
| allowlist | AllowlistConfig | Yes | Permitted tools/endpoints |
| request_templates | Dict[str, Template] | Conditional | Per-capability request templates (required for each capability) |
| response_mappings | Dict[str, Mapping] | Conditional | Per-capability response field mappings |
| cart | CartConfig | No | Cart behavior (set_mode: add \| replace) |
| rate_limit | RateLimitConfig | No | Inter-request delay (default: 5s) |
| serves_pincodes | List[str] | No | Optional service area pincode prefixes |
| currency | str | No | Currency code returned by provider (default: "INR"; if different, a `currency_conversion` mapping is required) |
| max_file_size | int | No | Max provider file size in bytes (default: 524288 = 512KB, enforced by FR-032) |

**State transitions**: enabled ↔ disabled (file rename to `.disabled.yml`)
**Discovery order**: User files in `~/.config/qcompare/providers/` take precedence over bundled files in `providers/` when the same `id` exists (FR-024a).

---

## TransportConfig

How to communicate with a provider.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| type | Literal["mcp", "http", "browser", "cli"] | Yes | Transport driver to use |
| endpoint | str | Conditional | URL (http), MCP server URL (mcp), or entrypoint script (cli) |
| browser_selector | str | No | CSS/XPath selector for browser transport |
| mcp_tool_prefix | str | No | Prefix for MCP tool names (default: provider id) |

---

## Capability

Enum: `serviceability`, `search`, `cart_get`, `cart_set`, `coupons`, `fees`.

A provider must have at least `search` to participate in comparisons. `cart_set` is required for apply (search-only providers are flagged "manual add needed").

---

## PriceQuote

Normalized price record returned by comparison.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| provider_id | str | Yes | Provider that quoted this price |
| product_id | str | Yes | Provider's internal product ID |
| product_name | str | Yes | Product name as shown by provider |
| brand | str \| None | No | Brand (from provider or matched) |
| unit_price | Decimal | Yes | Price per normalized unit (e.g., per gram) |
| pack_price | Decimal | Yes | Price for the actual pack |
| pack_size | Decimal | Yes | Pack size in normalized units |
| pack_unit | str | Yes | Normalized unit ("grams", "milliliters", "count") |
| in_stock | bool | Yes | Whether item is available |
| eta_minutes | int \| None | No | Estimated delivery time |
| fetched_at | datetime (ISO 8601) | Yes | When this quote was fetched |
| source | str | Yes | Mechanism (MCP tool name, API endpoint, browser selector) |
| match_confidence | float \| None | No | Confidence score from matching |
| needs_review | bool | No | True if match is ambiguous |

**Validation**: `fetched_at` and `source` are mandatory (Constitution V). Records without provenance are rejected.

---

## Basket

Collection of PriceQuotes for a single provider.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| provider_id | str | Yes | Provider for this basket |
| items | List[PriceQuote] | Yes | Quotes for each requested item |
| subtotal | Decimal | Yes | Sum of pack prices |
| delivery_fee | Decimal | Yes | Delivery charge |
| handling_fee | Decimal | Yes | Handling surcharge |
| small_cart_fee | Decimal | Yes | Small-cart surcharge (if applicable) |
| total | Decimal | Yes | subtotal + all fees |
| free_delivery_threshold | Decimal \| None | No | Threshold for free delivery |
| minimum_order_value | Decimal \| None | No | Minimum order value |
| fetched_at | datetime | Yes | When basket was computed |

---

## Plan

Immutable shopping strategy.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| plan_id | str | Yes | SHA-256 hash prefix of plan content |
| variant | Literal["single", "split"] | Yes | Plan type |
| provider_baskets | Dict[str, List[GroceryItem]] | Yes | Items → provider mapping |
| estimated_total | Decimal | Yes | Sum of estimated basket totals |
| savings_vs_alternative | Decimal | No | Amount saved vs. the other variant |
| recommended | bool | Yes | Whether this plan is recommended |
| approved | bool | No | Whether user approved (→ immutable) |
| approved_at | datetime \| None | No | Approval timestamp |
| created_at | datetime | Yes | Plan generation timestamp |
| grocery_list | List[GroceryItem] | Yes | Original request (for reference) |
| location_id | str | Yes | Location used for this plan |
| stale_after_minutes | int | No | Minutes after which plan is considered stale (default: 15, per FR-009a) |
| max_retention_days | int | No | Days to retain approved plan before cleanup (default: 7, per FR-035) |

**State transitions**: draft → approved (one-way, irreversible)
**Immutability**: After `approved = True`, any field change produces a different `plan_id`. Engine rejects mutations.
**Staleness**: Plan is considered stale if `approved_at + stale_after_minutes < now`. Stale plans trigger a warning at apply time but can still be applied (FR-009a).
**Retention**: Approved plans older than `max_retention_days` are eligible for cleanup on next `qcompare plan` run (FR-035).

---

## Location

Saved shopping location.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| id | str | Yes | User-defined key (e.g., "home", "office") |
| pincode | str | Yes | Delivery pincode (must be 6-digit Indian pincode, validated per FR-030) |
| provider_addresses | Dict[str, str] | No | Per-provider address overrides |
| default | bool | No | Whether this is the default location |

**Validation**: `pincode` must match regex `^[1-9][0-9]{5}$`. Invalid pincodes are rejected on `locations add` and at compare time (FR-030).

---

## ProductEquivalence

User-defined cross-provider product mapping.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| description | str | Yes | Human label (e.g., "Amul butter 500g") |
| mappings | Dict[str, str] | Yes | provider_id → provider_product_id |

**Storage**: `~/.config/qcompare/matches.yaml`

---

## Preference

User configuration.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| split_savings_threshold | float | Yes | Minimum savings (%) to recommend split plan |
| max_providers_per_basket | int | Yes | Cap on providers in split plan |
| brand_strictness | Dict[str, bool] | No | Per-category brand strictness |
| default_location | str | No | Default location ID |

**Storage**: `~/.config/qcompare/config.yaml`

---

## CartAction

Record of items added during apply.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| plan_id | str | Yes | Plan that triggered this action |
| provider_id | str | Yes | Provider cart modified |
| items_added | int | Yes | Count of items added |
| final_total | Decimal | Yes | Cart total after add |
| price_drift | List[PriceDriftRecord] | No | Items where price changed |
| applied_at | datetime | Yes | When apply completed |

---

## PriceDriftRecord

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| product_id | str | Yes | Provider product ID |
| planned_price | Decimal | Yes | Price in the approved plan |
| actual_price | Decimal | Yes | Price at apply time |
| difference | Decimal | Yes | actual - planned (positive = more expensive) |
| drift_flag | bool | No | True if absolute difference exceeds 10% of planned unit price (FR-012a) |

---

## ApplyError

Structured error for apply-time failures.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| error | str | Yes | Machine-readable code (e.g., "login_expired", "provider_disabled", "product_unavailable", "all_providers_failed", "no_providers_serviceable", "token_refresh_failed", "provider_file_too_large", "empty_grocery_list", "unsupported_currency") |
| message | str | Yes | Human-readable description |
| remediation | str | No | Actionable fix command or suggestion |
| provider_id | str | No | Provider that failed (if applicable) |
| file | str | No | File path (for provider file errors) |
| line | int | No | Line number (for provider file errors) |
| field | str | No | Field name (for provider file errors) |

---

## ConfigFile (User Configuration)

Parsed from `~/.config/qcompare/config.yaml`.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| locations | Dict[str, Location] | Yes | Saved locations |
| preferences | Preference | Yes | User preferences |
| enabled_providers | List[str] | No | Explicit enable list (default: all non-disabled) |