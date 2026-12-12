# ADR-005: No Checkout/Payment Code Paths

## Status
Accepted

## Date
2026-12-10

## Context
The tool fills carts but must not place orders or process payments. This is a constitutional requirement (Constitution III) and a safety boundary.

## Decision
Zero code paths for order placement, checkout, or payment:
- `apply_plan()` only adds items to carts via `cart_set`
- No `checkout`, `place_order`, `pay`, or similar methods
- User manually completes checkout in provider app
- MCP tools only expose `apply_plan`, not order placement

## Consequences

### Positive
- **Safety**: No accidental purchases, no financial liability
- **User control**: User reviews cart before paying
- **Compliance**: Avoids payment regulations, PCI DSS scope
- **Simplicity**: No payment integration complexity

### Negative
- **Manual step**: User must open each app to checkout
- **Cart expiry**: Carts may expire if user delays
- **No automation**: Can't fully automate purchase flow

## Implementation
- `src/qcompare/apply.py` - Only `set_cart` calls
- `src/qcompare/interfaces/mcp_server.py` - No checkout tools
- Constitution enforcement: code review checks

## Related
- Constitution III: "No checkout/payment code paths"