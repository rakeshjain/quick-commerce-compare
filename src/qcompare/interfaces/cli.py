"""Typer CLI interface for qcompare."""

import json
import asyncio
from typing import Any
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from qcompare.core.models import (
    GroceryItem,
    Location,
    PlanVariant,
    Currency,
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
    set_default_location,
    load_preferences,
    save_preferences,
    load_equivalences,
    add_equivalence,
    remove_equivalence,
    list_plans,
    load_plan,
    cleanup_old_plans,
)
from qcompare.registry.loader import ProviderLoader, create_provider_loader
from qcompare.registry.validation import validate_provider_file
from qcompare.registry.capability import get_supported_operations, is_search_only
from qcompare.errors import format_error, ApplyError, ErrorCode


app = typer.Typer(
    name="qcompare",
    help="Compare grocery prices across Indian quick-commerce providers and fill carts",
    rich_markup_mode="rich",
    no_args_is_help=True,
)

console = Console()


def print_json(data: Any) -> None:
    """Print data as JSON."""
    console.print_json(json.dumps(data, default=str, indent=2))


def print_error(error: ApplyError) -> None:
    """Print structured error to stderr."""
    console.print(format_error(error), style="red", highlight=False)


# ============================================================================
# Compare Command
# ============================================================================

@app.command()
def compare(
    item: list[str] = typer.Option([], "--item", "-i", help="Grocery item (format: 'name [brand] [size] [qty]')"),
    location: str = typer.Option(None, "--location", "-l", help="Location name"),
    brand: list[str] = typer.Option([], "--brand", "-b", help="Brand filter"),
    size: list[str] = typer.Option([], "--size", "-s", help="Size filter"),
    quantity: list[int] = typer.Option([], "--quantity", "-q", help="Quantity"),
    provider: list[str] = typer.Option([], "--provider", "-p", help="Limit to specific providers"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Compare prices across providers for a grocery list."""

    # Parse items
    items = []
    for i, item_str in enumerate(item):
        parts = item_str.split()
        name = parts[0] if parts else ""
        item_brand = brand[i] if i < len(brand) else None
        item_size = size[i] if i < len(size) else None
        item_qty = quantity[i] if i < len(quantity) else 1

        items.append(GroceryItem(
            name=name,
            brand=item_brand,
            size=item_size,
            quantity=item_qty,
        ))

    # Read from stdin if no items provided
    if not items:
        import sys
        stdin_data = sys.stdin.read().strip()
        if stdin_data:
            try:
                data = json.loads(stdin_data)
                for item_data in data.get("items", []):
                    items.append(GroceryItem(**item_data))
            except json.JSONDecodeError:
                pass

    if not items:
        print_error(ApplyError(
            error_code=ErrorCode.VALIDATION_EMPTY_GROCERY_LIST,
            message="No items provided",
            remediation="Use --item or provide JSON via stdin",
        ))
        raise typer.Exit(1)

    # Get location
    loc = None
    if location:
        loc = get_location(location)
        if not loc:
            print_error(ApplyError(
                error_code=ErrorCode.VALIDATION_INVALID_LOCATION,
                message=f"Location '{location}' not found",
                remediation=f"Run 'qcompare locations add {location} --pincode <pincode>'",
            ))
            raise typer.Exit(1)
    else:
        loc = get_default_location()
        if not loc:
            print_error(ApplyError(
                error_code=ErrorCode.VALIDATION_INVALID_LOCATION,
                message="No default location set",
                remediation="Run 'qcompare locations add' to add a location",
            ))
            raise typer.Exit(1)

    # Run comparison
    async def run_compare():
        return await compare_prices(items, loc, provider if provider else None)

    baskets = asyncio.run(run_compare())

    if json_output:
        print_json([b.model_dump(mode="json") for b in baskets])
        return

    # Display results
    console.print(f"\n[bold]Price Comparison for {loc.name} ({loc.pincode})[/bold]\n")

    for basket in baskets:
        if not basket.serviceable:
            console.print(f"[red]✗ {basket.provider_name}[/red]: {basket.serviceability_notes}")
            continue

        table = Table(title=f"{basket.provider_name} ({'manual add needed' if basket.manual_add_needed else 'cart supported'})")
        table.add_column("Item", style="cyan")
        table.add_column("Matched Product", style="green")
        table.add_column("Unit Price", justify="right")
        table.add_column("Qty", justify="right")
        table.add_column("Total", justify="right")
        table.add_column("Confidence", justify="center")

        for quote in basket.items:
            confidence_style = "green" if quote.confidence.value == "exact" else "yellow" if quote.confidence.value == "needs_review" else "red"
            table.add_row(
                quote.item_name,
                quote.matched_product_name,
                f"₹{quote.unit_price:.2f}/{quote.normalized_unit.base_unit}",
                str(quote.quantity),
                f"₹{quote.total_price:.2f}",
                f"[{confidence_style}]{quote.confidence.value}[/{confidence_style}]",
            )

        if basket.fees:
            table.add_row("", "", "", "", "", "")
            table.add_row("Subtotal", "", "", "", f"₹{basket.fees.subtotal:.2f}", "")
            table.add_row("Delivery", "", "", "", f"₹{basket.fees.delivery_fee:.2f}", "")
            table.add_row("Handling", "", "", "", f"₹{basket.fees.handling_fee:.2f}", "")
            if basket.fees.small_cart_fee > 0:
                table.add_row("Small Cart Fee", "", "", "", f"₹{basket.fees.small_cart_fee:.2f}", "")
            table.add_row("[bold]Total[/bold]", "", "", "", f"[bold]₹{basket.fees.total:.2f}[/bold]", "")

        console.print(table)
        console.print()


# ============================================================================
# Plan Command
# ============================================================================

@app.command()
def plan(
    item: list[str] = typer.Option([], "--item", "-i", help="Grocery item"),
    location: str = typer.Option(None, "--location", "-l", help="Location name"),
    brand: list[str] = typer.Option([], "--brand", "-b", help="Brand filter"),
    size: list[str] = typer.Option([], "--size", "-s", help="Size filter"),
    quantity: list[int] = typer.Option([], "--quantity", "-q", help="Quantity"),
    provider: list[str] = typer.Option([], "--provider", "-p", help="Limit to specific providers"),
    threshold: float = typer.Option(10.0, "--threshold", "-t", help="Savings threshold % for split recommendation"),
    max_providers: int = typer.Option(3, "--max-providers", help="Max providers in split plan"),
    approve: bool = typer.Option(False, "--approve", "-a", help="Approve the recommended plan"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Generate and optionally approve shopping plans."""

    # Parse items (same as compare)
    items = []
    for i, item_str in enumerate(item):
        parts = item_str.split()
        name = parts[0] if parts else ""
        item_brand = brand[i] if i < len(brand) else None
        item_size = size[i] if i < len(size) else None
        item_qty = quantity[i] if i < len(quantity) else 1
        items.append(GroceryItem(name=name, brand=item_brand, size=item_size, quantity=item_qty))

    if not items:
        import sys
        stdin_data = sys.stdin.read().strip()
        if stdin_data:
            try:
                data = json.loads(stdin_data)
                for item_data in data.get("items", []):
                    items.append(GroceryItem(**item_data))
            except json.JSONDecodeError:
                pass

    if not items:
        print_error(ApplyError(
            error_code=ErrorCode.VALIDATION_EMPTY_GROCERY_LIST,
            message="No items provided",
            remediation="Use --item or provide JSON via stdin",
        ))
        raise typer.Exit(1)

    # Get location
    loc = None
    if location:
        loc = get_location(location)
    else:
        loc = get_default_location()

    if not loc:
        print_error(ApplyError(
            error_code=ErrorCode.VALIDATION_INVALID_LOCATION,
            message="No location configured",
            remediation="Run 'qcompare locations add' to add a location",
        ))
        raise typer.Exit(1)

    # Run comparison
    async def run():
        baskets = await compare_prices(items, loc, provider if provider else None)
        return baskets

    baskets = asyncio.run(run())

    # Generate plans with custom preferences
    prefs = load_preferences()
    prefs.split_savings_threshold = threshold
    prefs.max_providers_per_basket = max_providers

    generator = PlanGenerator(prefs)
    plans = generator.generate_plans(baskets)

    if not plans:
        console.print("[red]No valid plans could be generated[/red]")
        raise typer.Exit(1)

    if json_output:
        print_json([p.model_dump(mode="json") for p in plans])
        return

    # Display plans
    console.print(f"\n[bold]Shopping Plans for {loc.name}[/bold]\n")

    for plan in plans:
        rec_marker = " ⭐ RECOMMENDED" if plan.recommended else ""
        console.print(f"[bold]{plan.variant.value.replace('_', ' ').title()}[/bold]{rec_marker} (ID: {plan.plan_id})")

        for basket in plan.baskets:
            console.print(f"  {basket.provider_name}:")
            for quote in basket.items:
                console.print(f"    - {quote.item_name}: ₹{quote.unit_price:.2f}/{quote.normalized_unit.base_unit} x {quote.quantity} = ₹{quote.total_price:.2f}")
            if basket.fees:
                console.print(f"    Total with fees: ₹{basket.fees.total:.2f}")

        console.print(f"  [bold]Plan Total: ₹{plan.total_cost:.2f}[/bold]")
        if plan.savings_vs_next_best > 0:
            console.print(f"  Savings vs single-provider: ₹{plan.savings_vs_next_best:.2f}")
        console.print()

    # Approve recommended plan if requested
    if approve:
        recommended = next((p for p in plans if p.recommended), plans[0])
        recommended.mark_approved()
        from qcompare.config import save_plan
        save_plan(recommended)
        console.print(f"[green]Approved plan {recommended.plan_id} ({recommended.variant.value})[/green]")


# ============================================================================
# Apply Command
# ============================================================================

@app.command()
def apply(
    plan_id: str = typer.Argument(..., help="Plan ID to apply"),
    approve: bool = typer.Option(False, "--approve", "-a", help="Approve plan before applying"),
    location: str = typer.Option(None, "--location", "-l", help="Override location"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Apply an approved plan to provider carts."""

    loc = None
    if location:
        loc = get_location(location)
        if not loc:
            print_error(ApplyError(
                error_code=ErrorCode.VALIDATION_INVALID_LOCATION,
                message=f"Location '{location}' not found",
                remediation="Check location name",
            ))
            raise typer.Exit(1)

    async def run_apply():
        return await apply_plan(plan_id, loc, approve)

    results = asyncio.run(run_apply())

    if json_output:
        print_json({k: v.__dict__ for k, v in results.items()})
        return

    console.print(f"\n[bold]Applying Plan {plan_id}[/bold]\n")

    for provider_id, result in results.items():
        if result.success:
            console.print(f"[green]✓ {provider_id}[/green]: {len(result.items_added)} items added")
            for item in result.items_added:
                console.print(f"  + {item}")
            for drift in result.price_drift_records:
                if drift.drift_flag:
                    console.print(f"  [yellow]⚠ Price drift: {drift.item_name} ({drift.drift_percent:.1f}%)[/yellow]")
        else:
            console.print(f"[red]✗ {provider_id}[/red]: {result.error.message if result.error else 'Failed'}")
            for item in result.items_added:
                console.print(f"  + {item}")
            for failed in result.items_failed:
                console.print(f"  [red]✗ {failed['item']}: {failed['error']}[/red]")

        if result.error and result.error.error_code == ErrorCode.APPLY_CART_REPLACED:
            console.print(f"  [yellow]Cart was in replace mode. Displaced: {result.error.details}[/yellow]")


# ============================================================================
# Providers Commands
# ============================================================================

providers_app = typer.Typer(name="providers", help="Manage providers")
app.add_typer(providers_app, name="providers")


@providers_app.command("list")
def providers_list(
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """List all providers with status and capabilities."""
    loader = create_provider_loader()
    providers = loader.list_providers()

    if json_output:
        print_json([p.model_dump(mode="json") for p in providers])
        return

    table = Table(title="Providers")
    table.add_column("ID", style="cyan")
    table.add_column("Name", style="green")
    table.add_column("Status", justify="center")
    table.add_column("Transport", justify="center")
    table.add_column("Capabilities", justify="center")
    table.add_column("Operations", justify="center")

    for p in providers:
        status_style = "green" if p.status == "enabled" else "red" if p.status == "error" else "yellow"
        ops = get_supported_operations(p)
        table.add_row(
            p.id,
            p.display_name,
            f"[{status_style}]{p.status}[/{status_style}]",
            p.transport.value,
            ", ".join(c.value for c in p.capabilities),
            ", ".join(ops),
        )

    console.print(table)


@providers_app.command("validate")
def providers_validate(
    file_path: Path = typer.Argument(..., help="Provider file to validate"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Validate a provider file."""
    result = validate_provider_file(file_path)
    if not result.valid:
        if json_output:
            print_json([e.model_dump(mode="json") for e in result.errors])
        else:
            for e in result.errors:
                print_error(e)
        raise typer.Exit(1)

    provider = result.provider
    if json_output:
        print_json(provider.model_dump(mode="json"))
    else:
        console.print(f"[green]✓ Valid provider: {provider.display_name} ({provider.id})[/green]")


@providers_app.command("test")
def providers_test(
    provider_id: str = typer.Argument(..., help="Provider ID to test"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Test a provider's capabilities against live service."""
    loader = create_provider_loader()
    provider = loader.get_enabled_provider(provider_id)

    if not provider:
        print_error(ApplyError(
            error_code=ErrorCode.PROVIDER_FILE_NOT_FOUND,
            message=f"Provider '{provider_id}' not found or disabled",
            remediation="Run 'qcompare providers list' to see available providers",
        ))
        raise typer.Exit(1)

    # Test each capability
    from qcompare.drivers.mcp import create_mcp_driver
    from qcompare.drivers.http import create_http_driver
    from qcompare.drivers.browser import create_browser_driver
    from qcompare.drivers.cli import create_cli_driver

    async def test_provider():
        driver = None
        if provider.transport.value == "mcp":
            driver = await create_mcp_driver(provider)
        elif provider.transport.value == "http":
            driver = await create_http_driver(provider)
        elif provider.transport.value == "browser":
            driver = await create_browser_driver(provider)
        elif provider.transport.value == "cli":
            driver = await create_cli_driver(provider)

        results = {}
        if driver:
            try:
                async with driver:
                    if provider.capabilities.__contains__("serviceability"):
                        results["serviceability"] = await driver.check_serviceability("110001")
                    if provider.capabilities.__contains__("search"):
                        results["search"] = await driver.search_products("milk", "110001")
                    if provider.capabilities.__contains__("cart_get"):
                        results["cart_get"] = await driver.get_cart()
                    if provider.capabilities.__contains__("fees"):
                        results["fees"] = await driver.get_fees([], "110001")
            except Exception as e:
                results["error"] = str(e)

        return results

    results = asyncio.run(test_provider())

    if json_output:
        print_json(results)
    else:
        console.print(f"\n[bold]Test Results for {provider.display_name}[/bold]\n")
        for key, value in results.items():
            if key == "error":
                console.print(f"[red]✗ {key}: {value}[/red]")
            else:
                console.print(f"[green]✓ {key}[/green]: {type(value).__name__}")


@providers_app.command("scaffold")
def providers_scaffold(
    output: Path = typer.Option(None, "--output", "-o", help="Output file path"),
    transport: str = typer.Option("http", "--transport", "-t", help="Transport type (mcp, http, browser, cli)"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Generate a provider file template."""
    template = f"""# Provider template for qcompare
# Fill in all required fields and save as <provider_id>.yaml

id: "my-provider"          # Required: lowercase, hyphens only
display_name: "My Provider"  # Required: human-readable name
transport: {transport}        # Required: mcp, http, browser, or cli
capabilities:               # Required: at least one
  - search
  - serviceability
  # - cart_get
  # - cart_set
  # - fees
allowlist: []               # Optional: allowed tool names/endpoints
rate_limit_seconds: 5       # Required: minimum 5 seconds
serves_pincodes: []         # Optional: empty = all pincodes
currency: INR               # Optional: INR or USD
max_file_size: 524288       # Optional: 512KB default

# Transport-specific configuration
request_templates:
  # Example for HTTP transport:
  # search:
  #   method: GET
  #   url: "https://api.provider.com/search?q={{item.name}}&pincode={{location.pincode}}"
  #   headers:
  #     Authorization: "Bearer {{secrets.api_key}}"
  #   jsonpath: "$.products[*]"
  # serviceability:
  #   method: GET
  #   url: "https://api.provider.com/serviceability?pincode={{location.pincode}}"
  # cart_get:
  #   method: GET
  #   url: "https://api.provider.com/cart"
  # cart_set:
  #   method: POST
  #   url: "https://api.provider.com/cart/items"
  #   json_body:
  #     product_id: "{{item.product_id}}"
  #     quantity: "{{item.quantity}}"
  # fees:
  #   method: POST
  #   url: "https://api.provider.com/cart/fees"
  #   json_body:
  #     items: "{{items}}"
  #     pincode: "{{location.pincode}}"

# Response mappings (JSONPath expressions)
response_mappings:
  product_id: "$.id"
  product_name: "$.name"
  brand: "$.brand"
  price: "$.price"
  size: "$.size"
  availability: "$.in_stock"

# Cart configuration
cart:
  mode: append              # append or replace
  # add_endpoint: "/cart/items"
  # get_endpoint: "/cart"
  # item_template: '{{item}}'

# Fee overrides (optional)
fees:
  delivery:
    type: flat
    amount: 20
  handling:
    type: flat
    amount: 5
  small_cart_fee:
    type: flat
    amount: 15
    threshold: 200
  free_delivery_threshold: 499
  minimum_order_value: 199
"""

    if json_output:
        print_json({"template": template})
    elif output:
        output.write_text(template)
        console.print(f"[green]Template written to {output}[/green]")
    else:
        console.print(template)


# ============================================================================
# Locations Commands
# ============================================================================

locations_app = typer.Typer(name="locations", help="Manage delivery locations")
app.add_typer(locations_app, name="locations")


@locations_app.command("list")
def locations_list(
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """List all saved locations."""
    locations = load_locations()

    if json_output:
        print_json([l.model_dump(mode="json") for l in locations])
        return

    if not locations:
        console.print("[yellow]No locations configured[/yellow]")
        console.print("Run 'qcompare locations add' to add one")
        return

    table = Table(title="Locations")
    table.add_column("Name", style="cyan")
    table.add_column("Pincode", style="green")
    table.add_column("Address")
    table.add_column("Default", justify="center")

    for loc in locations:
        table.add_row(
            loc.name + (" ⭐" if loc.is_default else ""),
            loc.pincode,
            loc.address or "-",
            "✓" if loc.is_default else "",
        )

    console.print(table)


@locations_app.command("add")
def locations_add(
    name: str = typer.Argument(..., help="Location name (e.g., home, office)"),
    pincode: str = typer.Argument(..., help="6-digit pincode"),
    address: str = typer.Option(None, "--address", "-a", help="Full address"),
    default: bool = typer.Option(False, "--default", "-d", help="Set as default location"),
    provider_address: list[str] = typer.Option([], "--provider-address", help="Per-provider address (format: provider_id=address)"),
):
    """Add a new location."""
    provider_addresses = {}
    for pa in provider_address:
        if "=" in pa:
            pid, addr = pa.split("=", 1)
            provider_addresses[pid] = addr

    location = Location(
        name=name,
        pincode=pincode,
        address=address,
        provider_addresses=provider_addresses,
        is_default=default,
    )

    try:
        save_location(location)
        console.print(f"[green]Added location '{name}' ({pincode})[/green]")
    except Exception as e:
        print_error(ApplyError(
            error_code=ErrorCode.CONFIG_INVALID,
            message=f"Failed to save location: {e}",
            remediation="Check pincode format (6 digits, starts with 1-9)",
        ))
        raise typer.Exit(1)


@locations_app.command("remove")
def locations_remove(
    name: str = typer.Argument(..., help="Location name to remove"),
):
    """Remove a location."""
    if remove_location(name):
        console.print(f"[green]Removed location '{name}'[/green]")
    else:
        console.print(f"[yellow]Location '{name}' not found[/yellow]")


@locations_app.command("default")
def locations_default(
    name: str = typer.Argument(..., help="Location name to set as default"),
):
    """Set default location."""
    if set_default_location(name):
        console.print(f"[green]Set '{name}' as default location[/green]")
    else:
        console.print(f"[yellow]Location '{name}' not found[/yellow]")
        raise typer.Exit(1)


# ============================================================================
# Preferences Commands
# ============================================================================

prefs_app = typer.Typer(name="preferences", help="Manage user preferences")
app.add_typer(prefs_app, name="preferences")


@prefs_app.command("show")
def preferences_show(
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Show current preferences."""
    prefs = load_preferences()
    if json_output:
        print_json(prefs.model_dump(mode="json"))
    else:
        console.print_json(json.dumps(prefs.model_dump(mode="json"), indent=2))


@prefs_app.command("set")
def preferences_set(
    split_savings_threshold: float = typer.Option(None, "--split-threshold", help="Savings % for split recommendation"),
    max_providers_per_basket: int = typer.Option(None, "--max-providers", help="Max providers in split plan"),
    default_location: str = typer.Option(None, "--default-location", help="Default location name"),
    currency: str = typer.Option(None, "--currency", help="Default currency (INR/USD)"),
):
    """Update preferences."""
    prefs = load_preferences()

    if split_savings_threshold is not None:
        prefs.split_savings_threshold = split_savings_threshold
    if max_providers_per_basket is not None:
        prefs.max_providers_per_basket = max_providers_per_basket
    if default_location is not None:
        prefs.default_location = default_location
    if currency is not None:
        prefs.currency = Currency(currency)

    save_preferences(prefs)
    console.print("[green]Preferences updated[/green]")


# ============================================================================
# Matches Commands (Product Equivalences)
# ============================================================================

matches_app = typer.Typer(name="matches", help="Manage product equivalences")
app.add_typer(matches_app, name="matches")


@matches_app.command("list")
def matches_list(
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """List all product equivalences."""
    equivalences = load_equivalences()

    if json_output:
        print_json([e.model_dump(mode="json") for e in equivalences.values()])
        return

    if not equivalences:
        console.print("[yellow]No equivalences configured[/yellow]")
        return

    table = Table(title="Product Equivalences")
    table.add_column("Canonical Name", style="cyan")
    table.add_column("Brand")
    table.add_column("Size")
    table.add_column("Provider Mappings")

    for eq in equivalences.values():
        mappings = ", ".join(f"{k}: {v}" for k, v in eq.provider_products.items())
        table.add_row(eq.canonical_name, eq.brand or "-", eq.size or "-", mappings)

    console.print(table)


@matches_app.command("add")
def matches_add(
    canonical_name: str = typer.Argument(..., help="Canonical product name"),
    provider_mapping: list[str] = typer.Argument(..., help="Provider mappings (provider_id=product_id)"),
    brand: str = typer.Option(None, "--brand", help="Brand name"),
    size: str = typer.Option(None, "--size", help="Size"),
):
    """Add a product equivalence."""
    provider_products = {}
    for pm in provider_mapping:
        if "=" in pm:
            pid, product_id = pm.split("=", 1)
            provider_products[pid] = product_id

    eq = ProductEquivalence(
        canonical_name=canonical_name,
        provider_products=provider_products,
        brand=brand,
        size=size,
    )

    add_equivalence(eq)
    console.print(f"[green]Added equivalence for '{canonical_name}'[/green]")


@matches_app.command("remove")
def matches_remove(
    canonical_name: str = typer.Argument(..., help="Canonical name to remove"),
):
    """Remove a product equivalence."""
    if remove_equivalence(canonical_name):
        console.print(f"[green]Removed equivalence for '{canonical_name}'[/green]")
    else:
        console.print(f"[yellow]Equivalence '{canonical_name}' not found[/yellow]")


# ============================================================================
# Plans Commands
# ============================================================================

plans_app = typer.Typer(name="plans", help="Manage approved plans")
app.add_typer(plans_app, name="plans")


@plans_app.command("list")
def plans_list(
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """List all approved plans."""
    plans = list_plans()

    if json_output:
        print_json([p.model_dump(mode="json") for p in plans])
        return

    if not plans:
        console.print("[yellow]No approved plans[/yellow]")
        return

    table = Table(title="Approved Plans")
    table.add_column("Plan ID", style="cyan")
    table.add_column("Variant")
    table.add_column("Status")
    table.add_column("Total", justify="right")
    table.add_column("Items", justify="right")
    table.add_column("Created")

    for plan in plans:
        table.add_row(
            plan.plan_id,
            plan.variant.value,
            plan.status.value,
            f"₹{plan.total_cost:.2f}",
            str(plan.total_items),
            plan.created_at.strftime("%Y-%m-%d %H:%M"),
        )

    console.print(table)


@plans_app.command("show")
def plans_show(
    plan_id: str = typer.Argument(..., help="Plan ID"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Show plan details."""
    plan = load_plan(plan_id)
    if not plan:
        print_error(ApplyError(
            error_code=ErrorCode.VALIDATION_PLAN_NOT_FOUND,
            message=f"Plan '{plan_id}' not found",
            remediation="Run 'qcompare plans list' to see available plans",
        ))
        raise typer.Exit(1)

    if json_output:
        print_json(plan.model_dump(mode="json"))
    else:
        console.print_json(json.dumps(plan.model_dump(mode="json"), indent=2, default=str))


@plans_app.command("cleanup")
def plans_cleanup(
    days: int = typer.Option(7, "--days", "-d", help="Remove plans older than this many days"),
):
    """Remove old approved plans."""
    removed = cleanup_old_plans(days)
    console.print(f"[green]Removed {removed} plans older than {days} days[/green]")


if __name__ == "__main__":
    app()