"""Provider file templates for qcompare.

Contains embedded templates for scaffolding new provider files.
"""

from string import Template

# Base template for all transport types
BASE_TEMPLATE = """# Provider template for qcompare
# Fill in all required fields and save as <provider_id>.yaml

id: "${provider_id}"          # Required: lowercase, hyphens only
display_name: "${display_name}"  # Required: human-readable name
transport: ${transport}        # Required: mcp, http, browser, or cli
capabilities:               # Required: at least one
  - search
  - serviceability
  # - cart_get
  # - cart_set
  # - fees
allowlist: []               # Optional: allowed tool names/endpoints
rate_limit_seconds: 5       # Required: minimum 5 seconds
serves_pincodes: []         # Optional: empty = all pincodes
currency: INR               # Optional: INR or USD
max_file_size: 524288       # Optional: 512KB default

# Transport-specific configuration
request_templates:
  # Example for HTTP transport:
  # search:
  #   method: GET
  #   url: "https://api.provider.com/search?q={{item.name}}&pincode={{location.pincode}}"
  #   headers:
  #     Authorization: "Bearer {{secrets.api_key}}"
  #   jsonpath: "$.products[*]"
  # serviceability:
  #   method: GET
  #   url: "https://api.provider.com/serviceability?pincode={{location.pincode}}"
  # cart_get:
  #   method: GET
  #   url: "https://api.provider.com/cart"
  # cart_set:
  #   method: POST
  #   url: "https://api.provider.com/cart/items"
  #   json_body:
  #     product_id: "{{item.product_id}}"
  #     quantity: "{{item.quantity}}"
  # fees:
  #   method: POST
  #   url: "https://api.provider.com/cart/fees"
  #   json_body:
  #     items: "{{items}}"
  #     pincode: "{{location.pincode}}"

# Response mappings (JSONPath expressions)
response_mappings:
  product_id: "$.id"
  product_name: "$.name"
  brand: "$.brand"
  price: "$.price"
  size: "$.size"
  availability: "$.in_stock"

# Cart configuration
cart:
  mode: append              # append or replace
  # add_endpoint: "/cart/items"
  # get_endpoint: "/cart"
  # item_template: '{{item}}'

# Fee overrides (optional)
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
"""


# HTTP-specific template
HTTP_TEMPLATE = """# Provider template for qcompare (HTTP transport)
# Fill in all required fields and save as <provider_id>.yaml

id: "${provider_id}"          # Required: lowercase, hyphens only
display_name: "${display_name}"  # Required: human-readable name
transport: http               # Required: http
capabilities:               # Required: at least one
  - search
  - serviceability
  # - cart_get
  # - cart_set
  # - fees
allowlist: []               # Optional: allowed tool names/endpoints
rate_limit_seconds: 5       # Required: minimum 5 seconds
serves_pincodes: []         # Optional: empty = all pincodes
currency: INR               # Optional: INR or USD
max_file_size: 524288       # Optional: 512KB default

# HTTP-specific request templates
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
    headers:
      Authorization: "Bearer {{secrets.api_key}}"
  cart_set:
    method: POST
    url: "https://api.provider.com/cart/items"
    headers:
      Content-Type: "application/json"
      Authorization: "Bearer {{secrets.api_key}}"
    json_body:
      product_id: "{{item.product_id}}"
      quantity: "{{item.quantity}}"
  fees:
    method: POST
    url: "https://api.provider.com/cart/fees"
    headers:
      Content-Type: "application/json"
      Authorization: "Bearer {{secrets.api_key}}"
    json_body:
      items: "{{items}}"
      pincode: "{{location.pincode}}"

# Response mappings (JSONPath expressions)
response_mappings:
  product_id: "$.id"
  product_name: "$.name"
  brand: "$.brand"
  price: "$.price"
  size: "$.size"
  availability: "$.in_stock"

# Cart configuration
cart:
  mode: append              # append or replace

# Fee overrides (optional)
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
"""


# MCP-specific template
MCP_TEMPLATE = """# Provider template for qcompare (MCP transport)
# Fill in all required fields and save as <provider_id>.yaml

id: "${provider_id}"          # Required: lowercase, hyphens only
display_name: "${display_name}"  # Required: human-readable name
transport: mcp                # Required: mcp
capabilities:               # Required: at least one
  - search
  - serviceability
  # - cart_get
  # - cart_set
  # - fees
allowlist: []               # Optional: allowed tool names/endpoints
rate_limit_seconds: 5       # Required: minimum 5 seconds
serves_pincodes: []         # Optional: empty = all pincodes
currency: INR               # Optional: INR or USD
max_file_size: 524288       # Optional: 512KB default

# MCP-specific request templates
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

# Response mappings (tool output field names)
response_mappings:
  product_id: "id"
  product_name: "name"
  brand: "brand"
  price: "price"
  size: "size"
  availability: "in_stock"

# Cart configuration
cart:
  mode: append              # append or replace

# Fee overrides (optional)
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
"""


