# qcompare

Compare grocery prices across Indian quick-commerce providers and fill provider carts for manual checkout.

## Features

- **Price Comparison**: Compare prices across multiple providers (Blinkit, Zepto, BigBasket, etc.)
- **Smart Planning**: Generates optimal shopping plans (single-provider vs split across providers)
- **Cart Automation**: Adds items to provider carts via MCP, HTTP, browser, or CLI transports
- **Provider Management**: Declarative provider files (YAML) - no code changes needed
- **Multiple Locations**: Save home, office, and other delivery addresses
- **Preferences**: Brand strictness, product equivalences, savings thresholds
- **Agent-First**: CLI with `--json` output + MCP server for AI agents

## Installation

```bash
pip install qcompare
# or
uv pip install qcompare
```

## Quick Start

```bash
# Add a location
qcompare locations add home --pincode 110001 --address "123 Main St, Delhi" --default

# Compare prices
qcompare compare --item "Amul Milk 1L" --item "Brown Bread 400g" --item "Eggs 12pcs"

# Generate and approve a plan
qcompare plan --item "Amul Milk 1L" --item "Brown Bread 400g" --approve

# Apply plan to carts
qcompare apply <plan-id>
```

## Architecture

- **Core**: Generic logic for units, matching, fees, planning
- **Registry**: Provider loading, validation, capability checking
- **Drivers**: Transport-specific communication (MCP, HTTP, Browser, CLI)
- **Interfaces**: CLI (Typer) + MCP stdio server

## Provider Files

Providers are configured via YAML files in:
- `providers/` (bundled examples)
- `~/.config/qcompare/providers/` (user providers)

See `providers/fake.yaml` for a complete example.

## Configuration

User config in `~/.config/qcompare/config.yaml`:
- Locations
- Preferences (split threshold, max providers, brand strictness)
- Product equivalences (`~/.config/qcompare/matches.yaml`)

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Lint
ruff check .

# Type check
mypy src/
```

## License

MIT