"""MCP stdio server for qcompare.

Exposes all qcompare functionality as MCP tools for Hermes AI agent.
"""

import json

from mcp.server import Server
from mcp.server.lowlevel.server import ServerRequestContext
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolRequestParams,
    CallToolResult,
    ListToolsResult,
    PaginatedRequestParams,
    TextContent,
    Tool,
)

from qcompare.apply import apply_plan
from qcompare.compare import compare_prices
from qcompare.config import (
    get_default_location,
    load_preferences,
)
from qcompare.core.models import (
    GroceryItem,
    Location,
)
from qcompare.core.planner import PlanGenerator
from qcompare.errors import ApplyError, ErrorCode, create_error, format_error
from qcompare.registry.capability import get_supported_operations
from qcompare.registry.loader import create_provider_loader


def _parse_items(items_data: list[dict]) -> list[GroceryItem]:
    """Parse items from MCP tool input."""
    return [GroceryItem(**item) for item in items_data]


def _get_location(location_name: str | None) -> Location:
    """Get location by name or default."""
    from qcompare.errors import QCompareError
    if location_name:
        from qcompare.config import get_location
        loc = get_location(location_name)
        if not loc:
            raise QCompareError(create_error(ErrorCode.VALIDATION_INVALID_LOCATION, f"Location '{location_name}' not found", "Check location name"))
        return loc
    loc = get_default_location()
    if not loc:
        raise QCompareError(create_error(ErrorCode.VALIDATION_INVALID_LOCATION, "No default location set", "Add a location first"))
    return loc


def _handle_error(e: Exception) -> CallToolResult:
    """Convert exception to MCP error result."""
    if isinstance(e, ApplyError):
        return CallToolResult(content=[TextContent(type="text", text=format_error(e))], isError=True)
    return CallToolResult(content=[TextContent(type="text", text=json.dumps({
        "error_code": ErrorCode.INTERNAL_ERROR.value,
        "message": str(e),
        "remediation": "Check logs for details",
    }))], isError=True)


