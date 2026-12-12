# API Reference

## Public Python API

### Core Functions

#### `compare_prices(items, location, provider_ids=None) -> list[Basket]`
Compare prices across providers.

**Parameters:**
- `items`: List[GroceryItem] - Items to compare (min 1)
- `location`: Location | None - Delivery location
- `provider_ids`: List[str] | None - Optional provider filter

**Returns:** List[Basket] - One per provider

**Raises:** QCompareError

---

#### `apply_plan(plan_id, location=None, approve=False) -> dict[str, ApplyResult]`
Apply approved plan to provider carts.

**Parameters:**
- `plan_id`: str - Plan ID
- `location`: Location | None - Override location
- `approve`: bool - Approve draft plan first

**Returns:** Dict[provider_id, ApplyResult]

**Raises:** QCompareError

---

### Core Classes

#### `PlanGenerator(preferences=None)`
Generate shopping plans from baskets.

**Methods:**
- `generate_plans(baskets) -> list[Plan]`
- `generate_plan_from_comparison(baskets, preferences=None) -> list[Plan]`

---

#### `ProviderLoader(bundled_dir=None, user_dir=None)`
Load provider configurations.

**Methods:**
- `load_all() -> dict[str, Provider]`
- `load_enabled() -> dict[str, Provider]`
- `get_provider(id) -> Provider | None`
- `get_enabled_provider(id) -> Provider | None`
- `list_providers() -> list[Provider]`
- `list_enabled_providers() -> list[Provider]`
- `validate_provider_file(path) -> ProviderFile`
- `get_provider_file_path(id) -> Path | None`

---

#### `ProductMatcher(equivalences_file=None, preferences=None)`
Match products across providers.

**Methods:**
- `match(item, provider_id, provider_products) -> MatchResult | None`
- `match_multiple(item, provider_id, provider_products, limit=3) -> list[MatchResult]`

---

#### `UnitNormalizer(units_file=None)`
Normalize units to base units.

**Methods:**
- `parse_quantity(size_str) -> tuple[float, str] | None`
- `normalize(size_str) -> NormalizedUnit | None`
- `unit_price(price, size_str) -> float | None`
- `format_normalized(normalized) -> str`
- `are_compatible(size1, size2) -> bool`

---

#### `FeeCalculator(fees_file=None)`
Calculate provider fees.

**Methods:**
- `calculate(provider, subtotal) -> FeeBreakdown`
- `validate_minimum_order(provider, subtotal) -> tuple[bool, str | None]`

---

### Configuration Functions

| Function | Description |
|----------|-------------|
| `load_config()` | Load user config dict |
| `save_config(config)` | Save user config |
| `load_locations()` | List all locations |
| `save_location(location)` | Save/update location |
| `remove_location(name)` | Remove location |
| `get_location(name)` | Get location by name |
| `get_default_location()` | Get default location |
| `set_default_location(name)` | Set default location |
| `load_preferences()` | Load preferences |
| `save_preferences(prefs)` | Save preferences |
| `load_equivalences()` | Load product equivalences |
| `save_equivalences(equivs)` | Save equivalences |
| `add_equivalence(eq)` | Add equivalence |
| `remove_equivalence(name)` | Remove equivalence |
| `save_plan(plan)` | Save approved plan |
| `load_plan(plan_id)` | Load plan by ID |
| `list_plans()` | List all plans |
| `cleanup_old_plans(days=7)` | Remove old plans |

---

## CLI Commands

### Global Options
- `--json` - Output as JSON
- `--verbose` - Verbose logging

### `qcompare compare`
```bash
qcompare compare [OPTIONS]
```

**Options:**
| Option | Short | Type | Description |
|--------|-------|------|-------------|
| `--item` | `-i` | list[str] | Grocery item (repeatable) |
| `--location` | `-l` | str | Location name |
| `--brand` | `-b` | list[str] | Brand per item |
| `--size` | `-s` | list[str] | Size per item |
| `--quantity` | `-q` | list[int] | Quantity per item |
| `--provider` | `-p` | list[str] | Limit to providers |
| `--json` | | bool | JSON output |

