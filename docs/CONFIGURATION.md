# Configuration Reference

## Configuration Files

| File | Path | Purpose |
|------|------|---------|
| User Config | `~/.config/qcompare/config.yaml` | Locations, preferences |
| Product Equivalences | `~/.config/qcompare/matches.yaml` | Cross-provider product mappings |
| Provider Files (bundled) | `providers/*.yaml` | Example/provider configurations |
| Provider Files (user) | `~/.config/qcompare/providers/*.yaml` | User custom providers |
| Plan Storage | `~/.config/qcompare/state/plans/*.json` | Approved plans |
| Secrets | `~/.config/qcompare/state/secrets/*` | API keys, OAuth tokens |
| Browser Profiles | `~/.config/qcompare/browser_profiles/*` | Playwright persistent contexts |

## User Config: `config.yaml`

```yaml
locations:
  - name: string           # Required: Location identifier (e.g., "home", "office")
    pincode: string        # Required: 6-digit Indian pincode (regex: ^[1-9][0-9]{5}$)
    address: string        # Optional: Full delivery address
    provider_addresses:    # Optional: Per-provider address overrides
      provider_id: string
    is_default: boolean    # Optional: Default location (default: false)

preferences:
  split_savings_threshold: float   # Minimum savings % to recommend split plan (default: 10.0)
  max_providers_per_basket: int    # Max providers in split plan (default: 3, range: 1-10)
  brand_strictness:                # Per-item brand strictness
    item_name: boolean
  default_location: string         # Default location name
  currency: string                 # Currency code (default: "INR", values: "INR"|"USD")
```

### Example `config.yaml`
```yaml
locations:
  - name: home
    pincode: "110001"
    address: "123 Main St, Delhi"
    provider_addresses:
      blinkit: "A-123, Sector 1, Noida"
    is_default: true
  - name: office
    pincode: "400001"
    address: "Office Building, Mumbai"
    is_default: false

preferences:
  split_savings_threshold: 15.0
  max_providers_per_basket: 2
  brand_strictness:
    milk: true
    bread: false
  default_location: home
  currency: INR
```

## Product Equivalences: `matches.yaml`

```yaml
equivalences:
  - canonical_name: string       # Required: Human-readable canonical name
    brand: string                # Optional: Brand name
    size: string                 # Optional: Size specification
    provider_products:           # Required: Map of provider_id -> product_id
      provider_id: string
```

### Example `matches.yaml`
```yaml
equivalences:
  - canonical_name: "Amul Butter 500g"
    brand: "Amul"
    size: "500g"
    provider_products:
      blinkit: "amul-butter-500g"
      zepto: "amul-butter-500g-pack"
      bigbasket: "amul-butter-500g-block"

  - canonical_name: "Brown Bread 400g"
    provider_products:
      blinkit: "modern-brown-bread-400g"
      zepto: "brown-bread-400g"
```

## Provider Files

### Location
- **Bundled**: `providers/` (in repo, low priority)
- **User**: `~/.config/qcompare/providers/` (high priority, takes precedence)

### Naming
- Enabled: `provider-id.yaml` or `provider-id.yml`
- Disabled: `provider-id.disabled.yaml` or `provider-id.disabled.yml`

### Required Fields

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Unique ID (lowercase, hyphens only, regex: `^[a-z][a-z0-9-]*[a-z0-9]$`) |
| `display_name` | string | Human-readable name |
| `transport` | enum | `http`, `mcp`, `browser`, `cli` |
| `capabilities` | array | At least one of: `serviceability`, `search`, `cart_get`, `cart_set`, `fees` |

### Optional Fields

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `allowlist` | array | `[]` | Allowed MCP tool names or HTTP endpoints |
| `rate_limit_seconds` | int | `5` | Minimum seconds between requests (≥5) |
| `serves_pincodes` | array | `[]` | Pincodes served (empty = all) |
| `currency` | enum | `INR` | `INR` or `USD` |
| `max_file_size` | int | `524288` | Max file size in bytes (512KB) |
| `request_templates` | object | `{}` | Per-capability request templates |
| `response_mappings` | object | `{}` | Field mappings from provider response |
| `cart` | object | `{mode: append}` | Cart configuration |
| `fees` | object | `{}` | Fee overrides |

