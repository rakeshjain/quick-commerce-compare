# Matching Module (`src/qcompare/core/matching.py`)

## Purpose
Product matching engine using RapidFuzz for fuzzy matching with configurable confidence thresholds. Supports user-defined equivalences and brand-strict mode.

## Main Class: `ProductMatcher`

### Constructor
```python
def __init__(
    self,
    equivalences_file: Path | None = None,
    preferences: Preference | None = None,
)
```
- `equivalences_file`: Path to `matches.yaml` (default: `~/.config/qcompare/matches.yaml`)
- `preferences`: User preferences for brand strictness (default: empty Preference)

### Constants
```python
EXACT_THRESHOLD = 0.95      # Score >= 0.95 -> EXACT
REVIEW_THRESHOLD = 0.80     # Score 0.80-0.95 -> NEEDS_REVIEW
```

### Methods

#### `_load_equivalences(file) -> dict[str, ProductEquivalence]`
Load equivalences from YAML file. Returns empty dict if file doesn't exist.

#### `_check_equivalence(item, provider_id) -> MatchResult | None`
Check user-defined equivalences first (highest priority).

**Logic:**
1. Look up `item.name.lower()` in equivalences
2. If found, get `provider_products[provider_id]`
3. Return `MatchResult` with `confidence=EXACT`, `matched_via="equivalence"`

#### `_check_brand_strict(item, provider_products) -> list[dict]`
Filter products by brand if brand strict mode enabled.

**Logic:**
1. Check `item.brand_strict` OR `preferences.brand_strictness[item.name.lower()]`
2. If strict and brand specified: filter products where brand in product name/brand
3. Fallback to all products if none match

#### `match(item, provider_id, provider_products) -> MatchResult | None`
Main matching function - single best match.

**Priority:**
1. User equivalence (exact, score=1.0)
2. Brand strict filtering
3. Fuzzy match via RapidFuzz `token_sort_ratio`

**Returns:** `MatchResult` with confidence, score, needs_review, matched_via

#### `match_multiple(item, provider_id, provider_products, limit=3) -> list[MatchResult]`
Get top N matches for review.

**Returns:** List of MatchResult sorted by score descending, filtered by REVIEW_THRESHOLD

### Data Class: `MatchResult`

```python
@dataclass
class MatchResult:
    product_id: str
    product_name: str
    confidence: MatchConfidence
    score: float              # 0.0 - 1.0
    needs_review: bool
    matched_via: str          # "equivalence", "fuzzy", "brand_strict"
```

## Matching Flow

```
match(item, provider_id, provider_products)
    |
    +-- _check_equivalence() -> MatchResult (if found)
    |
    +-- _check_brand_strict() -> filtered_products
    |
    +-- RapidFuzz process.extractOne()
    |     |
    |     +-- search_text = item.display_name().lower()
    |     +-- product_names = [p["name"].lower() for p in filtered_products]
    |     +-- scorer = fuzz.token_sort_ratio
    |     +-- score_cutoff = REVIEW_THRESHOLD * 100
    |
    +-- Determine confidence:
    |     score >= EXACT_THRESHOLD -> EXACT, needs_review=False
    |     score >= REVIEW_THRESHOLD -> NEEDS_REVIEW, needs_review=True
    |     else -> NO_MATCH, needs_review=False
    |
    v
MatchResult
```

## Confidence Thresholds

| Score Range | Confidence | needs_review | Description |
|-------------|------------|--------------|-------------|
| >= 0.95 | EXACT | False | High confidence auto-match |
| 0.80 - 0.95 | NEEDS_REVIEW | True | Ambiguous, flag for user review |
| < 0.80 | NO_MATCH | False | No reasonable match found |

## Equivalences Override

User equivalences take precedence over brand strictness (FR-025):
- If equivalence maps to different brand, it's used anyway
- Output note: "equivalence override for <item>"

## Testing

Unit tests: `tests/unit/test_matching.py`

Key scenarios:
- Exact match with brand + size
- Fuzzy match needs review
- No match returns NO_MATCH
- Brand strict mode filters correctly
- Brand strict with no match falls back
- Equivalence overrides fuzzy match
- Multiple matches sorted by score
- Preference brand strictness respected

## Gotchas

1. **Case insensitive**: All matching done on lowercase
2. **Token sort ratio**: Handles word order differences ("Milk Amul" vs "Amul Milk")
3. **Score cutoff**: `REVIEW_THRESHOLD` applied at extraction; NO_MATCH returned if below
4. **Fallback on brand strict**: If no products match brand, falls back to all products
5. **Equivalences file**: Loaded once at init; changes require new matcher instance
6. **Provider products format**: Expects list of dicts with `id`, `name`, optional `brand`