# Browser-specific template
BROWSER_TEMPLATE = """# Provider template for qcompare (Browser transport)
# Fill in all required fields and save as <provider_id>.yaml

id: "${provider_id}"          # Required: lowercase, hyphens only
display_name: "${display_name}"  # Required: human-readable name
transport: browser            # Required: browser
capabilities:               # Required: at least one
  - search
  - serviceability
  # - cart_get
  # - cart_set
  # - fees
allowlist: []               # Optional: allowed tool names/endpoints
rate_limit_seconds: 5       # Required: minimum 5 seconds
serves_pincodes: []         # Optional: empty = all pincodes
currency: INR               # Optional: INR or USD
max_file_size: 524288       # Optional: 512KB default

# Browser-specific request templates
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
  serviceability:
    type: browser
    actions:
      - action: goto
        url: "https://provider.com/serviceability?pincode={{location.pincode}}"
        wait_for: '[data-testid="serviceable"]'
      - action: evaluate
        script: |
          () => ({ serviceable: document.querySelector('[data-testid="serviceable"]')?.innerText === 'true' })
    jsonpath: "$.serviceable"
  cart_get:
    type: browser
    actions:
      - action: goto
        url: "https://provider.com/cart"
        wait_for: '[data-testid="cart-item"]'
      - action: evaluate
        script: |
          () => {
            const items = document.querySelectorAll('[data-testid="cart-item"]');
            return Array.from(items).map(item => ({
              id: item.dataset.id || '',
              name: item.querySelector('[data-testid="name"]')?.innerText || '',
              quantity: parseInt(item.querySelector('[data-testid="qty"]')?.value || '1'),
              price: item.querySelector('[data-testid="price"]')?.innerText || '',
            }));
          }
    jsonpath: "$"
  cart_set:
    type: browser
    actions:
      - action: goto
        url: "https://provider.com/cart"
        wait_for: '[data-testid="add-to-cart"]'
      - action: evaluate
        script: |
          (args) => {
            // Add items to cart via DOM interaction
            return { success: true };
          }
    jsonpath: "$.success"
  fees:
    type: browser
    actions:
      - action: goto
        url: "https://provider.com/cart"
        wait_for: '[data-testid="fee-summary"]'
      - action: evaluate
        script: |
          () => ({
            delivery: document.querySelector('[data-testid="delivery-fee"]')?.innerText || '',
            handling: document.querySelector('[data-testid="handling-fee"]')?.innerText || '',
            total: document.querySelector('[data-testid="total"]')?.innerText || '',
          })
    jsonpath: "$"

# Response mappings
response_mappings:
  product_id: "$.id"
  product_name: "$.name"
  brand: "$.brand"
  price: "$.price"
  size: "$.size"
  availability: "$.in_stock"

# Cart configuration
cart:
  mode: append              # append or replace

# Fee overrides (optional)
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
"""


# CLI-specific template
CLI_TEMPLATE = """# Provider template for qcompare (CLI transport)
# Fill in all required fields and save as <provider_id>.yaml

id: "${provider_id}"          # Required: lowercase, hyphens only
display_name: "${display_name}"  # Required: human-readable name
transport: cli                # Required: cli
capabilities:               # Required: at least one
  - search
  - serviceability
  # - cart_get
  # - cart_set
  # - fees
allowlist: []               # Optional: allowed tool names/endpoints
rate_limit_seconds: 5       # Required: minimum 5 seconds
serves_pincodes: []         # Optional: empty = all pincodes
currency: INR               # Optional: INR or USD
max_file_size: 524288       # Optional: 512KB default

# CLI-specific request templates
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

# Response mappings
response_mappings:
  product_id: "$.id"
  product_name: "$.name"
  brand: "$.brand"
  price: "$.price"
  size: "$.size"
  availability: "$.in_stock"

# Cart configuration
cart:
  mode: append              # append or replace

# Fee overrides (optional)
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
"""


# Search-only template (for partial providers)
SEARCH_ONLY_TEMPLATE = """# Search-only provider template for qcompare
# This provider only has search capability (no cart access)

id: "${provider_id}"          # Required: lowercase, hyphens only
display_name: "${display_name}"  # Required: human-readable name
transport: http               # Required: http (or mcp, browser, cli)
capabilities:               # Required: at least search
  - search
  - serviceability
  # No cart_get, cart_set, fees - search only
allowlist: []               # Optional: allowed tool names/endpoints
rate_limit_seconds: 5       # Required: minimum 5 seconds
serves_pincodes: []         # Optional: empty = all pincodes
currency: INR               # Optional: INR or USD
max_file_size: 524288       # Optional: 512KB default

# Transport-specific configuration
request_templates:
  search:
    method: GET
    url: "https://api.provider.com/search?q={{item.name}}&pincode={{location.pincode}}"
    headers:
      Accept: "application/json"
    jsonpath: "$.products[*]"
  serviceability:
    method: GET
    url: "https://api.provider.com/serviceability?pincode={{location.pincode}}"
    jsonpath: "$.serviceable"

# Response mappings (JSONPath expressions)
response_mappings:
  product_id: "$.id"
  product_name: "$.name"
  brand: "$.brand"
  price: "$.price"
  size: "$.size"
  availability: "$.in_stock"

# No cart configuration (search only)
# No fee configuration (search only)
"""


TEMPLATE_MAP = {
    "http": HTTP_TEMPLATE,
    "mcp": MCP_TEMPLATE,
    "browser": BROWSER_TEMPLATE,
    "cli": CLI_TEMPLATE,
    "search-only": SEARCH_ONLY_TEMPLATE,
}


def get_template(transport: str) -> str:
    """Get template for transport type."""
    return TEMPLATE_MAP.get(transport, BASE_TEMPLATE)


def render_template(transport: str, provider_id: str, display_name: str) -> str:
    """Render template with provider-specific values."""
    template = get_template(transport)
    return Template(template).safe_substitute(
        provider_id=provider_id,
        display_name=display_name,
        transport=transport,
    )
