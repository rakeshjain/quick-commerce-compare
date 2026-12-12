# Config Module (`src/qcompare/config.py`)

## Purpose
User configuration loader for locations, preferences, product equivalences, and plan storage.

## Constants

```python
CONFIG_DIR = Path.home() / ".config" / "qcompare"
CONFIG_FILE = CONFIG_DIR / "config.yaml"
MATCHES_FILE = CONFIG_DIR / "matches.yaml"
STATE_DIR = CONFIG_DIR / "state"
PLANS_DIR = STATE_DIR / "plans"
```

## Functions

### `ensure_config_dirs()`
Create config directories with restrictive permissions (700 for dirs, 600 for files).

### `load_config() -> dict`
Load user config from `config.yaml`. Creates default if not exists.

**Default Config:**
```yaml
locations: []
preferences:
  split_savings_threshold: 10.0
  max_providers_per_basket: 3
  brand_strictness: {}
  default_location: null
  currency: INR
```

### `save_config(config: dict)`
Save user config to `config.yaml` with 600 permissions.

### `create_default_config() -> dict`
Return default configuration structure.

### Location Management

#### `load_locations() -> list[Location]`
Load all saved locations, skipping invalid ones.

#### `save_location(location: Location)`
Save or update location. If default, unsets other defaults.

#### `remove_location(name: str) -> bool`
Remove location by name. Returns True if removed.

#### `get_location(name: str) -> Location | None`
Get location by name.

#### `get_default_location() -> Location | None`
Get default location, or first location if none marked default.

#### `set_default_location(name: str) -> bool`
Set location as default. Returns True if found.

### Preference Management

#### `load_preferences() -> Preference`
Load user preferences from config.

#### `save_preferences(preferences: Preference)`
Save preferences to config.

### Product Equivalences

#### `load_equivalences() -> dict[str, ProductEquivalence]`
Load equivalences from `matches.yaml`.

#### `save_equivalences(equivalences: dict)`
Save equivalences to `matches.yaml`.

#### `add_equivalence(equivalence: ProductEquivalence)`
Add or update equivalence.

#### `remove_equivalence(canonical_name: str) -> bool`
Remove equivalence by canonical name.

### Plan Storage

#### `save_plan(plan) -> Path`
Save approved plan to `PLANS_DIR/{plan_id}.json` with 600 permissions.

#### `load_plan(plan_id: str) -> Plan | None`
Load plan by ID. Converts ISO datetime strings back to datetime objects.

#### `list_plans() -> list[Plan]`
List all saved plans sorted by created_at descending.

#### `cleanup_old_plans(max_days: int = 7) -> int`
Remove plans older than max_days. Returns count removed.

## File Permissions

All config files and directories created with restrictive permissions:
- Directories: 700 (owner only)
- Files: 600 (owner read/write only)

## Testing

Integration tests: `tests/integration/test_locations.py`

## Gotchas

1. **Datetime serialization**: Plans saved as JSON with ISO format strings; loaded with `datetime.fromisoformat()`
2. **Default location fallback**: `get_default_location()` returns first location if none marked default
3. **Invalid locations skipped**: `load_locations()` silently skips invalid entries
4. **Plan cleanup**: Not automatic - must be called explicitly (e.g., on `qcompare plan` run)
5. **Config directory**: Created on first access via `ensure_config_dirs()`