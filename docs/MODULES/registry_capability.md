# Registry Capability (`src/qcompare/registry/capability.py`)

## Purpose
Utility functions for checking provider capabilities.

## Functions

### `has_capability(provider, capability) -> bool`
Check if provider has specific capability.

### `get_missing_capabilities(provider, required) -> list[Capability]`
Get list of missing required capabilities.

### `can_search(provider) -> bool`
Check if provider supports product search.

### `can_check_serviceability(provider) -> bool`
Check if provider supports serviceability check.

### `can_get_cart(provider) -> bool`
Check if provider supports reading cart.

### `can_set_cart(provider) -> bool`
Check if provider supports writing to cart.

### `can_calculate_fees(provider) -> bool`
Check if provider supports fee calculation.

### `is_search_only(provider) -> bool`
Check if provider is search-only (has search but no cart_set).

### `get_supported_operations(provider) -> list[str]`
Get list of supported operations as strings.

**Returns:** List of operation names: "search", "serviceability", "cart_get", "cart_set", "fees"

### `requires_manual_add(provider) -> bool`
Check if provider requires manual cart addition (lacks cart_set capability).

**Returns:** True if provider cannot set cart (search-only or partial capability)

## Usage

```python
from qcompare.registry.capability import can_search, requires_manual_add
from qcompare.registry.loader import create_provider_loader

loader = create_provider_loader()
provider = loader.get_enabled_provider("fake")

if can_search(provider):
    print("Provider supports search")

if requires_manual_add(provider):
    print("Provider needs manual cart addition")
```

## Testing

Used by comparison orchestrator and apply engine to determine provider capabilities at runtime.