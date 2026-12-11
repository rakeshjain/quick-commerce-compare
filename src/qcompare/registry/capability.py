"""Capability check utility for qcompare.

Determines which capabilities a provider supports.
"""

from qcompare.core.models import Capability, Provider


def has_capability(provider: Provider, capability: Capability) -> bool:
    """Check if provider has a specific capability."""
    return capability in provider.capabilities


def get_missing_capabilities(provider: Provider, required: list[Capability]) -> list[Capability]:
    """Get list of missing required capabilities."""
    return [cap for cap in required if cap not in provider.capabilities]


def can_search(provider: Provider) -> bool:
    """Check if provider can search for products."""
    return has_capability(provider, Capability.SEARCH)


def can_check_serviceability(provider: Provider) -> bool:
    """Check if provider can check serviceability."""
    return has_capability(provider, Capability.SERVICEABILITY)


def can_get_cart(provider: Provider) -> bool:
    """Check if provider can read cart."""
    return has_capability(provider, Capability.CART_GET)


def can_set_cart(provider: Provider) -> bool:
    """Check if provider can write to cart."""
    return has_capability(provider, Capability.CART_SET)


def can_calculate_fees(provider: Provider) -> bool:
    """Check if provider can calculate fees."""
    return has_capability(provider, Capability.FEES)


def is_search_only(provider: Provider) -> bool:
    """Check if provider is search-only (has search but no cart_set)."""
    return can_search(provider) and not can_set_cart(provider)


def get_supported_operations(provider: Provider) -> list[str]:
    """Get list of supported operations as strings."""
    ops = []
    if can_search(provider):
        ops.append("search")
    if can_check_serviceability(provider):
        ops.append("serviceability")
    if can_get_cart(provider):
        ops.append("cart_get")
    if can_set_cart(provider):
        ops.append("cart_set")
    if can_calculate_fees(provider):
        ops.append("fees")
    return ops


def requires_manual_add(provider: Provider) -> bool:
    """Check if provider requires manual cart addition (no cart_set)."""
    return not can_set_cart(provider)