async def _list_tools(
    context: ServerRequestContext,
    params: PaginatedRequestParams | None = None,
) -> ListToolsResult:
    """List all available MCP tools."""
    tools = [
        Tool(
            name="list_providers",
            description="List all configured providers with their capabilities and status",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="check_serviceability",
            description="Check if providers serve a given pincode",
            inputSchema={
                "type": "object",
                "properties": {
                    "pincode": {"type": "string", "description": "6-digit Indian pincode"},
                },
                "required": ["pincode"],
            },
        ),
        Tool(
            name="search",
            description="Search for products across providers",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Product search query (e.g., 'Amul milk 1L')"},
                    "pincode": {"type": "string", "description": "6-digit Indian pincode", "pattern": "^[1-9][0-9]{5}$"},
                    "provider_ids": {"type": "array", "items": {"type": "string"}, "description": "Optional provider IDs to search"},
                },
                "required": ["query", "pincode"],
                "additionalProperties": False,
            },
        ),
        Tool(
            name="compare",
            description="Compare prices for a grocery list across providers",
            inputSchema={
                "type": "object",
                "properties": {
                    "items": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string", "description": "Product name (required)"},
                                "brand": {"type": "string", "description": "Brand name (optional)"},
                                "size": {"type": "string", "description": "Size/pack specification (e.g., '1L', '500g', '6pcs')"},
                                "quantity": {"type": "integer", "minimum": 1, "default": 1, "description": "Quantity needed"},
                                "category": {"type": "string", "description": "Category hint (e.g., 'dairy', 'snacks')"},
                                "notes": {"type": "string", "description": "User notes"},
                                "brand_strict": {"type": "boolean", "default": False, "description": "Only match this exact brand"},
                            },
                            "required": ["name"],
                            "additionalProperties": False,
                        },
                    },
                    "location": {"type": "string", "description": "Location name (optional, uses default)"},
                    "provider_ids": {"type": "array", "items": {"type": "string"}, "description": "Optional provider IDs to compare"},
                },
                "required": ["items"],
                "additionalProperties": False,
            },
        ),
        Tool(
            name="get_plan",
            description="Generate shopping plans from comparison",
            inputSchema={
                "type": "object",
                "properties": {
                    "items": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string", "description": "Product name (required)"},
                                "brand": {"type": "string", "description": "Brand name (optional)"},
                                "size": {"type": "string", "description": "Size/pack specification (e.g., '1L', '500g', '6pcs')"},
                                "quantity": {"type": "integer", "minimum": 1, "default": 1, "description": "Quantity needed"},
                            },
                            "required": ["name"],
                            "additionalProperties": False,
                        },
                    },
                    "location": {"type": "string", "description": "Location name (optional)"},
                    "provider_ids": {"type": "array", "items": {"type": "string"}, "description": "Optional provider IDs to compare"},
                    "threshold": {"type": "number", "minimum": 0, "description": "Savings threshold % for split recommendation", "default": 10.0},
                    "max_providers": {"type": "integer", "minimum": 1, "maximum": 10, "description": "Max providers in split plan", "default": 3},
                },
                "required": ["items"],
                "additionalProperties": False,
            },
        ),
        Tool(
            name="apply_plan",
            description="Apply an approved plan to provider carts",
            inputSchema={
                "type": "object",
                "properties": {
                    "plan_id": {"type": "string", "description": "Approved plan ID (8-char hash)"},
                    "location": {"type": "string", "description": "Override location name (optional)"},
                    "approve": {"type": "boolean", "default": False, "description": "Approve plan before applying"},
                },
                "required": ["plan_id"],
                "additionalProperties": False,
            },
        ),
        Tool(
            name="get_carts",
            description="Read current cart state from all providers",
            inputSchema={
                "type": "object",
                "properties": {
                    "provider_ids": {"type": "array", "items": {"type": "string"}, "description": "Optional provider IDs to query"},
                },
                "additionalProperties": False,
            },
        ),
        Tool(
            name="validate_provider",
            description="Validate a provider file",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path to provider YAML file"},
                },
                "required": ["file_path"],
                "additionalProperties": False,
            },
        ),
        Tool(
            name="test_provider",
            description="Test a provider's capabilities against live service",
            inputSchema={
                "type": "object",
                "properties": {
                    "provider_id": {"type": "string", "description": "Provider ID to test", "pattern": "^[a-z][a-z0-9-]*[a-z0-9]$"},
                },
                "required": ["provider_id"],
                "additionalProperties": False,
            },
        ),
    ]
    return ListToolsResult(tools=tools)


async def _call_tool(
    context: ServerRequestContext,
    params: CallToolRequestParams,
) -> CallToolResult:
    """Handle MCP tool calls."""
    name = params.name
    arguments = params.arguments or {}

    try:
        if name == "list_providers":
            return await _tool_list_providers(arguments)
        elif name == "check_serviceability":
            return await _tool_check_serviceability(arguments)
        elif name == "search":
            return await _tool_search(arguments)
        elif name == "compare":
            return await _tool_compare(arguments)
        elif name == "get_plan":
            return await _tool_get_plan(arguments)
        elif name == "apply_plan":
            return await _tool_apply_plan(arguments)
        elif name == "get_carts":
            return await _tool_get_carts(arguments)
        elif name == "validate_provider":
            return await _tool_validate_provider(arguments)
        elif name == "test_provider":
            return await _tool_test_provider(arguments)
        else:
            return CallToolResult(content=[TextContent(type="text", text=f"Unknown tool: {name}")], isError=True)
    except Exception as e:
        return _handle_error(e)


server = Server(
    "qcompare",
    on_list_tools=_list_tools,
    on_call_tool=_call_tool,
)


