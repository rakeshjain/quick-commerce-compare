# Registry Validation (`src/qcompare/registry/validation.py`)

## Purpose
Provider file validation with actionable error messages. Validates YAML syntax, Pydantic schema, file size, and duplicate IDs.

## Main Functions

### `validate_provider_file(file_path) -> ValidationResult`
Validate a single provider file.

**Returns:** `ValidationResult`

**Validation Steps:**
1. File exists
2. File size <= 512KB (524288 bytes)
3. Valid YAML syntax
4. Non-empty content
5. Pydantic schema validation (`ProviderFile`)

**ValidationResult:**
```python
@dataclass
class ValidationResult:
    valid: bool
    provider: ProviderFile | None = None
    errors: list[ApplyError] = []

    @property
    def error_messages(self) -> list[str]:
        return [e.message for e in self.errors]
```

### `validate_provider_files(bundled_dir, user_dir) -> tuple[dict, list]`
Validate all provider files from both directories.

**Returns:** (valid_providers_dict, errors_list)

**Flow:**
1. Collect files from bundled dir (lower priority)
2. Collect files from user dir (higher priority)
3. Skip `.disabled.*` files
4. Validate each file
5. Handle duplicates: user dir wins over bundled
6. Return valid providers and collected errors

### `validate_and_load_provider(file_path) -> ProviderFile`
Validate and load single file, raising `QCompareError` on failure.

**Used by:** CLI `providers validate` command.

## Error Types

| Error Code | Scenario |
|------------|----------|
| `PROVIDER_FILE_NOT_FOUND` | File doesn't exist |
| `PROVIDER_FILE_TOO_LARGE` | File > 512KB |
| `PROVIDER_FILE_INVALID` | YAML syntax error or empty file |
| `PROVIDER_SCHEMA_VALIDATION_FAILED` | Pydantic validation error |
| `PROVIDER_DUPLICATE_ID` | Same ID in same directory |

## Error Details

Structured errors include:
- `file`: File path
- `field`: Field name (for schema errors)
- `expected`: Expected format
- `got`: Actual value/error

## Duplicate Resolution

```
Same ID in bundled + user -> User wins (no error)
Same ID in bundled + bundled -> Error (PROVIDER_DUPLICATE_ID)
Same ID in user + user -> Error (PROVIDER_DUPLICATE_ID)
```

## Testing

Unit tests: `tests/unit/test_validation.py`

Covers:
- Valid provider passes
- File not found
- File too large
- Invalid YAML
- Empty file
- Missing required fields
- Rate limit too low
- Empty capabilities
- Invalid transport
- Invalid currency
- User precedence over bundled
- Duplicate in same directory reported
- Disabled files skipped
- Invalid files collected as errors (don't stop processing)

## Gotchas

1. **Disabled files skipped silently**: Not validated, not loaded
2. **All errors collected**: Invalid files don't stop processing of valid ones
3. **File size checked first**: Before YAML parsing
4. **Pydantic errors converted**: Field paths joined with " -> " for readability