---

### `qcompare plan`
```bash
qcompare plan [OPTIONS]
```

**Options:**
| Option | Short | Type | Default | Description |
|--------|-------|------|---------|-------------|
| `--item` | `-i` | list[str] | | Grocery item |
| `--location` | `-l` | str | default | Location name |
| `--brand` | `-b` | list[str] | | Brand per item |
| `--size` | `-s` | list[str] | | Size per item |
| `--quantity` | `-q` | list[int] | | Quantity per item |
| `--provider` | `-p` | list[str] | | Limit providers |
| `--threshold` | `-t` | float | 10.0 | Savings threshold % |
| `--max-providers` | | int | 3 | Max providers in split |
| `--approve` | `-a` | bool | false | Approve recommended plan |
| `--json` | | bool | false | JSON output |

---

### `qcompare apply`
```bash
qcompare apply PLAN_ID [OPTIONS]
```

**Arguments:**
- `PLAN_ID` - Plan ID to apply

**Options:**
| Option | Short | Type | Default | Description |
|--------|-------|------|---------|-------------|
| `--approve` | `-a` | bool | false | Approve before applying |
| `--location` | `-l` | str | plan's | Override location |
| `--json` | | bool | false | JSON output |

---

### `qcompare providers list`
```bash
qcompare providers list [--json]
```

---

### `qcompare providers validate`
```bash
qcompare providers validate FILE_PATH [--json]
```

---

### `qcompare providers test`
```bash
qcompare providers test PROVIDER_ID [--json]
```

---

### `qcompare providers scaffold`
```bash
qcompare providers scaffold PROVIDER_ID DISPLAY_NAME [OPTIONS]
```

**Options:**
| Option | Short | Type | Default | Description |
|--------|-------|------|---------|-------------|
| `--transport` | `-t` | str | http | Transport type |
| `--output` | `-o` | Path | stdout | Output file |
| `--json` | | bool | false | JSON output |

---

### `qcompare locations list`
```bash
qcompare locations list [--json]
```

---

### `qcompare locations add`
```bash
qcompare locations add NAME PINCODE [OPTIONS]
```

**Options:**
| Option | Short | Type | Description |
|--------|-------|------|-------------|
| `--address` | `-a` | str | Full address |
| `--default` | `-d` | bool | Set as default |
| `--provider-address` | | list[str] | Per-provider address (provider_id=address) |

---

### `qcompare locations remove`
```bash
qcompare locations remove NAME
```

---

### `qcompare locations default`
```bash
qcompare locations default NAME
```

---

### `qcompare preferences show`
```bash
qcompare preferences show [--json]
```

---

### `qcompare preferences set`
```bash
qcompare preferences set [OPTIONS]
```

**Options:**
| Option | Type | Description |
|--------|------|-------------|
| `--split-threshold` | float | Savings % for split recommendation |
| `--max-providers` | int | Max providers in split plan |
| `--default-location` | str | Default location name |
| `--currency` | str | Default currency (INR/USD) |

---

### `qcompare matches list`
```bash
qcompare matches list [--json]
```

---

### `qcompare matches add`
```bash
qcompare matches add CANONICAL_NAME PROVIDER_MAPPING... [OPTIONS]
```

**Arguments:**
- `CANONICAL_NAME` - Canonical product name
- `PROVIDER_MAPPING` - provider_id=product_id (repeatable)

**Options:**
| Option | Type | Description |
|--------|------|-------------|
| `--brand` | str | Brand name |
| `--size` | str | Size |

---

### `qcompare matches remove`
```bash
qcompare matches remove CANONICAL_NAME
```

---

### `qcompare plans list`
```bash
qcompare plans list [--json]
```

