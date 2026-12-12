# Browser Driver (`src/qcompare/drivers/browser.py`)

## Purpose
Browser automation transport driver using Playwright with persistent profiles for providers requiring browser automation.

## Main Class: `BrowserTransportDriver`

### Constructor
```python
def __init__(self, provider: Provider)
```
- Creates persistent profile directory: `~/.config/qcompare/browser_profiles/{provider_id}`
- Loads browser actions from `provider.request_templates`

### Data Class: `BrowserAction`
```python
action: str              # "goto", "click", "fill", "wait", "evaluate", "screenshot"
selector: str | None = None
url: str | None = None
value: str | None = None
script: str | None = None
wait_for: str | None = None  # Selector to wait for
timeout: int = 30000
```

### Methods

#### `__aenter__() / __aexit__()`
Async context manager for Playwright lifecycle.

**Launch:**
```python
playwright = await async_playwright().start()
browser = await playwright.chromium.launch_persistent_context(
    user_data_dir=str(profile_dir),
    headless=False,  # Set True for production
    args=["--disable-blink-features=AutomationControlled"],
)
context = browser
page = await context.new_page()
```

#### `_load_actions(provider) -> dict[str, list[BrowserAction]]`
Load action sequences from provider templates with `type: browser`.

#### `_rate_limit()`
Enforce per-provider rate limit (same pattern as other drivers).

#### `_execute_actions(action_name, variables) -> Any`
Execute sequence of browser actions, then extract data.

**Extraction Methods:**
- `search` -> `_extract_search_results()`
- `cart_get` -> `_extract_cart()`
- `fees` -> `_extract_fees()`

#### `_execute_single_action(action, variables)`
Execute individual browser action with variable substitution.

**Actions:**
- `goto`: Navigate to URL, wait for networkidle
- `click`: Click selector
- `fill`: Fill input with value
- `wait`: Wait for selector or timeout
- `evaluate`: Execute JavaScript, return result
- `screenshot`: Save screenshot

#### `_substitute(template, variables) -> str`
Variable substitution in templates.

#### `_extract_search_results(variables) -> list[dict]`
Default extraction via JavaScript evaluation:
```javascript
document.querySelectorAll('[data-testid="product"], .product-item, .item')
```

#### `_extract_cart() -> dict`
Default cart extraction:
```javascript
document.querySelectorAll('[data-testid="cart-item"], .cart-item')
```

#### `_extract_fees(variables) -> dict`
Default fees extraction from page elements.

#### Capability Methods

```python
async def search_products(query, pincode, address=None) -> list[dict]
async def check_serviceability(pincode, address=None) -> dict
async def get_cart() -> dict
async def set_cart(items, mode="append") -> dict
async def get_fees(cart_items, pincode) -> dict
```

### Factory

```python
async def create_browser_driver(provider: Provider) -> BrowserTransportDriver
```

## Provider Configuration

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
```

## Persistent Profiles

- Directory: `~/.config/qcompare/browser_profiles/{provider_id}/`
- Maintains login state, cookies, localStorage across runs
- Permissions: 700 on directory

## Headless Mode

Currently `headless=False` for debugging. Production should use `headless=True`.

## Testing

No dedicated test fixtures (requires browser).

## Gotchas

1. **Profile persistence**: Login state maintained across runs; manual logout may be needed
2. **Selectors fragile**: Default selectors are generic; providers should define custom extraction
3. **Headless=False**: Visible browser window opens during execution
4. **Rate limiting**: Applied per action sequence, not per individual action
5. **Variable substitution**: Applied to selectors, URLs, values, scripts
6. **JavaScript evaluation**: Must return serializable data