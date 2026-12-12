# MCP Server (`src/qcompare/interfaces/mcp_server.py`)

## Purpose
MCP (Model Context Protocol) stdio server exposing all qcompare functionality as tools for AI agents.

## Server Setup

```python
server = Server(
    "qcompare",
    on_list_tools=_list_tools,
    on_call_tool=_call_tool,
)
```

## Tools

### `list_providers`
List all configured providers with capabilities and status.

**Input:** `{}`

**Output:** Array of provider objects with id, display_name, status, transport, capabilities, operations, serves_pincodes, rate_limit_seconds.

### `check_serviceability`
Check if providers serve a given pincode.

**Input:**
```json
{"pincode": "110001"}
```

**Output:** Array of {provider_id, provider_name, serviceable, pincode}

### `search`
Search for products across providers.

**Input:**
```json
{
  "query": "milk",
  "pincode": "110001",
  "provider_ids": ["fake"]  // optional
}
```

**Output:** Array of product matches with provider info, product_id, name, unit_price, normalized_unit, confidence, needs_review.

### `compare`
Compare prices for a grocery list across providers.

**Input:**
```json
{
  "items": [
    {"name": "Milk", "brand": "Amul", "size": "1L", "quantity": 1}
  ],
  "location": "home",  // optional
  "provider_ids": ["fake"]  // optional
}
```

**Output:** Array of baskets with provider info, serviceable flag, items (PriceQuote), fees.

### `get_plan`
Generate shopping plans from comparison.

**Input:**
```json
{
  "items": [...],
  "location": "home",
  "provider_ids": ["fake"],
  "threshold": 10.0,
  "max_providers": 3
}
```

**Output:** Array of plans with variant, baskets, totals, recommendation.

### `apply_plan`
Apply an approved plan to provider carts.

**Input:**
```json
{
  "plan_id": "abc12345",
  "location": "home",  // optional
  "approve": false
}
```

**Output:** Dict of provider_id -> {success, items_added, items_failed, price_drift_records, error}

### `get_carts`
Read current cart state from all providers.

**Input:**
```json
{"provider_ids": ["fake"]}  // optional
```

**Output:** Dict of provider_id -> cart data or error.

### `validate_provider`
Validate a provider file.

**Input:**
```json
{"file_path": "providers/my-provider.yaml"}
```

**Output:** Validated provider schema or error.

### `test_provider`
Test a provider's capabilities against live service.

**Input:**
```json
{"provider_id": "fake"}
```

**Output:** Results for each capability (serviceability, search, cart_get, fees) or error.

## Helper Functions

### `_parse_items(items_data) -> list[GroceryItem]`
Parse items from MCP tool input.

### `_get_location(location_name) -> Location`
Get location by name or default.

### `_handle_error(e) -> CallToolResult`
Convert exception to MCP error result.

## Running the Server

```bash
qcompare-mcp-server
```

Or directly:
```python
from qcompare.interfaces.mcp_server import run_server
import asyncio
asyncio.run(run_server())
```

## MCP Client Configuration

For Claude Desktop (`claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "qcompare": {
      "command": "qcompare-mcp-server"
    }
  }
}
```

## Error Handling

All tools return `CallToolResult` with:
- `content`: List of `TextContent` (JSON string)
- `isError`: Boolean

Errors include structured `ApplyError` with error_code, message, remediation.

## Testing

Integration tests: `tests/integration/test_apply.py` includes MCP tool tests.

## Gotchas

1. **Stdio only**: Current implementation only supports stdio transport
2. **Async tools**: All tool handlers are async
3. **JSON serialization**: Uses `default=str` for datetime serialization
4. **Location resolution**: Uses default location if not specified
5. **Provider filtering**: Optional provider_ids parameter limits scope