---

### `qcompare plans show`
```bash
qcompare plans show PLAN_ID [--json]
```

---

### `qcompare plans cleanup`
```bash
qcompare plans cleanup [--days 7]
```

---

## MCP Tools

### `list_providers`
```json
{}
```

### `check_serviceability`
```json
{"pincode": "110001"}
```

### `search`
```json
{
  "query": "milk",
  "pincode": "110001",
  "provider_ids": ["fake"]
}
```

### `compare`
```json
{
  "items": [{"name": "Milk", "brand": "Amul", "size": "1L", "quantity": 1}],
  "location": "home",
  "provider_ids": ["fake"]
}
```

### `get_plan`
```json
{
  "items": [...],
  "location": "home",
  "provider_ids": ["fake"],
  "threshold": 10.0,
  "max_providers": 3
}
```

### `apply_plan`
```json
{
  "plan_id": "abc12345",
  "location": "home",
  "approve": false
}
```

### `get_carts`
```json
{"provider_ids": ["fake"]}
```

### `validate_provider`
```json
{"file_path": "providers/my-provider.yaml"}
```

### `test_provider`
```json
{"provider_id": "fake"}
```

---

## Data Models (Key Fields)

### `GroceryItem`
```json
{
  "name": "string",
  "brand": "string|null",
  "size": "string|null",
  "quantity": "integer",
  "category": "string|null",
  "notes": "string|null",
  "brand_strict": "boolean"
}
```

### `PriceQuote`
```json
{
  "provider_id": "string",
  "item_name": "string",
  "matched_product_id": "string|null",
  "matched_product_name": "string",
  "unit_price": "number",
  "normalized_unit": {"base_unit": "string", "amount": "number", "original_unit": "string", "original_amount": "number"},
  "total_price": "number",
  "quantity": "integer",
  "currency": "INR|USD",
  "fetched_at": "ISO8601 datetime",
  "confidence": "exact|needs_review|no_match",
  "needs_review": "boolean",
  "raw_response": "object|null"
}
```

### `Basket`
```json
{
  "provider_id": "string",
  "provider_name": "string",
  "items": "PriceQuote[]",
  "fees": "FeeBreakdown|null",
  "serviceable": "boolean",
  "serviceability_notes": "string|null",
  "manual_add_needed": "boolean",
  "fetched_at": "ISO8601 datetime"
}
```

### `Plan`
```json
{
  "plan_id": "string",
  "variant": "single_provider|split_per_item",
  "baskets": "Basket[]",
  "recommended": "boolean",
  "savings_vs_next_best": "number",
  "total_items": "integer",
  "total_cost": "number",
  "currency": "INR|USD",
  "status": "draft|approved|applied|expired",
  "created_at": "ISO8601 datetime",
  "approved_at": "ISO8601 datetime|null",
  "applied_at": "ISO8601 datetime|null",
  "stale_after_minutes": "integer",
  "max_retention_days": "integer",
  "hash": "string"
}
```

### `ApplyResult`
```json
{
  "provider_id": "string",
  "success": "boolean",
  "items_added": "string[]",
  "items_failed": [{"item": "string", "error": "string"}],
  "price_drift_records": "PriceDriftRecord[]",
  "final_cart": "object|null",
  "error": "ApplyError|null"
}
```

### `PriceDriftRecord`
```json
{
  "item_name": "string",
  "provider_id": "string",
  "planned_unit_price": "number",
  "actual_unit_price": "number",
  "drift_percent": "number",
  "drift_flag": "boolean",
  "detected_at": "ISO8601 datetime"
}
```

### `ApplyError`
```json
{
  "error_code": "string",
  "message": "string",
  "remediation": "string",
  "details": {"file": "string", "line": "integer", "field": "string", "expected": "string", "got": "string"},
  "provider_id": "string|null",
  "item_name": "string|null"
}
```