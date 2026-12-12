# CLI Driver (`src/qcompare/drivers/cli.py`)

## Purpose
CLI transport driver for providers with command-line tools. Executes provider commands via subprocess with variable substitution and JSON parsing.

## Main Class: `CLITransportDriver`

### Constructor
```python
def __init__(self, provider: Provider)
```
Builds CLI templates from `provider.request_templates`.

### Data Class: `CLITemplate`
```python
command: str              # Command template with {{variables}}
timeout: int = 30
env: dict[str, str] = None
parse_json: bool = True   # Whether to parse stdout as JSON
```

### Methods

#### `_build_templates(provider) -> dict[str, CLITemplate]`
Parse templates from provider config.

#### `_substitute(template, variables) -> str`
Variable substitution: `{{variable}}` -> value.

#### `_rate_limit()`
Enforce per-provider rate limit (async lock + `provider.rate_limit_seconds`).

#### `_execute(template_name, variables) -> dict`
Execute CLI command from template.

**Flow:**
1. Get template by name
2. Check allowlist
3. Rate limit
4. Substitute variables in command
5. Merge env with template.env
6. Run via `asyncio.create_subprocess_shell()`
7. Wait with timeout
8. Check return code
9. Parse stdout as JSON if `parse_json=True`
10. Return result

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
async def create_cli_driver(provider: Provider) -> CLITransportDriver
```

## Provider Configuration

```yaml
transport: cli
request_templates:
  search:
    command: "provider-cli search --query '{{item.name}}' --pincode '{{location.pincode}}' --format json"
    timeout: 30
    parse_json: true
    env:
      PROVIDER_API_KEY: "{{secrets.api_key}}"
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
```

## Variables Available

- `{{item.name}}`, `{{item.brand}}`, `{{item.size}}`, `{{item.product_id}}`, `{{item.quantity}}`
- `{{location.pincode}}`, `{{location.address}}`
- `{{items}}` - JSON string of items array
- `{{mode}}` - "append" or "replace"

## Error Handling

| Error | Exception |
|-------|-----------|
| Non-zero exit | `ApplyError(TRANSPORT_CLI_ERROR)` |
| Timeout | `ApplyError(TRANSPORT_CLI_ERROR)` |
| JSON parse fail | Returns `{"raw_output": output}` |
| Template not found | `ValueError` |
| Allowlist violation | `PermissionError` |

## Allowlist

If `provider.allowlist` set, template name must be in list.

## Testing

No dedicated test fixtures (requires provider CLI).

## Gotchas

1. **Shell execution**: Uses `create_subprocess_shell()` - commands run via shell
2. **JSON parsing**: Set `parse_json: false` for non-JSON output
3. **Environment**: Template env merged with process env
4. **Timeout**: Per-command timeout (default 30s)
5. **Variable escaping**: Variables substituted directly into shell command - be careful with special characters