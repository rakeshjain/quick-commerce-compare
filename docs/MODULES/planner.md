# Planner Module (`src/qcompare/core/planner.py`)

## Purpose
Generates shopping plans from provider baskets. Produces two variants and applies recommendation logic based on savings threshold.

## Main Class: `PlanGenerator`

### Constructor
```python
def __init__(self, preferences: Preference | None = None)
```
Uses default `Preference()` if not provided.

### Methods

#### `generate_plans(baskets) -> list[Plan]`
Main entry point - generates all plan variants from baskets.

**Args:**
- `baskets`: List[Basket] - Provider baskets from comparison

**Returns:** List[Plan] - Single-provider and/or split-per-item plans

**Flow:**
1. Filter valid baskets (serviceable, has items, has fees)
2. Generate single-provider plan via `_generate_single_provider_plan()`
3. Generate split plan via `_generate_split_plan()`
4. Apply recommendation via `_apply_recommendation()`
5. Add manual add notes via `_add_manual_add_notes()`
6. Return plans

#### `_generate_single_provider_plan(baskets) -> Plan | None`
Find cheapest single provider basket.

**Logic:**
- Filter: `serviceable=True`, `items` not empty, `fees` not None
- Select: `min(baskets, key=lambda b: b.fees.total)`
- Create Plan with `variant=SINGLE_PROVIDER`, single basket

#### `_generate_split_plan(baskets) -> Plan | None`
Generate split-per-item cheapest plan.

**Logic:**
1. For each item across all baskets, find cheapest provider
2. Group items by provider
3. Limit providers to `preferences.max_providers_per_basket` (keep most items)
4. For each provider group:
   - Recalculate fees for subset (simplified calculation)
   - Create new Basket with selected items
5. Create Plan with `variant=SPLIT_PER_ITEM`

**Fee Recalculation (simplified):**
```python
subtotal = sum(q.total_price for q in quotes)
delivery_fee = 20.0 if subtotal < 500 else 0.0  # Free delivery over 500
handling_fee = 5.0
small_cart_fee = 15.0 if subtotal < 200 else 0.0
total = subtotal + delivery_fee + handling_fee + small_cart_fee
```

#### `_apply_recommendation(plans)`
Apply recommendation logic based on savings threshold.

**Logic:**
- If only one plan: mark recommended
- If both variants:
  - Calculate savings: `single.total_cost - split.total_cost`
  - Savings % = `savings / single.total_cost * 100`
  - If savings% >= `preferences.split_savings_threshold`: recommend split
  - Else: recommend single

#### `_add_manual_add_notes(plans)`
Placeholder for marking search-only providers in plans.

#### `generate_plan_from_comparison(baskets, preferences=None) -> list[Plan]`
Convenience method with optional preference override.

## Plan Variants

### Single-Provider (`SINGLE_PROVIDER`)
- Entire basket from one provider
- Cheapest total cost including fees
- Simpler for user (one checkout)

### Split-Per-Item (`SPLIT_PER_ITEM`)
- Each item from cheapest provider
- Grouped by provider into separate baskets
- Capped at `max_providers_per_basket` (default 3)
- Potentially lower total but multiple checkouts

## Recommendation Logic

```
savings = single.total_cost - split.total_cost
savings_percent = savings / single.total_cost * 100

if savings_percent >= split_savings_threshold:
    split.recommended = True
else:
    single.recommended = True
```

Default threshold: 10% (configurable via `Preference.split_savings_threshold`)

## Provider Limit in Split Plan

If split plan would use more providers than `max_providers_per_basket`:
1. Sort providers by item count descending
2. Keep top N providers
3. Items from excluded providers reassigned to next cheapest among kept providers (not implemented - items dropped)

## Testing

Unit tests: `tests/unit/test_planner.py`

Key test scenarios:
- Single provider picks cheapest
- Split picks cheapest per item
- Recommendation follows threshold
- Max providers limit respected
- Non-serviceable baskets excluded
- Empty baskets returns empty plans
- Tie-breaking by provider ID (alphabetical)

## Gotchas

1. **Fee recalculation**: Split plan uses simplified fee calc (not provider-specific). May differ from actual fees.
2. **Provider limit**: Items from excluded providers are dropped, not reassigned
3. **Currency mixing**: Split plan with mixed currencies uses first basket's currency
4. **Manual add notes**: `_add_manual_add_notes()` is a no-op placeholder
5. **Plan hash**: Plans are immutable; hash computed from variant + basket contents