# Overview

## Purpose

qcompare is a command-line tool and MCP server that compares grocery prices across Indian quick-commerce providers (Blinkit, Zepto, BigBasket, etc.) and fills provider carts for manual checkout. It enables users and AI agents to find the best-value way to buy a grocery list across available providers at their location.

## Goals

1. **Price Transparency**: Normalize and compare prices across providers with unit pricing (per gram, per ml, per count)
2. **Optimal Shopping**: Generate single-provider and split-provider plans with configurable savings thresholds
3. **Cart Automation**: Add approved plan items to provider carts via multiple transport mechanisms
4. **Extensibility**: Add new providers via declarative YAML files without code changes
5. **Agent Integration**: First-class MCP server for AI agent consumption

## Target Users

- **End users** comparing grocery prices across apps
- **AI agents** (via MCP) acting as shopping assistants
- **Developers** adding new provider integrations

## Scope

### In Scope
- Price comparison across multiple providers
- Unit normalization (weight, volume, count)
- Fee calculation (delivery, handling, small cart, free delivery thresholds)
- Plan generation (single-provider cheapest, split cheapest-per-item)
- Cart operations (read, write, replace, append)
- Multiple saved locations with pincode-based serviceability
- User preferences (brand strictness, product equivalences, savings thresholds)
- MCP server exposing all functionality as tools
- Declarative provider configuration via YAML

### Out of Scope
- **No checkout/payment code paths** - Constitution III prohibits order placement
- No inventory management beyond cart
- No user authentication beyond provider-specific login
- No mobile app or web UI (CLI + MCP only)

## Tech Stack

| Layer | Technology |
|-------|------------|
| Language | Python 3.12+ |
| CLI Framework | Typer + Rich |
| Data Validation | Pydantic v2 |
| Async Runtime | asyncio |
| HTTP Client | httpx |
| Browser Automation | Playwright |
| MCP Protocol | mcp (Python SDK) |
| Fuzzy Matching | RapidFuzz |
| JSONPath | jsonpath-ng |
| Testing | pytest, pytest-asyncio, pytest-mock |
| Linting | Ruff |
| Type Checking | MyPy |
| Build | Hatchling / uv |
| Packaging | PyPI |

## Key Concepts

### Provider
A declarative YAML configuration defining how to communicate with a quick-commerce app. Specifies transport (HTTP, MCP, Browser, CLI), capabilities (search, serviceability, cart_get, cart_set, fees), rate limits, fee rules, and field mappings.

### GroceryItem
User-requested product with name, optional brand, size (weight/volume/count), quantity, and brand strictness flag.

### PriceQuote
Normalized price record from a provider: unit price (per base unit), pack price, pack size in normalized units, stock status, ETA, fetch timestamp, and match confidence.

### Basket
Collection of PriceQuotes for a single provider with calculated fees (delivery, handling, small cart, free delivery threshold, minimum order).

### Plan
Immutable shopping strategy with two variants:
- **Single-provider**: Entire basket from cheapest provider
- **Split-per-item**: Cheapest provider per item, capped by max providers

Plans are immutable once approved (state: draft → approved → applied).

### Location
Saved delivery address with pincode and per-provider address overrides. Providers not serving the pincode are excluded.

### ProductEquivalence
User-defined mapping of products across providers (e.g., "Amul Butter 500g" on Provider A = "Nestle Butter 500g" on Provider B).

### Transport
Communication mechanism with providers:
- **HTTP**: REST APIs with JSONPath extraction
- **MCP**: Model Context Protocol (stdio or remote SSE with OAuth 2.1 + PKCE)
- **Browser**: Playwright automation with persistent profiles
- **CLI**: Subprocess execution of provider CLI tools

## Design Principles

1. **Declarative over imperative**: Provider behavior defined in YAML, not code
2. **Immutable plans**: Once approved, plans cannot be modified
3. **Provenance required**: Every price quote includes provider, timestamp, source
4. **Graceful degradation**: Failing providers skipped, comparison continues
5. **Agent-first**: Structured JSON output, MCP server for AI consumption
6. **No checkout**: Cart filling is the terminal action; user completes payment manually