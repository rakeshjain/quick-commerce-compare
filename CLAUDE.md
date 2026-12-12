# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**qcompare** - Compare grocery prices across Indian quick-commerce providers (Blinkit, Zepto, BigBasket, etc.) and fill provider carts for manual checkout.

## Key Commands

### Development
```bash
# Install dependencies (use uv)
uv sync --dev

# Run all tests
uv run pytest

# Run specific test suites
uv run pytest tests/unit/
uv run pytest tests/integration/
uv run pytest tests/contract/

# Run with coverage
uv run pytest --cov=qcompare --cov-report=html

# Lint
uv run ruff check .
uv run ruff check . --fix  # auto-fix

# Format
uv run ruff format .

# Type check
uv run mypy src/
```

### CLI Usage (installed via `pip install -e .` or `uv run qcompare`)
```bash
# Add location
qcompare locations add home --pincode 110001 --address "123 Main St, Delhi" --default

# Compare prices
qcompare compare --item "Amul Milk 1L" --item "Brown Bread 400g" --item "Eggs 12pcs"

# Generate and approve plan
qcompare plan --item "Amul Milk 1L" --item "Brown Bread 400g" --approve

# Apply plan to carts
qcompare apply <plan-id>

# List providers
qcompare providers list

# Test provider
qcompare providers test <provider-id>
```

### MCP Server
```bash
# Run MCP server for AI agents
qcompare-mcp-server
```

## Architecture

### Component Layers
1. **Interface Layer** (`src/qcompare/interfaces/`)
   - `cli.py` - Typer-based CLI with Rich output
   - `mcp_server.py` - stdio MCP server exposing functionality as tools

2. **Orchestration Layer**
   - `compare.py` - `ComparisonOrchestrator`: Parallel search across providers, normalize prices, calculate fees
   - `core/planner.py` - `PlanGenerator`: Single-provider & split-per-item plans, recommendation logic
   - `apply.py` - `ApplyEngine`: Execute approved plans, re-verify prices, report drift, update carts

3. **Domain Logic** (`src/qcompare/core/`)
   - `units.py` - `UnitNormalizer`: Normalize quantities to base units (g, ml, count) using `data/units.yaml`
   - `matching.py` - `ProductMatcher`: Fuzzy matching with RapidFuzz, supports equivalences & brand strictness
   - `fees.py` - `FeeCalculator`: Delivery, handling, small cart fees using `data/fees.yaml` + provider overrides
   - `models.py` - Pydantic v2 models for all domain entities

4. **Provider Registry** (`src/qcompare/registry/`)
   - `loader.py` - `ProviderLoader`: Loads providers from bundled (`providers/`) and user (`~/.config/qcompare/providers/`) dirs
   - `schema.py` - Pydantic models for provider file validation & JSON Schema
   - `validation.py` - Validates provider files with actionable errors
   - `capability.py` - Utility functions for capability checks

5. **Transport Drivers** (`src/qcompare/drivers/`) - Strategy pattern, all implement async interface:
   - `http.py` - REST client with JSONPath extraction, variable substitution, rate limiting
   - `mcp.py` - MCP client (stdio & remote SSE with OAuth 2.1 + PKCE)
   - `browser.py` - Playwright automation with persistent profiles, action sequences
   - `cli.py` - Subprocess execution with variable substitution, JSON parsing

6. **Configuration** (`src/qcompare/config.py`)
   - Loads/saves user config from `~/.config/qcompare/`
   - Manages locations, preferences, product equivalences, plan storage

### Data Flow

**Price Comparison:**
```
CLI/MCP → ComparisonOrchestrator → ProviderLoader → TransportDriver (parallel)
  → ProductMatcher → UnitNormalizer → FeeCalculator → Basket[]
```

**Plan Generation:**
```
Baskets + Preferences → PlanGenerator → Plans (SINGLE_PROVIDER, SPLIT_PER_ITEM)
```

