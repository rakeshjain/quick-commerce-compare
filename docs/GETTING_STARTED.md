# Getting Started

## Prerequisites

- **Python 3.12+** (3.13 supported)
- **uv** (recommended) or pip for package management
- **Playwright browsers** (for browser transport): `playwright install chromium`

## Installation

### From PyPI (recommended)
```bash
pip install qcompare
# or with uv
uv pip install qcompare
```

### From Source (development)
```bash
git clone https://github.com/rakeshjain/qcompare.git
cd qcompare
pip install -e ".[dev]"
# or with uv
uv sync --all-extras
playwright install chromium
```

### Verify Installation
```bash
qcompare --help
qcompare-mcp-server --help  # MCP server entry point
```

## First Run

### 1. Add a Location
```bash
qcompare locations add home --pincode 110001 --address "123 Main St, Delhi" --default
```
This saves a location with pincode for serviceability checks.

### 2. Compare Prices
```bash
qcompare compare --item "Amul Milk 1L" --item "Brown Bread 400g" --item "Eggs 12pcs"
```

Output shows a table per provider with:
- Matched product name
- Unit price (normalized per gram/ml/count)
- Quantity and total price
- Match confidence (exact/needs_review/no_match)
- Basket totals with fees

### 3. Generate a Shopping Plan
```bash
qcompare plan --item "Amul Milk 1L" --item "Brown Bread 400g"
```

Produces two plans:
- **Single-provider**: All items from cheapest provider
- **Split-per-item**: Cheapest provider per item (capped at 3 providers by default)

The plan with savings ≥10% (configurable) is recommended.

### 4. Approve and Apply Plan
```bash
# Approve the recommended plan
qcompare plan --item "Amul Milk 1L" --item "Brown Bread 400g" --approve

# Apply to provider carts
qcompare apply <plan-id>
```

Apply re-verifies prices, adds items to carts, and reports:
- Items successfully added
- Items failed (with reasons)
- Price drift (if price changed >10% since plan generation)
- Final cart totals

## JSON Output (for Automation)

All commands support `--json` for machine-readable output:
```bash
qcompare compare --item "Milk 1L" --json
qcompare plan --item "Milk 1L" --json
qcompare apply <plan-id> --json
```

## MCP Server (for AI Agents)

Start the MCP stdio server:
```bash
qcompare-mcp-server
```

Configure in your MCP client (e.g., Claude Desktop):
```json
{
  "mcpServers": {
    "qcompare": {
      "command": "qcompare-mcp-server"
    }
  }
}
```

Available MCP tools:
- `list_providers` - List all configured providers
- `check_serviceability` - Check if providers serve a pincode
- `search` - Search products across providers
- `compare` - Compare prices for a grocery list
- `get_plan` - Generate shopping plans
- `apply_plan` - Apply approved plan to carts
- `get_carts` - Read current cart state
- `validate_provider` - Validate a provider file
- `test_provider` - Test provider against live service

## Configuration Files

### User Config: `~/.config/qcompare/config.yaml`
```yaml
locations:
  - name: home
    pincode: "110001"
    address: "123 Main St, Delhi"
    is_default: true
preferences:
  split_savings_threshold: 10.0
  max_providers_per_basket: 3
  brand_strictness: {}
  default_location: home
  currency: INR
```

### Product Equivalences: `~/.config/qcompare/matches.yaml`
```yaml
equivalences:
  - canonical_name: "Amul Butter 500g"
    brand: "Amul"
    size: "500g"
    provider_products:
      blinkit: "amul-butter-500g"
      zepto: "amul-butter-500g-pack"
```

### Provider Files
- Bundled examples: `providers/fake.yaml`
- User providers: `~/.config/qcompare/providers/*.yaml`

See [Provider Authoring Guide](provider-authoring.md) for creating new providers.

## Next Steps

1. **Add more providers**: See [Provider Authoring Guide](provider-authoring.md)
2. **Configure preferences**: `qcompare preferences set --split-threshold 15 --max-providers 2`
3. **Add equivalences**: `qcompare matches add "Milk 1L" blinkit=milk-1l zepto=milk-1l-pack`
4. **Use with AI agent**: Configure MCP server in your agent client
5. **Run tests**: `pytest` (see [Testing Guide](TESTING.md))

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "No default location set" | Run `qcompare locations add home --pincode <pincode> --default` |
| "Invalid pincode" | Use 6-digit Indian pincode starting with 1-9 |
| "No enabled providers" | Check `qcompare providers list` and ensure providers are enabled |
| "Provider does not serve pincode" | Add pincode to provider's `serves_pincodes` or use different location |
| "Plan not found" | Run `qcompare plan` first to generate and approve a plan |
| "Login expired" | Run `qcompare providers test <provider-id>` to re-authenticate |

See [Troubleshooting Guide](TROUBLESHOOTING.md) for more.