### Transport-Specific Configuration

#### HTTP Transport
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
```

#### MCP Transport (stdio)
```yaml
transport: mcp
request_templates:
  mcp:
    type: stdio
    command: "npx"
    args: ["-y", "@provider/mcp-server"]
    env:
      PROVIDER_API_KEY: "{{secrets.api_key}}"
```

#### MCP Transport (remote SSE with OAuth)
```yaml
transport: mcp
request_templates:
  mcp:
    type: remote
    url: "https://api.provider.com/mcp"
    headers:
      Authorization: "Bearer {{secrets.access_token}}"
    oauth:
      client_id: "{{secrets.client_id}}"
      client_secret: "{{secrets.client_secret}}"
      authorization_url: "https://auth.provider.com/oauth/authorize"
      token_url: "https://auth.provider.com/oauth/token"
```

#### Browser Transport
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
          () => { ... return product_list; }
```

#### CLI Transport
```yaml
transport: cli
request_templates:
  search:
    command: "provider-cli search --query '{{item.name}}' --pincode '{{location.pincode}}' --format json"
    timeout: 30
    parse_json: true
```

### Variable Substitution

Available variables in templates:
| Variable | Description |
|----------|-------------|
| `{{item.name}}` | Item display name |
| `{{item.brand}}` | Item brand |
| `{{item.size}}` | Item size |
| `{{item.product_id}}` | Matched product ID |
| `{{item.quantity}}` | Item quantity |
| `{{location.pincode}}` | Delivery pincode |
| `{{location.address}}` | Full delivery address |
| `{{secrets.key}}` | Secret from `~/.config/qcompare/state/secrets/key` |

### Response Mappings

Map provider response fields using JSONPath (HTTP/MCP/CLI) or direct keys (MCP/Browser):
```yaml
response_mappings:
  product_id: "$.id"
  product_name: "$.name"
  brand: "$.brand"
  price: "$.price"
  size: "$.size"
  availability: "$.in_stock"
  image_url: "$.image"
```

### Cart Configuration
```yaml
cart:
  mode: append  # or "replace"
```
- `append`: Add items to existing cart
- `replace`: Clear cart, then add plan items (displaced items reported)

### Fee Overrides
```yaml
fees:
  delivery:
    type: flat
    amount: 20
  handling:
    type: flat
    amount: 5
  small_cart_fee:
    type: flat
    amount: 15
    threshold: 200
  free_delivery_threshold: 499
  minimum_order_value: 199
  currency: INR
```

