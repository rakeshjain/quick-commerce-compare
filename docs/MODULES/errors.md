# Errors Module (`src/qcompare/errors.py`)

## Purpose
Structured error format for all qcompare errors. All errors output as JSON to stderr with consistent structure.

## Error Codes (`ErrorCode` Enum)

### Provider File Errors
| Code | Description |
|------|-------------|
| `PROVIDER_FILE_NOT_FOUND` | Provider file doesn't exist |
| `PROVIDER_FILE_INVALID` | YAML syntax or schema validation failed |
| `PROVIDER_FILE_TOO_LARGE` | File exceeds 512KB |
| `PROVIDER_DUPLICATE_ID` | Duplicate provider ID |
| `PROVIDER_SCHEMA_VALIDATION_FAILED` | Schema validation error |

### Provider Capability Errors
| Code | Description |
|------|-------------|
| `PROVIDER_DISABLED` | Provider is disabled |
| `PROVIDER_NOT_SERVING` | Provider doesn't serve pincode |
| `PROVIDER_MISSING_CAPABILITY` | Required capability missing |

### Authentication/Transport Errors
| Code | Description |
|------|-------------|
| `AUTH_LOGIN_EXPIRED` | Login/session expired |
| `AUTH_TOKEN_REFRESH_FAILED` | OAuth token refresh failed |
| `AUTH_PROVIDER_DOWN` | Provider unreachable |
| `AUTH_UNAUTHORIZED` | Unauthorized access |

### Transport Errors
| Code | Description |
|------|-------------|
| `TRANSPORT_MCP_CONNECTION_FAILED` | MCP connection failed |
| `TRANSPORT_HTTP_ERROR` | HTTP request failed |
| `TRANSPORT_BROWSER_ERROR` | Browser automation failed |
| `TRANSPORT_CLI_ERROR` | CLI command failed |
| `TRANSPORT_TIMEOUT` | Request timed out |

### Data/Validation Errors
| Code | Description |
|------|-------------|
| `VALIDATION_EMPTY_GROCERY_LIST` | No items provided |
| `VALIDATION_INVALID_PINCODE` | Invalid pincode format |
| `VALIDATION_INVALID_LOCATION` | Location not found |
| `VALIDATION_PLAN_NOT_FOUND` | Plan doesn't exist |
| `VALIDATION_PLAN_STALE` | Plan older than 15 minutes |
| `VALIDATION_PLAN_ALREADY_APPROVED` | Plan already approved |
| `VALIDATION_ITEM_UNAVAILABLE` | Item not available |
| `VALIDATION_PRODUCT_UNAVAILABLE` | Product ID invalid |
| `VALIDATION_MAPPING_FAILURE` | Response mapping failed |

### Apply Errors
| Code | Description |
|------|-------------|
| `APPLY_CART_REPLACED` | Cart was in replace mode, items displaced |
| `APPLY_PARTIAL_SUCCESS` | Some items added, some failed |
| `APPLY_PRICE_DRIFT` | Price changed >10% |
| `APPLY_RATE_LIMITED` | Rate limited by provider |

### Configuration Errors
| Code | Description |
|------|-------------|
| `CONFIG_NOT_FOUND` | Config file missing |
| `CONFIG_INVALID` | Config validation failed |
| `CONFIG_PERMISSION_DENIED` | Permission error |

### General Errors
| Code | Description |
|------|-------------|
| `INTERNAL_ERROR` | Unexpected error |
| `NETWORK_ERROR` | Network failure |
| `RATE_LIMIT_EXCEEDED` | Rate limit hit |

## Data Structures

### `ErrorDetail`
```python
file: str | None = None
line: int | None = None
field: str | None = None
expected: str | None = None
got: str | None = None
```

### `ApplyError`
```python
error_code: ErrorCode
message: str
remediation: str
details: ErrorDetail | None = None
provider_id: str | None = None
item_name: str | None = None
```

### `QCompareError(Exception)`
Wrapper exception containing `ApplyError`.

```python
def __init__(self, apply_error: ApplyError):
    self.apply_error = apply_error
    super().__init__(f"{apply_error.error_code.value}: {apply_error.message}")
```

## Functions

### `format_error(error: ApplyError) -> str`
Format error as JSON string for stderr output.

### `create_error(error_code, message, remediation, details=None, provider_id=None, item_name=None) -> ApplyError`
Factory function to create structured errors.

## Pre-defined Error Creators

| Function | Error Code |
|----------|------------|
| `provider_file_not_found(file_path)` | `PROVIDER_FILE_NOT_FOUND` |
| `provider_file_invalid(file_path, errors)` | `PROVIDER_FILE_INVALID` |
| `provider_duplicate_id(provider_id, locations)` | `PROVIDER_DUPLICATE_ID` |
| `empty_grocery_list()` | `VALIDATION_EMPTY_GROCERY_LIST` |
| `invalid_pincode(pincode)` | `VALIDATION_INVALID_PINCODE` |
| `plan_not_found(plan_id)` | `VALIDATION_PLAN_NOT_FOUND` |
| `plan_stale(plan_id, stale_after_minutes)` | `VALIDATION_PLAN_STALE` |
| `provider_disabled(provider_id)` | `PROVIDER_DISABLED` |
| `login_expired(provider_id)` | `AUTH_LOGIN_EXPIRED` |
| `price_drift(item_name, planned, current, drift_pct)` | `APPLY_PRICE_DRIFT` |
| `provider_down(provider_id)` | `AUTH_PROVIDER_DOWN` (returns QCompareError) |
| `rate_limited(provider_id, retry_after)` | `RATE_LIMIT_EXCEEDED` |
| `cart_replaced(provider_id, displaced_items)` | `APPLY_CART_REPLACED` |
| `partial_success(provider_id, successful, failed)` | `APPLY_PARTIAL_SUCCESS` |

## Usage

```python
from qcompare.errors import create_error, ErrorCode, QCompareError, format_error

# Create error
error = create_error(
    ErrorCode.PROVIDER_FILE_NOT_FOUND,
    "Provider file not found: providers/blinkit.yaml",
    "Check the file path exists and is readable",
    details=ErrorDetail(file="providers/blinkit.yaml"),
)

# Output to stderr
print(format_error(error), file=sys.stderr)

# Raise as exception
raise QCompareError(error)
```

## Error Output Format (JSON)

```json
{
  "error_code": "provider_file_not_found",
  "message": "Provider file not found: providers/blinkit.yaml",
  "remediation": "Check the file path exists and is readable",
  "details": {
    "file": "providers/blinkit.yaml"
  },
  "provider_id": null,
  "item_name": null
}
```

## Testing

Used throughout codebase - all CLI commands and MCP tools use this error format.