async def _tool_list_providers(args: dict) -> CallToolResult:
    loader = create_provider_loader()
    providers = loader.list_providers()
    result = []
    for p in providers:
        result.append({
            "id": p.id,
            "display_name": p.display_name,
            "status": p.status,
            "transport": p.transport.value,
            "capabilities": [c.value for c in p.capabilities],
            "operations": get_supported_operations(p),
            "serves_pincodes": p.serves_pincodes,
            "rate_limit_seconds": p.rate_limit_seconds,
        })
    return CallToolResult(content=[TextContent(type="text", text=json.dumps(result, indent=2))])


async def _tool_check_serviceability(args: dict) -> CallToolResult:
    pincode = args["pincode"]
    loader = create_provider_loader()
    providers = loader.list_enabled_providers()

    result = []
    for p in providers:
        serves = p.serves_pincode(pincode)
        result.append({
            "provider_id": p.id,
            "provider_name": p.display_name,
            "serviceable": serves,
            "pincode": pincode,
        })

    return CallToolResult(content=[TextContent(type="text", text=json.dumps(result, indent=2))])


async def _tool_search(args: dict) -> CallToolResult:
    query = args["query"]
    pincode = args["pincode"]
    provider_ids = args.get("provider_ids")

    from qcompare.core.models import GroceryItem
    item = GroceryItem(name=query, quantity=1)
    location = Location(name="temp", pincode=pincode)

    baskets = await compare_prices([item], location, provider_ids)

    result = []
    for basket in baskets:
        if basket.serviceable:
            for quote in basket.items:
                result.append({
                    "provider_id": basket.provider_id,
                    "provider_name": basket.provider_name,
                    "product_id": quote.matched_product_id,
                    "product_name": quote.matched_product_name,
                    "unit_price": quote.unit_price,
                    "normalized_unit": quote.normalized_unit.model_dump(),
                    "confidence": quote.confidence.value,
                    "needs_review": quote.needs_review,
                })

    return CallToolResult(content=[TextContent(type="text", text=json.dumps(result, indent=2))])


async def _tool_compare(args: dict) -> CallToolResult:
    items = _parse_items(args["items"])
    location = _get_location(args.get("location"))
    provider_ids = args.get("provider_ids")

    baskets = await compare_prices(items, location, provider_ids)

    result = []
    for basket in baskets:
        basket_data = {
            "provider_id": basket.provider_id,
            "provider_name": basket.provider_name,
            "serviceable": basket.serviceable,
            "serviceability_notes": basket.serviceability_notes,
            "manual_add_needed": basket.manual_add_needed,
            "items": [],
        }
        if basket.fees:
            basket_data["fees"] = basket.fees.model_dump()
        for quote in basket.items:
            basket_data["items"].append(quote.model_dump(mode="json"))
        result.append(basket_data)

    return CallToolResult(content=[TextContent(type="text", text=json.dumps(result, indent=2, default=str))])


async def _tool_get_plan(args: dict) -> CallToolResult:
    items = _parse_items(args["items"])
    location = _get_location(args.get("location"))
    provider_ids = args.get("provider_ids")
    threshold = args.get("threshold", 10.0)
    max_providers = args.get("max_providers", 3)

    baskets = await compare_prices(items, location, provider_ids)

    prefs = load_preferences()
    prefs.split_savings_threshold = threshold
    prefs.max_providers_per_basket = max_providers

    generator = PlanGenerator(prefs)
    plans = generator.generate_plans(baskets)

    result = [p.model_dump(mode="json") for p in plans]
    return CallToolResult(content=[TextContent(type="text", text=json.dumps(result, indent=2, default=str))])


async def _tool_apply_plan(args: dict) -> CallToolResult:
    plan_id = args["plan_id"]
    location = _get_location(args.get("location")) if args.get("location") else None
    approve = args.get("approve", False)

    results = await apply_plan(plan_id, location, approve)

    result = {}
    for provider_id, apply_result in results.items():
        result[provider_id] = {
            "success": apply_result.success,
            "items_added": apply_result.items_added,
            "items_failed": apply_result.items_failed,
            "price_drift_records": [d.model_dump(mode="json") for d in apply_result.price_drift_records],
            "error": apply_result.error.model_dump(mode="json") if apply_result.error else None,
        }

    return CallToolResult(content=[TextContent(type="text", text=json.dumps(result, indent=2, default=str))])


