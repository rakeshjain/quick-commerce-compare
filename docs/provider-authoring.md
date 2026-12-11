# Provider Authoring Guide

This guide walks you through creating a provider file for qcompare. Provider files are YAML configurations that define how qcompare communicates with a quick-commerce app.

## Quick Start

```bash
# Generate a template
qcompare providers scaffold my-provider "My Provider" --transport http --output my-provider.yaml

# Validate the provider file
qcompare providers validate my-provider.yaml

# Test against live provider
qcompare providers test my-provider
```

## Provider File Structure

### Required Fields

| Field | Description | Example |
|-------|-------------|---------|
| `id` | Unique provider ID (lowercase, hyphens only) | `blinkit`, `zepto`, `bigbasket` |
| `display_name` | Human-readable name | `"Blinkit"`, `"Zepto"` |
| `transport` | Communication method: `http`, `mcp`, `browser`, `cli` | `http` |
| `capabilities` | List of supported operations (min 1) | `["search", "serviceability", "cart_get", "cart_set", "fees"]` |

### Optional Fields

| Field | Default | Description |
|-------|---------|-------------|
| `allowlist` | `[]` | Allowed MCP tool names or HTTP endpoints |
| `rate_limit_seconds` | `5` | Minimum delay between requests (≥5) |
| `serves_pincodes` | `[]` | List of pincodes served (empty = all) |
| `currency` | `INR` | Currency code: `INR` or `USD` |
| `max_file_size` | `524288` | Max file size in bytes (512KB) |

## Transport Types

### 1. HTTP Transport

For providers with REST APIs. Most common type.

```yaml
transport: http
request_templates:
  search:
    method: GET
    url: "https://api.provider.com/search?q={{item.name}}&pincode={{location.pincode}}"
    headers:
      Accept: "application/json"
      Authorization: "Bearer {{secrets.api_key}}"
    jsonpath: "$.products[*]"
  serviceability:
    method: GET
    url: "https://api.provider.com/serviceability?pincode={{location.pincode}}"
    jsonpath: "$.serviceable"
  cart_get:
    method: GET
    url: "https://api.provider.com/cart"
  cart_set:
    method: POST
    url: "https://api.provider.com/cart/items"
    json_body:
      product_id: "{{item.product_id}}"
      quantity: "{{item.quantity}}"
  fees:
    method: POST
    url: "https://api.provider.com/cart/fees"
    json_body:
      items: "{{items}}"
      pincode: "{{location.pincode}}"

response_mappings:
  product_id: "$.id"
  product_name: "$.name"
  brand: "$.brand"
  price: "$.price"
  size: "$.size"
  availability: "$.in_stock"
```

**Variable substitution available:**
- `{{item.name}}` - Item display name
- `{{item.brand}}` - Item brand
- `{{item.size}}` - Item size
- `{{item.product_id}}` - Matched product ID
- `{{item.quantity}}` - Item quantity
- `{{location.pincode}}` - Delivery pincode
- `{{location.address}}` - Full delivery address
- `{{secrets.api_key}}` - From provider secrets (see below)

### 2. MCP Transport

For providers exposing MCP (Model Context Protocol) servers.

```yaml
transport: mcp
request_templates:
  mcp:
    type: stdio              # or "remote" for SSE
    command: "npx"
    args: ["-y", "@provider/mcp-server"]
    env:
      PROVIDER_API_KEY: "{{secrets.api_key}}"
    # For remote MCP:
    # type: remote
    # url: "https://api.provider.com/mcp"
    # headers:
    #   Authorization: "Bearer {{secrets.api_key}}"
    # oauth:
    #   client_id: "{{secrets.client_id}}"
    #   client_secret: "{{secrets.client_secret}}"
    #   authorization_url: "https://auth.provider.com/oauth/authorize"
    #   token_url: "https://auth.provider.com/oauth/token"

response_mappings:
  product_id: "id"
  product_name: "name"
  brand: "brand"
  price: "price"
  size: "size"
  availability: "in_stock"
```

### 3. Browser Transport

For providers requiring browser automation (Playwright).

