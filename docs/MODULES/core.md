# Core Module (`src/qcompare/__init__.py`, `__main__.py`)

## Purpose
Public API exports and CLI entry point.

## Files

### `src/qcompare/__init__.py`
Exports all public API surface for consumers.

```python
# Core models
from qcompare.core.models import (
    GroceryItem, PriceQuote, Basket, Plan, Location,
    Provider, Preference, ProductEquivalence
)

# Core functions
from qcompare.compare import compare_prices
from qcompare.apply import apply_plan
from qcompare.core.planner import PlanGenerator
from qcompare.registry.loader import ProviderLoader, create_provider_loader

# Configuration
from qcompare.config import (
    load_config, save_config,
    load_locations, save_location, remove_location,
    get_location, get_default_location, set_default_location,
    load_preferences, save_preferences,
    load_equivalences, add_equivalence, remove_equivalence,
    list_plans, load_plan, save_plan, cleanup_old_plans
)
```

### `src/qcompare/__main__.py`
CLI entry point - delegates to Typer app.

```python
from qcompare.interfaces.cli import app

if __name__ == "__main__":
    app()
```

## Public API

| Symbol | Type | Source | Description |
|--------|------|--------|-------------|
| `GroceryItem` | class | `core.models` | User grocery list item |
| `PriceQuote` | class | `core.models` | Normalized price from provider |
| `Basket` | class | `core.models` | Provider basket with fees |
| `Plan` | class | `core.models` | Immutable shopping plan |
| `Location` | class | `core.models` | Saved delivery location |
| `Provider` | class | `core.models` | Provider configuration |
| `Preference` | class | `core.models` | User preferences |
| `ProductEquivalence` | class | `core.models` | Cross-provider product mapping |
| `compare_prices` | function | `compare` | Compare prices across providers |
| `apply_plan` | function | `apply` | Apply approved plan to carts |
| `PlanGenerator` | class | `core.planner` | Generate plans from baskets |
| `ProviderLoader` | class | `registry.loader` | Load provider configurations |
| `create_provider_loader` | function | `registry.loader` | Factory for default loader |
| `load_config` | function | `config` | Load user config dict |
| `save_config` | function | `config` | Save user config dict |
| `load_locations` | function | `config` | Load all locations |
| `save_location` | function | `config` | Save/update location |
| `remove_location` | function | `config` | Remove location by name |
| `get_location` | function | `config` | Get location by name |
| `get_default_location` | function | `config` | Get default location |
| `set_default_location` | function | `config` | Set default location |
| `load_preferences` | function | `config` | Load preferences |
| `save_preferences` | function | `config` | Save preferences |
| `load_equivalences` | function | `config` | Load product equivalences |
| `add_equivalence` | function | `config` | Add equivalence |
| `remove_equivalence` | function | `config` | Remove equivalence |
| `list_plans` | function | `config` | List approved plans |
| `load_plan` | function | `config` | Load plan by ID |
| `save_plan` | function | `config` | Save approved plan |
| `cleanup_old_plans` | function | `config` | Remove plans older than N days |

## Usage Example

```python
from qcompare import (
    GroceryItem, compare_prices, PlanGenerator, get_default_location
)

items = [
    GroceryItem(name="Amul Milk", brand="Amul", size="1L", quantity=1),
    GroceryItem(name="Brown Bread", brand="Modern", size="400g", quantity=1),
]

location = get_default_location()
baskets = await compare_prices(items, location)

generator = PlanGenerator()
plans = generator.generate_plans(baskets)

recommended = next(p for p in plans if p.recommended)
recommended.mark_approved()
from qcompare import save_plan
save_plan(recommended)

results = await apply_plan(recommended.plan_id, location)
```