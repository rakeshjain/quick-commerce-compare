# MCP Driver (`src/qcompare/drivers/mcp.py`)

## Purpose
MCP (Model Context Protocol) transport driver for providers exposing MCP servers. Supports stdio and remote SSE connections with OAuth 2.1 + PKCE.

## Main Class: `MCPTransportDriver`

### Constructor
```python
def __init__(self, provider: Provider)
```
Builds connection config from `provider.request_templates.mcp`.

### Data Class: `MCPConnectionConfig`
```python
transport: TransportType = MCP
command: str | None = None      # stdio: command to run server
args: list[str] = None          # stdio: command arguments
env: dict[str, str] = None      # stdio: environment variables
url: str | None = None          # remote: SSE endpoint URL
headers: dict[str, str] = None  # remote: HTTP headers
oauth_config: dict = None       # OAuth 2.1 + PKCE config
```

### Methods

#### `connect()`
Establish connection to MCP server.

**Stdio:**
```python
params = StdioServerParameters(command, args, env)
stdio_context = stdio_client(params)
read, write = await stdio_context.__aenter__()
session = ClientSession(read, write)
await session.__aenter__()
await session.initialize()
```

**Remote SSE:**
```python
headers = config.headers
if oauth_config:
    token = await _get_oauth_token()
    headers["Authorization"] = f"Bearer {token}"
sse_context = sse_client(url, headers=headers)
read, write = await sse_context.__aenter__()
session = ClientSession(read, write)
await session.__aenter__()
await session.initialize()
```

#### `disconnect()`
Close connection gracefully.

#### `_get_oauth_token() -> str`
Get OAuth 2.1 + PKCE access token.

**Current Implementation:** Simplified - checks cached token, raises `NotImplementedError` for PKCE flow.

**Token Cache:** `~/.config/qcompare/state/{provider_id}_token.json`

#### `_rate_limit()`
Enforce per-provider rate limit (same as HTTP driver).

#### `call_tool(tool_name, arguments) -> CallToolResult`
Call MCP tool with allowlist check and rate limiting.

#### Capability Methods

```python
async def search_products(query, pincode, address=None) -> list[dict]
async def check_serviceability(pincode, address=None) -> dict
async def get_cart() -> dict
async def set_cart(items, mode="append") -> dict
async def get_fees(cart_items, pincode) -> dict
```

**Tool Names:** `search`, `check_serviceability`, `cart_get`, `cart_set`, `get_fees`

### Result Parsing

All tool results expected as `CallToolResult` with `TextContent` containing JSON:
```python
def _parse_search_result(result) -> list[dict]:
    for content in result.content:
        if isinstance(content, TextContent):
            return json.loads(content.text)
    return []
```

Similar parsers for serviceability, cart, fees.

### Factory

```python
async def create_mcp_driver(provider: Provider) -> MCPTransportDriver
```
Creates driver and calls `connect()`.

## Provider Configuration

### Stdio MCP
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

### Remote MCP with OAuth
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

## Allowlist

If `provider.allowlist` set, only listed tool names can be called.

## Rate Limiting

Same as HTTP driver: per-driver async lock with `provider.rate_limit_seconds`.

## OAuth 2.1 + PKCE (Not Fully Implemented)

Current state:
- Token caching implemented
- PKCE flow raises `NotImplementedError`
- Expected flow: check cache -> refresh token -> PKCE authorization code flow

## Testing

No dedicated test fixtures for MCP driver (requires live MCP server).

## Gotchas

1. **Connection lifecycle**: Must use async context manager (`async with driver:`)
2. **Stdio vs Remote**: Mutually exclusive - config must have either command or url
3. **OAuth not implemented**: Full PKCE flow needs implementation
4. **Tool result parsing**: Assumes JSON in TextContent; fragile if provider returns other formats
5. **Allowlist**: Tool names must match exactly (e.g., "search", not "search_products")