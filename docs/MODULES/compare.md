# Comparison Module (`src/qcompare/compare.py`)

## Purpose
Orchestrates price comparison across multiple providers: searches, matches products, normalizes units, calculates fees, produces comparable baskets.

## Main Class: `ComparisonOrchestrator`

### Constructor
```python
def __init__(
    self,
    provider_loader: ProviderLoader | None = None,
    unit_normalizer: UnitNormalizer | None = None,
    product_matcher: ProductMatcher | None = None,
    fee_calculator: FeeCalculator | None = None,
    preferences: Any | None = None,
)
```
All dependencies optional; defaults created if not provided.

### Methods

#### `compare(items, location, enabled_provider_ids=None) -> list[Basket]`
Main entry point for price comparison.

**Args:**
- `items`: List[GroceryItem] - Items to compare (min 1)
- `location`: Location | None - Delivery location (uses default if None)
- `enabled_provider_ids`: list[str] | None - Optional provider filter

**Returns:** List[Basket] - One per provider (including non-serviceable)

**Raises:**
- `QCompareError` with `VALIDATION_EMPTY_GROCERY_LIST` if no items
- `QCompareError` with `VALIDATION_INVALID_LOCATION` if no location
- `QCompareError` with `PROVIDER_MISSING_CAPABILITY` if no enabled providers

**Flow:**
1. Validate items and location
2. Load providers (filtered or all enabled)
3. Parallel search across providers via `_search_provider()`
4. Handle exceptions gracefully
5. Return all baskets (serviceable and non-serviceable)

#### `_search_provider(provider, items, location) -> Basket`
Search a single provider for all items.

**Flow:**
1. Check `can_search(provider)` capability
2. Check `provider.serves_pincode(location.pincode)`
3. Get per-provider address override
4. Create appropriate driver via `_create_driver()`
5. For each item:
   - Search via driver
   - Match via `product_matcher.match()`
   - Skip if no match or `NO_MATCH` confidence
   - Extract price, size from matched product
   - Normalize unit via `unit_normalizer.normalize()`
   - Calculate unit price via `unit_normalizer.unit_price()`
   - Create `PriceQuote` with provenance
6. Calculate fees via `fee_calculator.calculate()`
7. Return `Basket` with items, fees, serviceability

#### `_create_driver(provider) -> TransportDriver`
Factory for transport drivers based on `provider.transport`.

#### `enforce_provenance(baskets) -> list[Basket]`
Filter out `PriceQuote`s without `fetched_at` and `provider_id`. Recalculate fees.

### Convenience Function

#### `compare_prices(items, location, provider_ids) -> list[Basket]`
Async function that creates orchestrator and runs comparison with provenance enforcement.

## Data Flow

```
compare_prices(items, location, provider_ids)
    |
    v
ComparisonOrchestrator.compare()
    |
    +-- load providers (ProviderLoader)
    |
    +-- for each provider (asyncio.gather):
    |     |
    |     +-- _search_provider()
    |           |
    |           +-- check capability + serviceability
    |           +-- create driver (_create_driver)
    |           +-- for each item:
    |                 +-- driver.search_products()
    |                 +-- product_matcher.match()
    |                 +-- unit_normalizer.normalize()
    |                 +-- unit_normalizer.unit_price()
    |                 +-- create PriceQuote
    |           +-- fee_calculator.calculate()
    |           +-- create Basket
    |
    +-- handle exceptions (return error Basket)
    |
    +-- enforce_provenance()
    |
    v
list[Basket]
```

## Driver Interface

All drivers must implement:
```python
async def search_products(query: str, pincode: str, address: str | None) -> list[dict]
async def check_serviceability(pincode: str, address: str | None) -> dict
async def get_cart() -> dict
async def set_cart(items: list[dict], mode: str) -> dict
async def get_fees(cart_items: list[dict], pincode: str) -> dict
```

## Error Handling

- Individual provider failures don't stop comparison
- `asyncio.gather(*tasks, return_exceptions=True)` collects all results
- Exceptions converted to non-serviceable Baskets with error notes
- If ALL providers fail: handled at CLI/MCP layer

## Configuration Dependencies

- `ProviderLoader` for provider discovery
- `UnitNormalizer` with `data/units.yaml`
- `ProductMatcher` with `matches.yaml` equivalences
- `FeeCalculator` with `data/fees.yaml` + provider overrides
- `Preference` for brand strictness

## Testing

Unit tests in `tests/unit/test_*.py` test individual components.
Integration tests in `tests/integration/test_compare.py` test full flow with fake provider.

## Gotchas

1. **Parallel search**: All providers searched concurrently; rate limiting per driver
2. **Provenance enforcement**: Runs AFTER all searches; drops quotes without timestamp/provider
3. **Non-serviceable baskets**: Included in results for reporting; filtered by planner
4. **Size parsing**: `unit_normalizer.normalize()` returns None for unparseable sizes; item skipped
5. **Match confidence**: `NEEDS_REVIEW` quotes still included but flagged; `NO_MATCH` skipped