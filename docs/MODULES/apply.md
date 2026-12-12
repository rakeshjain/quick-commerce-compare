# Apply Module (`src/qcompare/apply.py`)

## Purpose
Executes approved plans by adding items to provider carts, re-verifying prices at apply time, and reporting final totals with price drift detection.

## Main Class: `ApplyEngine`

### Constructor
```python
def __init__(
    self,
    provider_loader: ProviderLoader | None = None,
    fee_calculator: FeeCalculator | None = None,
    unit_normalizer: UnitNormalizer | None = None,
)
```

### Methods

#### `apply_plan(plan_id, location=None, approve=False) -> dict[str, ApplyResult]`
Main entry point to apply a plan.

**Args:**
- `plan_id`: str - Approved plan ID
- `location`: Location | None - Override location (uses default if None)
- `approve`: bool - If True, approve draft plan before applying

**Returns:** Dict[provider_id, ApplyResult]

**Raises:**
- `QCompareError` with `VALIDATION_PLAN_NOT_FOUND` if plan not found
- `QCompareError` if plan not approved and `approve=False`
- `QCompareError` with `VALIDATION_PLAN_STALE` if plan >15 min old

**Flow:**
1. Load plan via `load_plan(plan_id)`
2. Validate plan status (must be APPROVED or DRAFT with approve=True)
3. Check staleness (`plan.is_stale()`)
4. Get location (default if not provided)
5. For each basket in plan:
   - Load provider via `provider_loader.get_enabled_provider()`
   - Skip if provider disabled/missing (error result)
   - Call `_apply_to_provider()`
6. If all successful: `plan.mark_applied()` and `save_plan()`
7. Return results dict

#### `_apply_to_provider(provider, plan_basket, location) -> ApplyResult`
Apply plan items to a single provider's cart.

**Flow:**
1. Check `can_set_cart(provider)` capability
2. Create driver
3. If REPLACE mode: `get_cart()` to read existing items
4. For each quote in plan basket:
   - Re-verify price: `driver.search_products(quote.matched_product_name)`
   - Find matched product by `product_id`
   - Calculate price drift if current price available
   - Create cart item dict with `product_id`, `name`, `quantity`
   - `driver.set_cart([cart_item], mode=provider.cart_mode.value)`
5. Read final cart if `can_get_cart(provider)`
6. If REPLACE mode: detect displaced items (existing not in final)
7. Return `ApplyResult`

### Data Class: `ApplyResult`

```python
@dataclass
class ApplyResult:
    provider_id: str
    success: bool
    items_added: list[str]
    items_failed: list[dict[str, Any]]  # {item, error}
    price_drift_records: list[PriceDriftRecord]
    final_cart: dict[str, Any] | None = None
    error: ApplyError | None = None
```

## Price Drift Detection

At apply time, each item's price is re-verified:
1. Search for `matched_product_name` at provider
2. Find product by `matched_product_id`
3. Extract current price and size
4. Normalize and calculate current unit price
5. Compute drift: `abs(current - planned) / planned * 100`
6. Flag if `drift_percent > 10%` (`drift_flag=True`)
7. Record in `PriceDriftRecord` with both prices and timestamp

## Cart Modes

### APPEND (default)
- Items added to existing cart
- `get_cart()` NOT called before adding (only at end for final state)
- `set_cart()` called with `mode="append"` per item

### REPLACE
- `get_cart()` called FIRST to capture existing items
- `set_cart()` called with `mode="replace"` per item
- After all items: `get_cart()` again
- Displaced items = existing items not in final cart
- Reports `APPLY_CART_REPLACED` error with displaced list

## Convenience Function

#### `apply_plan(plan_id, location=None, approve=False) -> dict[str, ApplyResult]`
Creates `ApplyEngine` and calls `apply_plan()`.

## Error Handling

| Scenario | Result |
|----------|--------|
| Plan not found | `QCompareError(VALIDATION_PLAN_NOT_FOUND)` |
| Plan not approved, no --approve | `QCompareError(VALIDATION_PLAN_NOT_FOUND)` |
| Plan stale (>15 min) | `QCompareError(VALIDATION_PLAN_STALE)` |
| Provider disabled/missing | `ApplyResult` with error `PROVIDER_DISABLED` |
| Provider lacks cart_set | `ApplyResult` with error `PROVIDER_MISSING_CAPABILITY` |
| Login expired | `ApplyError(AUTH_LOGIN_EXPIRED)` raised |
| Rate limited | `ApplyError(RATE_LIMIT_EXCEEDED)` raised |
| Provider down | `ApplyResult` with error `AUTH_PROVIDER_DOWN` |
| Cart REPLACE displaced items | `ApplyResult.error = APPLY_CART_REPLACED` |
| Partial item failures | `items_added` + `items_failed` populated |

## Data Flow

```
apply_plan(plan_id, location, approve)
    |
    v
ApplyEngine.apply_plan()
    |
    +-- load_plan(plan_id)
    +-- validate status + staleness
    +-- get location
    |
    +-- for each basket in plan.baskets:
    |     |
    |     +-- provider_loader.get_enabled_provider(basket.provider_id)
    |     +-- _apply_to_provider()
    |           |
    |           +-- check can_set_cart()
    |           +-- create driver
    |           +-- if REPLACE: get_cart() -> existing_items
    |           +-- for each quote:
    |                 +-- search_products() -> current price
    |                 +-- calculate price drift
    |                 +-- set_cart(item, mode)
    |           +-- get_cart() -> final_cart
    |           +-- if REPLACE: detect displaced
    |           +-- return ApplyResult
    |
    +-- if all success: plan.mark_applied(), save_plan()
    |
    v
dict[provider_id, ApplyResult]
```

## Testing

- Unit tests: `tests/unit/test_cart_modes.py` (replace/append logic)
- Integration tests: `tests/integration/test_apply.py` (full flow with fake provider)

## Gotchas

1. **Plan immutability**: Plan status transitions enforced (DRAFT -> APPROVED -> APPLIED)
2. **Staleness check**: Based on `approved_at` + `stale_after_minutes` (default 15)
3. **Price drift**: Re-verification uses `matched_product_name` search, not exact product_id lookup
4. **REPLACE mode**: Reads cart twice (before and after); displaced items reported but not restored
5. **Partial success**: Failed items don't rollback successful ones; per-provider `applied_at`
6. **Search-only providers**: Detected via `requires_manual_add()`; returns error `PROVIDER_MISSING_CAPABILITY`