async def _tool_get_carts(args: dict) -> CallToolResult:
    provider_ids = args.get("provider_ids")
    loader = create_provider_loader()

    if provider_ids:
        providers = {pid: loader.get_enabled_provider(pid) for pid in provider_ids}
        providers = {k: v for k, v in providers.items() if v}
    else:
        providers = loader.load_enabled()

    result = {}
    for provider_id, provider in providers.items():
        try:
            from qcompare.drivers.browser import create_browser_driver
            from qcompare.drivers.cli import create_cli_driver
            from qcompare.drivers.http import create_http_driver
            from qcompare.drivers.mcp import create_mcp_driver

            if provider.transport.value == "mcp":
                driver = await create_mcp_driver(provider)
            elif provider.transport.value == "http":
                driver = create_http_driver(provider)
            elif provider.transport.value == "browser":
                driver = create_browser_driver(provider)
            elif provider.transport.value == "cli":
                driver = create_cli_driver(provider)
            else:
                result[provider_id] = {"error": "Unknown transport"}
                continue

            async with driver:
                cart = await driver.get_cart()
                result[provider_id] = cart
        except Exception as e:
            result[provider_id] = {"error": str(e)}

    return CallToolResult(content=[TextContent(type="text", text=json.dumps(result, indent=2, default=str))])


async def _tool_validate_provider(args: dict) -> CallToolResult:
    from pathlib import Path

    from qcompare.errors import QCompareError
    from qcompare.registry.validation import validate_provider_file

    file_path = Path(args["file_path"])
    result = validate_provider_file(file_path)
    if result.valid:
        return CallToolResult(content=[TextContent(type="text", text=json.dumps(result.provider.model_dump(mode="json"), indent=2))])
    else:
        error = result.errors[0]
        raise QCompareError(error)


async def _tool_test_provider(args: dict) -> CallToolResult:
    provider_id = args["provider_id"]
    loader = create_provider_loader()
    provider = loader.get_enabled_provider(provider_id)

    if not provider:
        return CallToolResult(content=[TextContent(type="text", text=json.dumps({
            "error_code": ErrorCode.PROVIDER_FILE_NOT_FOUND.value,
            "message": f"Provider '{provider_id}' not found or disabled",
        }))], isError=True)

    from qcompare.drivers.browser import create_browser_driver
    from qcompare.drivers.cli import create_cli_driver
    from qcompare.drivers.http import create_http_driver
    from qcompare.drivers.mcp import create_mcp_driver

    if provider.transport.value == "mcp":
        driver = await create_mcp_driver(provider)
    elif provider.transport.value == "http":
        driver = await create_http_driver(provider)
    elif provider.transport.value == "browser":
        driver = await create_browser_driver(provider)
    elif provider.transport.value == "cli":
        driver = await create_cli_driver(provider)
    else:
        return CallToolResult(content=[TextContent(type="text", text=json.dumps({
            "error": "Unknown transport"
        }))], isError=True)

    results = {}
    try:
        async with driver:
            if "serviceability" in [c.value for c in provider.capabilities]:
                results["serviceability"] = await driver.check_serviceability("110001")
            if "search" in [c.value for c in provider.capabilities]:
                results["search"] = await driver.search_products("milk", "110001")
            if "cart_get" in [c.value for c in provider.capabilities]:
                results["cart_get"] = await driver.get_cart()
            if "fees" in [c.value for c in provider.capabilities]:
                results["fees"] = await driver.get_fees([], "110001")
    except Exception as e:
        results["error"] = str(e)

    return CallToolResult(content=[TextContent(type="text", text=json.dumps(results, indent=2, default=str))])


async def run_server():
    """Run the MCP stdio server."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(run_server())
