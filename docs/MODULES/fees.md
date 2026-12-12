# Fees Module (`src/qcompare/core/fees.py`)

## Purpose
Fee calculation engine for provider baskets. Calculates delivery, handling, small cart fees, free delivery thresholds, and minimum order values per provider.

## Main Class: `FeeCalculator`

### Constructor
```python
def __init__(self, fees_file: Path | None = None)
```
- Default: `data/fees.yaml` (repo root or package)

### Data Class: `FeeRules`
```python
@dataclass
class FeeRules:
    delivery_type: str = "flat"
    delivery_amount: float = 20.0
    handling_type: str = "flat"
    handling_amount: float = 5.0
    small_cart_fee_type: str = "flat"
    small_cart_fee_amount: float = 15.0
    small_cart_fee_threshold: float = 200.0
    free_delivery_threshold: float = 499.0
    minimum_order_value: float = 199.0
    currency: Currency = INR
```

### Methods

#### `_load_default_rules(fees_file) -> FeeRules`
Load default fee rules from YAML.

#### `_get_provider_rules(provider) -> FeeRules`
Merge defaults with provider `fee_overrides`.

**Override Fields:**
- `delivery`: {type, amount}
- `handling`: {type, amount}
- `small_cart_fee`: {type, amount, threshold}
- `free_delivery_threshold`: float
- `minimum_order_value`: float
- `currency`: Currency

#### `calculate(provider, subtotal) -> FeeBreakdown`
Calculate fee breakdown for a basket.

**Args:**
- `provider`: Provider configuration
- `subtotal`: float - Sum of item prices (before fees)

**Returns:** `FeeBreakdown`

**Logic:**
1. Get provider rules (defaults + overrides)
2. Check minimum order: `subtotal >= minimum_order_value`
3. Delivery fee: 0 if `subtotal >= free_delivery_threshold` else `delivery_amount`
4. Handling fee: always `handling_amount`
5. Small cart fee: `small_cart_fee_amount` if `subtotal < small_cart_fee_threshold` else 0
6. Total: `subtotal + delivery_fee + handling_fee + small_cart_fee`

#### `validate_minimum_order(provider, subtotal) -> tuple[bool, str | None]`
Check if subtotal meets minimum order value.

**Returns:** (is_valid, error_message)

## Default Fee Rules (`data/fees.yaml`)

```yaml
default_fees:
  delivery:
    type: flat
    amount: 20
    currency: INR
  handling:
    type: flat
    amount: 5
    currency: INR
  small_cart_fee:
    type: flat
    amount: 15
    currency: INR
    threshold: 200
  free_delivery_threshold:
    type: threshold
    amount: 499
  minimum_order_value:
    type: threshold
    amount: 199
```

## Fee Calculation Rules

```
1. Start with item subtotal
2. If subtotal < minimum_order_value -> flag (minimum_order_met = False)
3. If subtotal >= free_delivery_threshold -> delivery_fee = 0
4. If subtotal < small_cart_fee_threshold -> add small_cart_fee
5. Always add handling_fee
6. Total = subtotal + delivery_fee + handling_fee + small_cart_fee
```

## Example Calculations

| Subtotal | Delivery | Handling | Small Cart | Min Order Met | Total |
|----------|----------|----------|------------|---------------|-------|
| 100      | 20       | 5        | 15         | False         | 140   |
| 300      | 20       | 5        | 0          | True          | 325   |
| 500      | 0        | 5        | 0          | True          | 505   |
| 600      | 0        | 5        | 0          | True          | 605   |

## Provider Override Example

```yaml
fee_overrides:
  delivery:
    type: flat
    amount: 30
  free_delivery_threshold: 299
  minimum_order_value: 99
```

With overrides:
- Subtotal 200: delivery=30 (not free yet)
- Subtotal 300: delivery=0 (free delivery at 299)
- Subtotal 150: minimum_order_met=True (threshold 99)

## Testing

Unit tests: `tests/unit/test_fees.py`

Covers:
- Default fees at various subtotals
- Free delivery threshold
- Small cart fee
- Minimum order validation
- Provider fee overrides
- Different currency

## Gotchas

1. **Flat fees only**: Current implementation only supports `type: flat`
2. **Fee recalculation in planner**: Split plan uses simplified fee calc (not provider-specific)
3. **Currency**: All fees in provider's currency (default INR)
4. **Minimum order**: Flagged but doesn't block comparison; apply may fail
5. **Handling fee**: Always applied regardless of subtotal
6. **File location**: Searches repo root first, then package-relative