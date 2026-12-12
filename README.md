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

## Quick Start

```bash
# Install
pip install qcompare
# or
uv pip install qcompare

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

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   CLI /     │────▶│  Comparison │────▶│    Plan     │
│   MCP Agent │     │  Orchestrator│     │  Generator  │
└─────────────┘     └──────┬──────┘     └──────┬──────┘
                           │                   │
                    ┌──────▼──────┐     ┌──────▼──────┐
                    │  Provider   │     │  Apply      │
                    │  Registry   │     │  Engine     │
                    └──────┬──────┘     └──────┬──────┘
                           │                   │
              ┌────────────┼────────────┐      │
              ▼            ▼            ▼      ▼
         ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐
         │  HTTP   │ │  MCP    │ │ Browser │ │  CLI    │
         │ Driver  │ │ Driver  │ │ Driver  │ │ Driver  │
         └─────────┘ └─────────┘ └─────────┘ └─────────┘
```

## Documentation

| Document | Description |
|----------|-------------|
| [Getting Started](docs/GETTING_STARTED.md) | Installation, configuration, first run |
| [Configuration](docs/CONFIGURATION.md) | All config files, env vars, flags |
| [Architecture](docs/ARCHITECTURE.md) | System design, components, data flow |
| [Data Model](docs/DATA_MODEL.md) | Schemas, entities, relationships |
| [API Reference](docs/API_REFERENCE.md) | CLI commands, MCP tools, public functions |
| [Development Guide](docs/DEVELOPMENT_GUIDE.md) | Workflow, conventions, adding features |
| [Testing](docs/TESTING.md) | Test strategy, running tests, fixtures |
| [Deployment](docs/DEPLOYMENT.md) | Build, CI/CD, release process |
| [Security](docs/SECURITY.md) | Auth, secrets, threat model |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | Common errors and fixes |
| [Project Structure](docs/PROJECT_STRUCTURE.md) | Directory tree with responsibilities |
| [Dependencies](docs/DEPENDENCIES.md) | Major dependencies and rationale |
| [Glossary](docs/GLOSSARY.md) | Domain terms and jargon |
| [Decisions](docs/DECISIONS/) | Architectural decision records |

## Provider Files

Providers are configured via YAML files in:
- `providers/` (bundled examples)
- `~/.config/qcompare/providers/` (user providers)

See [Provider Authoring Guide](docs/provider-authoring.md) for complete details.

Example: `providers/fake.yaml`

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