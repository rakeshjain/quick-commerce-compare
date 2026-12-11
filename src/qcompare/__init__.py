"""qcompare - Compare grocery prices across Indian quick-commerce providers."""

__version__ = "0.1.0"
__author__ = "Rakesh"

from qcompare.apply import apply_plan
from qcompare.compare import compare_prices
from qcompare.config import (
    add_equivalence,
    get_default_location,
    get_location,
    list_plans,
    load_config,
    load_equivalences,
    load_locations,
    load_plan,
    load_preferences,
    remove_equivalence,
    remove_location,
    save_config,
    save_location,
    save_preferences,
)
from qcompare.core.models import (
    Basket,
    GroceryItem,
    Location,
    Plan,
    Preference,
    PriceQuote,
    ProductEquivalence,
    Provider,
)
from qcompare.core.planner import PlanGenerator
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
