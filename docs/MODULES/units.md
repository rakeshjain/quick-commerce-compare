# Units Module (`src/qcompare/core/units.py`)

## Purpose
Unit normalization engine - normalizes all quantities to base units (grams, milliliters, count) for price comparison. Reads rules from `data/units.yaml`.

## Main Class: `UnitNormalizer`

### Constructor
```python
def __init__(self, units_file: Path | None = None)
```
- Default: `data/units.yaml` (repo root or package)

### Data Class: `UnitRule`
```python
@dataclass
class UnitRule:
    base_unit: str    # "grams", "milliliters", "count"
    factor: float     # Conversion factor to base unit
```

### Methods

#### `parse_quantity(size_str) -> tuple[float, str] | None`
Parse size string like "500g", "1kg", "6pcs" into (amount, unit).

**Regex:** `^([\d.]+)\s*([a-zA-Z]+)$`
**Returns:** None if parsing fails or empty input

#### `normalize(size_str) -> NormalizedUnit | None`
Normalize size string to base unit.

**Returns:** `NormalizedUnit` with base_unit, amount in base unit, original values
**Returns:** None if size_str None/empty or unit not recognized

#### `unit_price(price, size_str) -> float | None`
Calculate unit price (price per base unit).

**Formula:** `price / normalized.amount`
**Returns:** None if normalization fails or amount <= 0

#### `format_normalized(normalized) -> str`
Format normalized unit for display.

**Output:**
- grams >= 1000: "X.XX kg"
- grams < 1000: "XXX g"
- ml >= 1000: "X.XX L"
- ml < 1000: "XXX ml"
- count: "X count"

#### `are_compatible(size1, size2) -> bool`
Check if two sizes normalize to same base unit.

## Unit Rules (`data/units.yaml`)

### Base Units
- `grams` - Weight
- `milliliters` - Volume
- `count` - Discrete items

### Weight Conversions (to grams)
| Unit | Factor |
|------|--------|
| g, gm, gram, grams | 1 |
| kg, kgs, kilogram, kilograms | 1000 |

### Volume Conversions (to milliliters)
| Unit | Factor |
|------|--------|
| ml, mL, milliliter, milliliters | 1 |
| l, L, liter, liters, litre, litres | 1000 |

### Count Conversions (to count)
| Unit | Factor |
|------|--------|
| nos, no, pcs, pc, piece, pieces, unit, units, pack, packs, packet, packets | 1 |

## Examples

```python
normalizer = UnitNormalizer()

# Weight
normalizer.normalize("500g")    # NormalizedUnit(grams, 500, "g", 500)
normalizer.normalize("1kg")     # NormalizedUnit(grams, 1000, "kg", 1)
normalizer.unit_price(68, "500g")  # 0.136 per gram

# Volume
normalizer.normalize("1L")      # NormalizedUnit(milliliters, 1000, "L", 1)
normalizer.normalize("500ml")   # NormalizedUnit(milliliters, 500, "ml", 500)
normalizer.unit_price(68, "1L")    # 0.068 per ml

# Count
normalizer.normalize("6pcs")    # NormalizedUnit(count, 6, "pcs", 6)
normalizer.normalize("12")      # None (no unit)
normalizer.unit_price(72, "12pcs") # 6.0 per piece

# Compatibility
normalizer.are_compatible("500g", "1kg")    # True (both grams)
normalizer.are_compatible("500ml", "1L")    # True (both milliliters)
normalizer.are_compatible("500g", "500ml")  # False (different base)
```

## Testing

Unit tests: `tests/unit/test_units.py`

Covers:
- Parse weight (g, kg)
- Parse volume (ml, L)
- Parse count (pcs)
- Normalize to base units
- Unit price calculations
- Format normalized for display
- Compatibility checks

## Gotchas

1. **Case insensitive**: Unit parsing uses `.lower()`
2. **No space required**: "500g" and "500 g" both work
3. **Decimal support**: "1.5kg" -> 1500 grams
4. **Unknown units**: Returns None (item skipped in comparison)
5. **No unit**: "12" without unit returns None
6. **Compound units**: Not supported (e.g., "1kg 500g")
7. **File location**: Searches repo root first, then package-relative