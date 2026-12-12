# ADR-002: Transport Abstraction Layer

## Status
Accepted

## Date
2026-12-10

## Context
Providers communicate via different mechanisms: REST APIs (HTTP), Model Context Protocol (MCP), browser automation (Playwright), and CLI tools. The core logic should not depend on transport details.

## Decision
Define a common async interface for all transport drivers:
```python
async def search_products(query, pincode, address=None) -> list[dict]
async def check_serviceability(pincode, address=None) -> dict
async def get_cart() -> dict
async def set_cart(items, mode="append") -> dict
async def get_fees(cart_items, pincode) -> dict
```

Factory functions create the appropriate driver:
- `create_http_driver(provider)`
- `create_mcp_driver(provider)`
- `create_browser_driver(provider)`
- `create_cli_driver(provider)`

Drivers selected at runtime based on `provider.transport`.

## Consequences

### Positive
- **Core logic transport-agnostic**: Comparison/apply work with any provider
- **Easy to add transports**: Implement interface, register in factory
- **Testable**: Mock drivers for unit tests
- **Consistent behavior**: Rate limiting, allowlist, error handling per driver

### Negative
- **Leaky abstraction**: Some capabilities transport-specific (e.g., OAuth only for MCP remote)
- **Interface evolution**: Adding capability requires updating all drivers

## Implementation
- `src/qcompare/drivers/http.py` - HTTP/REST with JSONPath
- `src/qcompare/drivers/mcp.py` - MCP stdio/SSE with OAuth
- `src/qcompare/drivers/browser.py` - Playwright automation
- `src/qcompare/drivers/cli.py` - Subprocess execution
- `_create_driver()` in `compare.py`, `apply.py`, `mcp_server.py`

## Related
- ADR-001: Declarative Providers