### Complete Example: `providers/fake.yaml`
```yaml
id: "fake"
display_name: "Fake Provider (Test)"
transport: http
capabilities:
  - serviceability
  - search
  - cart_get
  - cart_set
  - fees
allowlist: []
rate_limit_seconds: 5
serves_pincodes: ["110001", "400001", "560001"]
currency: INR
max_file_size: 524288

request_templates:
  serviceability:
    method: GET
    url: "https://fake.example.com/serviceability?pincode={{location.pincode}}"
    headers:
      Accept: "application/json"
    jsonpath: "$.serviceable"
  search:
    method: GET
    url: "https://fake.example.com/search?q={{item.name}}&pincode={{location.pincode}}"
    headers:
      Accept: "application/json"
    jsonpath: "$.products[*]"
  cart_get:
    method: GET
    url: "https://fake.example.com/cart"
    headers:
      Accept: "application/json"
  cart_set:
    method: POST
    url: "https://fake.example.com/cart/items"
    headers:
      Content-Type: "application/json"
    json_body:
      product_id: "{{item.product_id}}"
      quantity: "{{item.quantity}}"
  fees:
    method: POST
    url: "https://fake.example.com/cart/fees"
    headers:
      Content-Type: "application/json"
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
    amount: 20
  handling:
    type: flat
    amount: 5
  small_cart_fee:
    type: flat
    amount: 15
    threshold: 200
  free_delivery_threshold: 499
  minimum_order_value: 199
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `QCOMPARE_CONFIG_DIR` | `~/.config/qcompare` | Override config directory |
| `QCOMPARE_LOG_LEVEL` | `INFO` | Log level (DEBUG, INFO, WARNING, ERROR) |
| `QCOMPARE_VERBOSE` | `false` | Enable verbose output (equivalent to DEBUG) |
| `PLAYWRIGHT_BROWSERS_PATH` | System default | Override Playwright browser path |

## CLI Flags Reference

### Global Flags
| Flag | Description |
|------|-------------|
| `--json` | Output as JSON (all commands) |
| `--verbose` | Enable verbose logging |
| `--help` | Show help |

### `compare` Command
| Flag | Short | Type | Default | Description |
|------|-------|------|---------|-------------|
| `--item` | `-i` | list[str] | `[]` | Grocery item (format: "name [brand] [size] [qty]") |
| `--location` | `-l` | str | default | Location name |
| `--brand` | `-b` | list[str] | `[]` | Brand filter per item |
| `--size` | `-s` | list[str] | `[]` | Size filter per item |
| `--quantity` | `-q` | list[int] | `[]` | Quantity per item |
| `--provider` | `-p` | list[str] | `[]` | Limit to specific providers |

### `plan` Command
| Flag | Short | Type | Default | Description |
|------|-------|------|---------|-------------|
| `--item` | `-i` | list[str] | `[]` | Grocery item |
| `--location` | `-l` | str | default | Location name |
| `--brand` | `-b` | list[str] | `[]` | Brand filter |
| `--size` | `-s` | list[str] | `[]` | Size filter |
| `--quantity` | `-q` | list[int] | `[]` | Quantity |
| `--provider` | `-p` | list[str] | `[]` | Limit providers |
| `--threshold` | `-t` | float | `10.0` | Savings threshold % for split recommendation |
| `--max-providers` | | int | `3` | Max providers in split plan |
| `--approve` | `-a` | bool | `false` | Approve recommended plan |

### `apply` Command
| Flag | Short | Type | Default | Description |
|------|-------|------|---------|-------------|
| `plan_id` | | str | required | Plan ID to apply |
| `--approve` | `-a` | bool | `false` | Approve plan before applying |
| `--location` | `-l` | str | plan's | Override location |

### `locations` Commands
| Command | Args/Flags | Description |
|---------|------------|-------------|
| `list` | `--json` | List all locations |
| `add` | `name pincode [--address] [--default] [--provider-address]` | Add location |
| `remove` | `name` | Remove location |
| `default` | `name` | Set default location |

### `preferences` Commands
| Command | Flags | Description |
|---------|-------|-------------|
| `show` | `--json` | Show current preferences |
| `set` | `--split-threshold` `--max-providers` `--default-location` `--currency` | Update preferences |

### `matches` Commands
| Command | Args/Flags | Description |
|---------|------------|-------------|
| `list` | `--json` | List equivalences |
| `add` | `canonical_name provider_mapping... [--brand] [--size]` | Add equivalence |
| `remove` | `canonical_name` | Remove equivalence |

### `providers` Commands
| Command | Args/Flags | Description |
|---------|------------|-------------|
| `list` | `--json` | List all providers |
| `validate` | `file_path [--json]` | Validate provider file |
| `test` | `provider_id [--json]` | Test provider live |
| `scaffold` | `provider_id display_name [--transport] [--output] [--json]` | Generate template |

### `plans` Commands
| Command | Args/Flags | Description |
|---------|------------|-------------|
| `list` | `--json` | List approved plans |
| `show` | `plan_id [--json]` | Show plan details |
| `cleanup` | `--days` | Remove old plans |

## File Permissions

All config files and secrets should have restrictive permissions:
```bash
chmod 700 ~/.config/qcompare
chmod 700 ~/.config/qcompare/state
chmod 700 ~/.config/qcompare/state/plans
chmod 600 ~/.config/qcompare/config.yaml
chmod 600 ~/.config/qcompare/matches.yaml
chmod 600 ~/.config/qcompare/state/secrets/*
chmod 600 ~/.config/qcompare/state/plans/*.json
```

The application sets these automatically on write.