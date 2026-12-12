# Registry Schema (`src/qcompare/registry/schema.py`)

## Purpose
Pydantic v2 models for provider file validation and JSON Schema generation.

## Models

### `ProviderRequestTemplate`
Request template for provider operations.
```python
method: str = "POST"
url: str
headers: dict[str, str] = {}
body: str | None = None      # Template string with {{variables}}
jsonpath: str | None = None  # JSONPath to extract from response
```

### `ProviderResponseMapping`
Mapping from provider response to internal model (JSONPath).
```python
product_id: str              # Required
product_name: str            # Required
brand: str | None = None
price: str                   # Required
size: str | None = None
availability: str | None = None
image_url: str = ""
```

### `ProviderCartConfig`
Cart configuration.
```python
mode: CartMode = APPEND
add_endpoint: str | None = None
get_endpoint: str | None = None
clear_endpoint: str | None = None
item_template: str | None = None
```

### `ProviderFeeConfig`
Fee configuration overrides.
```python
delivery: dict[str, Any] = {}
handling: dict[str, Any] = {}
small_cart_fee: dict[str, Any] = {}
free_delivery_threshold: float | None = None
minimum_order_value: float | None = None
currency: Currency = INR
```

### `ProviderFile` (Root Model)
Complete provider file schema for YAML validation.
```python
id: str                      # Pattern: ^[a-z][a-z0-9-]*[a-z0-9]$
display_name: str            # 1-100 chars
transport: TransportType
capabilities: list[Capability]  # Min 1 required
allowlist: list[str] = []
request_templates: dict[str, dict] = {}
response_mappings: ProviderResponseMapping | None = None
cart: ProviderCartConfig | None = None
fees: ProviderFeeConfig | None = None
rate_limit_seconds: int = 5  # >= 5
serves_pincodes: list[str] = []  # Validated as 6-digit pincodes
currency: Currency = INR
max_file_size: int = 524288  # 512KB
```

**Validators:**
- `capabilities`: Must not be empty
- `serves_pincodes`: Each must be 6 digits starting with 1-9

**Method:**
- `to_provider_model(file_path) -> Provider`: Convert to internal model with status from file path

### `ProviderModel`
Internal provider model with runtime fields.
```python
id: str
display_name: str
transport: TransportType
capabilities: list[Capability]
allowlist: list[str]
request_templates: dict[str, Any]
response_mappings: dict[str, Any]
cart_mode: CartMode
rate_limit_seconds: int
serves_pincodes: list[str]
currency: Currency
fee_overrides: dict[str, Any]
max_file_size: int
file_path: str | None = None
status: str = "enabled"
```

## Functions

### `generate_json_schema() -> dict`
Generate JSON Schema for provider files (for IDE support, external validation).

### `write_schema_file(output_path)`
Write JSON Schema to file.

## JSON Schema Output

The generated schema can be used for:
- VS Code YAML validation with `yaml-language-server`
- External validation tools
- Documentation generation

## Validation Rules Summary

| Field | Rule |
|-------|------|
| `id` | Lowercase, hyphens only, starts/ends with alphanumeric |
| `display_name` | 1-100 characters |
| `transport` | One of: mcp, http, browser, cli |
| `capabilities` | Non-empty, subset of: serviceability, search, cart_get, cart_set, fees |
| `rate_limit_seconds` | Integer >= 5 |
| `serves_pincodes` | Each: 6 digits, first digit 1-9 |
| `currency` | INR or USD |
| `max_file_size` | Integer (default 524288) |

## Usage

```python
from qcompare.registry.schema import generate_json_schema, write_schema_file

# Get schema dict
schema = generate_json_schema()

# Write to file for IDE integration
write_schema_file("provider-schema.json")
```