```yaml
transport: browser
request_templates:
  search:
    type: browser
    actions:
      - action: goto
        url: "https://provider.com/search?q={{item.name}}&pincode={{location.pincode}}"
        wait_for: '[data-testid="product"]'
      - action: evaluate
        script: |
          () => {
            const items = document.querySelectorAll('[data-testid="product"]');
            return Array.from(items).map(item => ({
              id: item.dataset.id || '',
              name: item.querySelector('[data-testid="name"]')?.innerText || '',
              price: item.querySelector('[data-testid="price"]')?.innerText || '',
              brand: item.querySelector('[data-testid="brand"]')?.innerText || '',
              size: item.querySelector('[data-testid="size"]')?.innerText || '',
              in_stock: !item.querySelector('[data-testid="out-of-stock"]')
            }));
          }
    jsonpath: "$"
  # ... similar for serviceability, cart_get, cart_set, fees

response_mappings:
  product_id: "$.id"
  product_name: "$.name"
  brand: "$.brand"
  price: "$.price"
  size: "$.size"
  availability: "$.in_stock"
```

### 4. CLI Transport

For providers with command-line tools.

```yaml
transport: cli
request_templates:
  search:
    command: "provider-cli search --query '{{item.name}}' --pincode '{{location.pincode}}' --format json"
    timeout: 30
    parse_json: true
  serviceability:
    command: "provider-cli serviceability --pincode '{{location.pincode}}' --format json"
    timeout: 30
    parse_json: true
  cart_get:
    command: "provider-cli cart get --format json"
    timeout: 30
    parse_json: true
  cart_set:
    command: "provider-cli cart add --item '{{item.product_id}}' --quantity '{{item.quantity}}' --format json"
    timeout: 30
    parse_json: true
  fees:
    command: "provider-cli fees --items '{{items}}' --pincode '{{location.pincode}}' --format json"
    timeout: 30
    parse_json: true

response_mappings:
  product_id: "$.id"
  product_name: "$.name"
  brand: "$.brand"
  price: "$.price"
  size: "$.size"
  availability: "$.in_stock"
```

### 5. Search-Only Providers

For providers that only expose search (no cart access). These appear in comparisons with "manual add needed" flag.

```yaml
transport: http
capabilities:
  - search
  - serviceability
  # No cart_get, cart_set, fees
request_templates:
  search:
    method: GET
    url: "https://api.provider.com/search?q={{item.name}}&pincode={{location.pincode}}"
    jsonpath: "$.products[*]"
  serviceability:
    method: GET
    url: "https://api.provider.com/serviceability?pincode={{location.pincode}}"
    jsonpath: "$.serviceable"

response_mappings:
  product_id: "$.id"
  product_name: "$.name"
  brand: "$.brand"
  price: "$.price"
  size: "$.size"
  availability: "$.in_stock"
```

## Capabilities

| Capability | Required For | Description |
|------------|--------------|-------------|
| `search` | All comparisons | Product search by name/brand |
| `serviceability` | Location filtering | Check if pincode is served |
| `cart_get` | Cart reading | Read current cart contents |
| `cart_set` | Cart filling | Add items to cart |
| `fees` | Fee calculation | Get delivery/handling fees |

**Minimum:** `search` (for comparisons)
**Full cart support:** All 5 capabilities

## Secrets Management

Secrets are stored in `~/.config/qcompare/state/secrets/` with restrictive permissions (600).

Reference in templates: `{{secrets.api_key}}`, `{{secrets.client_id}}`, etc.

```bash
# Set a secret (example)
mkdir -p ~/.config/qcompare/state/secrets
echo "your-api-key-here" > ~/.config/qcompare/state/secrets/blinkit_api_key
chmod 600 ~/.config/qcompare/state/secrets/blinkit_api_key
```

## Response Mappings

Map provider response fields to internal model using JSONPath (HTTP/MCP/CLI) or direct field names (MCP/Browser).

```yaml
response_mappings:
  product_id: "$.id"           # Required
  product_name: "$.name"       # Required
  brand: "$.brand"             # Optional
  price: "$.price"             # Required
  size: "$.size"               # Required
  availability: "$.in_stock"   # Required (boolean)
```

## Cart Configuration

