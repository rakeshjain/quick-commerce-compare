# Registry Loader (`src/qcompare/registry/loader.py`)

## Purpose
Loads provider files from bundled (repo) and user config directories. Resolves conflicts: user directory takes precedence over bundled.

## Default Directories

```python
DEFAULT_BUNDLED_DIR = Path(__file__).parent.parent.parent / "providers"  # repo root/providers
DEFAULT_USER_DIR = Path.home() / ".config" / "qcompare" / "providers"
```

## Main Class: `ProviderLoader`

### Constructor
```python
def __init__(
    self,
    bundled_dir: Path | None = None,
    user_dir: Path | None = None,
)
```

### Methods

#### `load_all() -> dict[str, Provider]`
Load all valid providers from both directories.

**Returns:** Dict[provider_id, Provider]

**Conflict Resolution:** User directory takes precedence for duplicate IDs.

**Flow:**
1. Call `validate_provider_files(bundled_dir, user_dir)`
2. Convert `ProviderFile` to internal `Provider` model
3. Return dict

#### `load_enabled() -> dict[str, Provider]`
Load only enabled providers (filters by `status == "enabled"`).

#### `get_provider(provider_id) -> Provider | None`
Get specific provider by ID (from all providers).

#### `get_enabled_provider(provider_id) -> Provider | None`
Get enabled provider by ID (filters by status).

#### `list_providers() -> list[Provider]`
List all providers with status.

#### `list_enabled_providers() -> list[Provider]`
List only enabled providers.

#### `validate_provider_file(file_path) -> ProviderFile`
Validate single provider file (for CLI validate command).

#### `is_provider_disabled(file_path) -> bool`
Check if file is disabled by naming convention (`.disabled.yml` or `.disabled.yaml`).

#### `get_provider_file_path(provider_id) -> Path | None`
Get file path for provider ID.

**Search Order:**
1. User dir: `{provider_id}.yaml` / `.yml`
2. User dir: `{provider_id}.disabled.yaml` / `.yml`
3. Bundled dir: `{provider_id}.yaml` / `.yml`
4. Bundled dir: `{provider_id}.disabled.yaml` / `.yml`

### Factory

```python
def create_provider_loader() -> ProviderLoader
```

## Validation Integration

Uses `validate_provider_files()` from `registry/validation.py` which:
1. Collects all `.yaml`/`.yml` files (excluding `.disabled.*`)
2. Validates each with `validate_provider_file()`
3. Handles duplicates: user > bundled
4. Returns (valid_providers, errors)

## File Naming Convention

| Pattern | Status |
|---------|--------|
| `provider.yaml` / `provider.yml` | Enabled |
| `provider.disabled.yaml` / `.yml` | Disabled (excluded from loading) |

## Testing

Unit tests: `tests/unit/test_loader.py`

Covers:
- Loading from bundled dir
- Loading from user dir
- User precedence over bundled
- Disabled files excluded
- Getting specific providers
- Listing providers
- File path resolution
- Disabled suffix detection

## Gotchas

1. **Disabled files excluded entirely**: Not loaded at all, not just status=DISABLED
2. **Duplicate IDs in same dir**: Reported as error, not loaded
3. **Bundled dir detection**: Works in both development and installed package
4. **File size limit**: 512KB enforced during validation
5. **Status field**: Populated from file naming (enabled/disabled)