**Plan Apply:**
```
Plan → ApplyEngine → TransportDriver (per provider) → search → set_cart → get_cart
  → PriceDriftRecord[] → ApplyResult[]
```

## Key Design Patterns

1. **Strategy Pattern** - Transport drivers share interface: `search_products`, `check_serviceability`, `get_cart`, `set_cart`, `get_fees`
2. **Pipeline Pattern** - Comparison: Load → Filter → Parallel Search → Match → Normalize → Fees → Baskets
3. **Immutable Plan Pattern** - Plans have content hash, state transitions: DRAFT → APPROVED → APPLIED (one-way)
4. **Graceful Degradation** - Provider failures don't block others; `asyncio.gather(*tasks, return_exceptions=True)`
5. **Config Precedence** - User config > Bundled config > Defaults (same for provider files)
6. **Provenance Enforcement** - Every `PriceQuote` must have `provider_id` and `fetched_at`

## Configuration Files

| File | Path | Purpose |
|------|------|---------|
| User Config | `~/.config/qcompare/config.yaml` | Locations, preferences |
| Equivalences | `~/.config/qcompare/matches.yaml` | Cross-provider product mappings |
| Bundled Providers | `providers/*.yaml` | Example/provider configs |
| User Providers | `~/.config/qcompare/providers/*.yaml` | Custom providers (takes precedence) |
| Plans | `~/.config/qcompare/state/plans/*.json` | Approved plans |
| Secrets | `~/.config/qcompare/state/secrets/*` | API keys, OAuth tokens |
| Browser Profiles | `~/.config/qcompare/browser_profiles/*` | Playwright persistent contexts |

## Provider File Structure (YAML)

Required: `id`, `display_name`, `transport` (http|mcp|browser|cli), `capabilities` (at least one of: serviceability, search, cart_get, cart_set, fees)

Transport-specific config in `request_templates` with variable substitution: `{{item.name}}`, `{{location.pincode}}`, `{{secrets.key}}`, etc.

## Testing

- **Unit tests**: `tests/unit/` - test domain logic (matching, units, fees, planner, loader, etc.)
- **Integration tests**: `tests/integration/` - test end-to-end flows (compare, plan, apply)
- **Contract tests**: `tests/contract/` - test provider schema validation
- Fixtures: `tests/fixtures/http_driver.py` - Mock HTTP driver

## Git Workflow

Follow **GitHub Flow** (see CLAUDE.md user instructions):
1. `git checkout main && git pull origin main`
2. `git checkout -b feat/<short-description>` (or fix/, chore/)
3. Small focused commits with conventional commit format: `feat(scope): subject`
4. Push and open PR targeting main
5. After review + CI pass → merge to main
6. Delete branch

## Common Tasks

### Add a new provider
```bash
qcompare providers scaffold my-provider "My Provider" --transport http --output providers/my-provider.yaml
# Edit the file, then test:
qcompare providers test my-provider
```

### Run a single test
```bash
uv run pytest tests/unit/test_matching.py::TestProductMatcher::test_fuzzy_match -v
```

### Debug a provider
```bash
qcompare providers test blinkit --json
qcompare compare --item "Milk 1L" --provider blinkit --json
```

## Error Handling

All errors use structured `ApplyError` with `ErrorCode`, `message`, `remediation`, optional `details`. Errors are printed via `format_error()`.

## Security

- No secrets in logs/errors
- Allowlist enforcement per provider (`provider.allowlist`)
- Rate limiting (≥5s default)
- Pydantic validation on all inputs
- File permissions 600/700 for config/secrets

## Extension Points

1. **New Provider**: Drop YAML in `~/.config/qcompare/providers/`
2. **New Transport**: Implement driver with standard interface, add to `_create_driver()` in compare.py & apply.py
3. **New Capability**: Add to `Capability` enum, add check in `capability.py`, implement in drivers
4. **Custom Fee Rules**: Override in provider file `fee_overrides`
5. **Product Equivalences**: Add via `qcompare matches add` or edit `matches.yaml`