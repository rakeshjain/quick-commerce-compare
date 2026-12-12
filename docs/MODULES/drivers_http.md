# HTTP Driver (`src/qcompare/drivers/http.py`)

## Purpose
Generic HTTP/REST transport driver for providers with HTTP APIs. Uses httpx with JSONPath extraction, variable substitution, and rate limiting.

## Main Class: `HTTPTransportDriver`

### Constructor
```python
def __init__(self, provider: Provider)
```
Builds request templates from `provider.request_templates`.

### Data Class: `HTTPRequestTemplate`
```python
method: str = "GET"
url: str = ""
headers: dict[str, str] = None
params: dict[str, str] = None
json_body: dict[str, Any] = None
jsonpath: str | None = None  # JSONPath to extract from response
```

### Methods

#### `__aenter__() / __aexit__()`
Async context manager for httpx client lifecycle.

#### `_rate_limit()`
Enforce per-provider rate limit using async lock and `provider.rate_limit_seconds`.

#### `_substitute(template, variables) -> str`
Variable substitution in template strings: `{{variable}}` -> value.

#### `_substitute_dict(d, variables) -> dict`
Recursive variable substitution in dictionaries.

#### `_request(template_name, variables) -> dict`
Execute HTTP request from template.

**Flow:**
1. Get template by name
2. Check allowlist
3. Rate limit
4. Substitute variables in url, headers, params, json_body
5. Execute request with httpx
6. Raise on HTTP error
7. Apply JSONPath extraction if specified
8. Return parsed response

#### Capability Methods

```python
async def search_products(query, pincode, address=None) -> list[dict]
async def check_serviceability(pincode, address=None) -> dict
async def get_cart() -> dict
async def set_cart(items, mode="append") -> dict
async def get_fees(cart_items, pincode) -> dict
```

**Variables Available:**
- `{{item.name}}`, `{{item.brand}}`, `{{item.size}}`, `{{item.product_id}}`, `{{item.quantity}}`
- `{{location.pincode}}`, `{{location.address}}`

### Factory

```python
async def create_http_driver(provider: Provider) -> HTTPTransportDriver
```

## Template Configuration

### Search Template
```yaml
search:
  method: GET
  url: "https://api.provider.com/search?q={{item.name}}&pincode={{location.pincode}}"
  headers:
    Accept: "application/json"
    Authorization: "Bearer {{secrets.api_key}}"
  jsonpath: "$.products[*]"
```

### Serviceability Template
```yaml
serviceability:
  method: GET
  url: "https://api.provider.com/serviceability?pincode={{location.pincode}}"
  jsonpath: "$.serviceable"
```

### Cart Get Template
```yaml
cart_get:
  method: GET
  url: "https://api.provider.com/cart"
  headers:
    Authorization: "Bearer {{secrets.api_key}}"
```

### Cart Set Template
```yaml
cart_set:
  method: POST
  url: "https://api.provider.com/cart/items"
  headers:
    Content-Type: "application/json"
    Authorization: "Bearer {{secrets.api_key}}"
  json_body:
    product_id: "{{item.product_id}}"
    quantity: "{{item.quantity}}"
```

### Fees Template
```yaml
fees:
  method: POST
  url: "https://api.provider.com/cart/fees"
  headers:
    Content-Type: "application/json"
    Authorization: "Bearer {{secrets.api_key}}"
  json_body:
    items: "{{items}}"
    pincode: "{{location.pincode}}"
```

## Response Mappings

Provider response fields mapped via JSONPath in `response_mappings`:
```yaml
response_mappings:
  product_id: "$.id"
  product_name: "$.name"
  brand: "$.brand"
  price: "$.price"
  size: "$.size"
  availability: "$.in_stock"
```

## Error Handling

| Error | Exception |
|-------|-----------|
| HTTP 4xx/5xx | `ApplyError(TRANSPORT_HTTP_ERROR)` |
| Network error | `ApplyError(AUTH_PROVIDER_DOWN)` |
| Template not found | `ValueError` |
| Allowlist violation | `PermissionError` |
| JSONPath no match | Returns empty dict/list |

## Rate Limiting

- Per-driver async lock
- Minimum interval: `provider.rate_limit_seconds` (default 5s)
- Tracks `_last_request_time`

## Testing

Uses `TestHTTPTransportDriver` in `tests/fixtures/http_driver.py` with recorded fixtures from `tests/fixtures/recorded/`.

## Gotchas

1. **JSONPath extraction**: Only applied if `jsonpath` specified in template
2. **Variable substitution**: Recursive in headers, params, json_body
3. **Secrets**: Referenced as `{{secrets.key}}` - must exist in `~/.config/qcompare/state/secrets/key`
4. **Allowlist**: If `provider.allowlist` set, template name must be in list
5. **Timeout**: Fixed 30s httpx timeout