```yaml
cart:
  mode: append              # append (default) or replace
```

- `append`: Add items to existing cart
- `replace`: Clear cart, then add plan items (displaced items reported)

## Fee Configuration

```yaml
fees:
  delivery:
    type: flat              # flat or percentage
    amount: 20
  handling:
    type: flat
    amount: 5
  small_cart_fee:
    type: flat
    amount: 15
    threshold: 200          # Applied when subtotal < threshold
  free_delivery_threshold: 499  # Delivery free above this
  minimum_order_value: 199      # Minimum order value
```

## File Placement

| Location | Priority | Use Case |
|----------|----------|----------|
| `providers/` (repo) | Low | Bundled examples |
| `~/.config/qcompare/providers/` | High | User's custom providers |

**Conflict resolution:** User directory takes precedence over bundled for same `id`.

Disable a provider by renaming to `*.disabled.yml`.

## Validation

```bash
# Validate syntax and schema
qcompare providers validate my-provider.yaml

# Test against live provider
qcompare providers test my-provider
```

## Testing Provider Files

1. **Validate**: `qcompare providers validate providers/my-provider.yaml`
2. **Test capabilities**: `qcompare providers test my-provider`
3. **Compare**: `qcompare compare --item "Milk 1L" --provider my-provider`

## Best Practices

1. **Use rate limits**: Set `rate_limit_seconds ≥ 5` to avoid blocking
2. **Handle errors**: Provider should return proper HTTP status codes
3. **Test thoroughly**: Use `qcompare providers test` before deploying
4. **Keep secrets out**: Never commit secrets to provider files
5. **Document assumptions**: Note any API quirks in comments
6. **Version control**: Track provider file changes in git

## Example: Complete HTTP Provider

```yaml
id: "my-supermarket"
display_name: "My Supermarket"
transport: http
capabilities:
  - search
  - serviceability
  - cart_get
  - cart_set
  - fees
allowlist: []
rate_limit_seconds: 5
serves_pincodes: ["110001", "110002", "400001", "400002"]
currency: INR
max_file_size: 524288

request_templates:
  search:
    method: GET
    url: "https://api.mysupermarket.com/v1/search?q={{item.name}}&pincode={{location.pincode}}"
    headers:
      Accept: "application/json"
      Authorization: "Bearer {{secrets.api_key}}"
    jsonpath: "$.data.products[*]"
  serviceability:
    method: GET
    url: "https://api.mysupermarket.com/v1/serviceability?pincode={{location.pincode}}"
    jsonpath: "$.serviceable"
  cart_get:
    method: GET
    url: "https://api.mysupermarket.com/v1/cart"
    headers:
      Authorization: "Bearer {{secrets.api_key}}"
  cart_set:
    method: POST
    url: "https://api.mysupermarket.com/v1/cart/items"
    headers:
      Content-Type: "application/json"
      Authorization: "Bearer {{secrets.api_key}}"
    json_body:
      product_id: "{{item.product_id}}"
      quantity: "{{item.quantity}}"
  fees:
    method: POST
    url: "https://api.mysupermarket.com/v1/cart/fees"
    headers:
      Content-Type: "application/json"
      Authorization: "Bearer {{secrets.api_key}}"
    json_body:
      items: "{{items}}"
      pincode: "{{location.pincode}}"

response_mappings:
  product_id: "$.id"
  product_name: "$.name"
  brand: "$.brand"
  price: "$.price"
  size: "$.size"
  availability: "$.in_stock"

cart:
  mode: append

fees:
  delivery:
    type: flat
    amount: 15
  handling:
    type: flat
    amount: 3
  small_cart_fee:
    type: flat
    amount: 10
    threshold: 200
  free_delivery_threshold: 399
  minimum_order_value: 150
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "Missing capability: search" | Add `search` to capabilities |
| "Invalid pincode" | Use 6-digit pincodes starting with 1-9 |
| "Provider file too large" | Max 512KB, remove comments if needed |
| "Rate limit exceeded" | Increase `rate_limit_seconds` |
| "JSONPath not found" | Verify response structure matches mapping |
| "Secrets not found" | Create secret file in `~/.config/qcompare/state/secrets/` |