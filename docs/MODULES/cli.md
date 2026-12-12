# CLI Interface (`src/qcompare/interfaces/cli.py`)

## Purpose
Typer-based command-line interface with Rich output. All commands support `--json` for machine-readable output.

## Main App

```python
app = typer.Typer(
    name="qcompare",
    help="Compare grocery prices across Indian quick-commerce providers and fill carts",
    rich_markup_mode="rich",
    no_args_is_help=True,
)
```

## Commands

### `compare` - Price Comparison
```python
@app.command()
def compare(
    item: list[str] = typer.Option([], "--item", "-i", help="Grocery item"),
    location: str = typer.Option(None, "--location", "-l", help="Location name"),
    brand: list[str] = typer.Option([], "--brand", "-b", help="Brand filter"),
    size: list[str] = typer.Option([], "--size", "-s", help="Size filter"),
    quantity: list[int] = typer.Option([], "--quantity", "-q", help="Quantity"),
    provider: list[str] = typer.Option([], "--provider", "-p", help="Limit providers"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
)
```

**Input Parsing:**
- Items from `--item` flags or stdin JSON
- Each item: name + optional brand/size/quantity from parallel arrays
- Validates location (uses default if not specified)

**Output:**
- Rich tables per provider with items, prices, confidence
- Fee breakdown (subtotal, delivery, handling, small cart, total)
- Non-serviceable providers shown with reason

### `plan` - Plan Generation
```python
@app.command()
def plan(
    item: list[str] = typer.Option([], "--item", "-i"),
    location: str = typer.Option(None, "--location", "-l"),
    brand: list[str] = typer.Option([], "--brand", "-b"),
    size: list[str] = typer.Option([], "--size", "-s"),
    quantity: list[int] = typer.Option([], "--quantity", "-q"),
    provider: list[str] = typer.Option([], "--provider", "-p"),
    threshold: float = typer.Option(10.0, "--threshold", "-t"),
    max_providers: int = typer.Option(3, "--max-providers"),
    approve: bool = typer.Option(False, "--approve", "-a"),
    json_output: bool = typer.Option(False, "--json"),
)
```

**Flow:**
1. Parse items (same as compare)
2. Run comparison
3. Generate plans with custom threshold/max_providers
4. Display both variants with recommendation
5. If `--approve`: mark recommended plan approved and save

### `apply` - Plan Application
```python
@app.command()
def apply(
    plan_id: str = typer.Argument(..., help="Plan ID to apply"),
    approve: bool = typer.Option(False, "--approve", "-a"),
    location: str = typer.Option(None, "--location", "-l"),
    json_output: bool = typer.Option(False, "--json"),
)
```

**Flow:**
1. Load plan, validate status
2. If draft and `--approve`: approve first
3. Call `apply_plan()`
4. Display per-provider results with drift reports

### Sub-apps

#### `providers` - Provider Management
- `list` - List all providers with status/capabilities
- `validate` - Validate provider file
- `test` - Test provider against live service
- `scaffold` - Generate provider file template

#### `locations` - Location Management
- `list` - List saved locations
- `add` - Add location (name, pincode, address, default, provider addresses)
- `remove` - Remove location
- `default` - Set default location

#### `preferences` - Preferences
- `show` - Display current preferences
- `set` - Update preferences (threshold, max_providers, default_location, currency)

#### `matches` - Product Equivalences
- `list` - List all equivalences
- `add` - Add equivalence (canonical_name, provider=product_id..., brand, size)
- `remove` - Remove equivalence

#### `plans` - Plan Management
- `list` - List approved plans
- `show` - Show plan details
- `cleanup` - Remove old plans (--days)

## Output Functions

### `print_json(data)`
Print data as formatted JSON to console.

### `print_error(error: ApplyError)`
Print structured error to stderr with Rich formatting.

## Input Handling

### Item Parsing
```
--item "Amul Milk" --brand "Amul" --size "1L" --quantity 1
```
Becomes: `GroceryItem(name="Amul Milk", brand="Amul", size="1L", quantity=1)`

### Stdin JSON
```json
{
  "items": [
    {"name": "Milk", "brand": "Amul", "size": "1L", "quantity": 1}
  ]
}
```

## Testing

CLI tested via `typer.testing.CliRunner` in integration tests.

## Gotchas

1. **Parallel arrays**: `--brand`, `--size`, `--quantity` must align with `--item` order
2. **Default location**: Uses `get_default_location()` if `--location` not specified
3. **JSON output**: All commands support `--json` for automation
4. **Error handling**: All errors use `print_error()` with structured format