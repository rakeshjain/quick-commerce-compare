# ADR-004: Price Drift Detection at Apply Time

## Status
Accepted

## Date
2026-12-10

## Context
Prices can change between plan generation (compare) and plan application (apply). Users need to know if prices have drifted significantly.

## Decision
Re-verify prices at apply time before adding items to cart:
1. Search for each planned item by `matched_product_name`
2. Find product by `matched_product_id`
3. Calculate current unit price
4. Compute drift: `|current - planned| / planned * 100`
5. Flag if `drift_percent > 10%` (`drift_flag=True`)
6. Report in `ApplyResult.price_drift_records`
7. Still add item to cart (don't block on drift)

## Consequences

### Positive
- **Transparency**: User sees actual vs planned prices
- **No silent changes**: Drift always reported
- **Non-blocking**: Apply continues even with drift
- **Configurable threshold**: 10% default, could be made configurable

### Negative
- **Extra API calls**: One search per item at apply time
- **Latency**: Apply takes longer due to re-verification
- **Race condition**: Price could change between re-verify and cart add

## Implementation
- `src/qcompare/apply.py` - `_apply_to_provider()` re-verifies each item
- `src/qcompare/core/models.py` - `PriceDriftRecord` model
- `src/qcompare/errors.py` - `APPLY_PRICE_DRIFT` error code

## Related
- ADR-003: Immutable Plans