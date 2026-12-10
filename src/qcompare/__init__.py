"""qcompare - Compare grocery prices across Indian quick-commerce providers."""

__version__ = "0.1.0"
__author__ = "Rakesh"

from qcompare.core.models import (
    GroceryItem,
    PriceQuote,
    Basket,
    Plan,
    Location,
    Provider,
    Preference,
    ProductEquivalence,
)

from qcompare.compare import compare_prices
from qcompare.apply import apply_plan
from qcompare.core.planner import PlanGenerator
from qcompare.config import (
    load_config,
    save_config,
    load_locations,
    save_location,
    remove_location,
    get_location,
    get_default_location,
    load_preferences,
    save_preferences,
    load_equivalences,
    add_equivalence,
    remove_equivalence,
    list_plans,
    load_plan,
)
from qcompare.registry.loader import ProviderLoader, create_provider_loader

__all__ = [
    "GroceryItem",
    "PriceQuote",
    "Basket",
    "Plan",
    "Location",
    "Provider",
    "Preference",
    "ProductEquivalence",
    "compare_prices",
    "apply_plan",
    "PlanGenerator",
    "load_config",
    "save_config",
    "load_locations",
    "save_location",
    "remove_location",
    "get_location",
    "get_default_location",
    "load_preferences",
    "save_preferences",
    "load_equivalences",
    "add_equivalence",
    "remove_equivalence",
    "list_plans",
    "load_plan",
    "ProviderLoader",
    "create_provider_loader",
]