# Implementation Plan: Price Compare & Cart Fill

**Branch**: `001-price-compare-cart` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-price-compare-cart/spec.md`

## Summary

Qcompare is a local, agent-first tool that compares grocery prices across Indian quick-commerce providers and fills provider carts for the user to check out manually. The system is built around a declarative provider model (Principle I), with zero provider logic in core code. It exposes capabilities as CLI commands with `--json` and as MCP tools for the Hermes AI agent. The first implementation task is a spike proving OAuth 2.1 + PKCE authentication and search against a single real MCP provider.

## Technical Context

**Language/Version**: Python 3.12
**Package Manager**: uv (with uv.lock and pyproject.toml)
**Primary Dependencies**:
- Pydantic v2 (data schemas, JSON Schema generation for provider files)
- Typer (CLI framework)
- Official MCP Python SDK (stdio server for Hermes; client for remote MCP providers with OAuth 2.1 + PKCE)
- httpx (async HTTP client for HTTP transport driver)
- Playwright (browser automation for browser-capable providers, persistent profiles)
- jsonpath-ng (JSONPath extraction from provider responses)
- RapidFuzz (fuzzy product matching)
- pytest (testing, with recorded fixtures)
- PyYAML (provider file format, config.yaml)

**Storage**: Local filesystem — `~/.config/qcompare/` for user data (config, providers, state, plans); `providers/` in repo for bundled examples.

**Testing**: pytest with recorded fixtures; fake provider shipped with project (Constitution X).

**Target Platform**: Linux/macOS CLI tool.

**Project Type**: CLI tool + MCP stdio server (agent-first interface, Constitution VI).

**Performance Goals**: Comparing 10 items across 3 providers completes in under 60 seconds (SC-002).

**Constraints**:
- Zero code paths to payment (Constitution III, FR-021).
- Provider files are declarative only (Constitution II).
- Secrets never in provider files, logs, or fixtures (Constitution VII).
- Human-paced rate limits ≥5 seconds between requests (Constitution VIII).
- No live network in unit tests (Constitution X).

**Scale/Scope**: Single-user, single-machine tool. User has 3-5 providers, each serving a few locations.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| Principle | Status | Notes |
|------------|--------|-------|
| I. Data-Driven Providers | ✅ Compliant | All provider logic in YAML; core contains only generic drivers |
| II. Declarative Only | ✅ Compliant | Pydantic schemas validate provider files; transforms from closed function set |
| III. Never Buy | ✅ Compliant | No checkout/payment tool; allowlist enforcement; FR-021 |
| IV. Plan, Approve, Apply | ✅ Compliant | Immutable plans with hash; price re-verify at apply (FR-009, FR-010) |
| V. Honest Data | ✅ Compliant | Provenance on every price (FR-005); ambiguous matches flagged (FR-022) |
| VI. Agent-First Interface | ✅ Compliant | CLI with --json + MCP server; structured errors |
| VII. Secrets Never Leak | ✅ Compliant | Secrets in `~/.config/qcompare/state/`; provider files have none |
| VIII. Respectful Use | ✅ Compliant | Rate limits ≥5s; no CAPTCHA circumvention |
| IX. Graceful Degradation | ✅ Compliant | Failing providers skipped (FR-023); partial results returned |
| X. Test-First with Fixtures | ✅ Compliant | pytest with recorded fixtures; fake provider ships with project |

**Verdict**: All 10 principles satisfied. No violations to justify in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-price-compare-cart/
├── spec.md                # Feature specification
├── plan.md                # This file
├── research.md            # Phase 0 output
├── data-model.md          # Phase 1 output
├── quickstart.md          # Phase 1 output
├── contracts/             # Phase 1 output (MCP tool contracts)
│   ├── mcp-tools.md       # MCP tools exposed to Hermes
│   └── cli-schema.md      # CLI command schemas
└── checklists/
    └── requirements.md    # Spec quality checklist
```

### Source Code (repository root)

```text
src/qcompare/
├── core/
│   ├── models.py          # GroceryItem, PriceQuote, Basket, Plan, CartAction
│   ├── units.py           # Unit normalization (units.yaml data file)
│   ├── matching.py        # Product matching with RapidFuzz + user equivalences
│   ├── fees.py            # Fee calculation (per-provider fee rules)
│   └── planner.py         # Plan generation (single vs. split)
├── registry/
│   ├── loader.py          # Load provider files from providers/ and ~/.config
│   ├── schema.py          # Pydantic schema + generated JSON Schema
│   ├── validation.py      # Validate provider files, actionable errors
│   └── capability.py      # Check which capabilities a provider supports
├── drivers/
│   ├── mcp.py             # MCP transport (generic, stdio + remote)
│   ├── http.py            # HTTP transport (generic, httpx-based)
│   ├── browser.py         # Browser transport (Playwright, persistent profiles)
│   └── cli.py             # CLI transport (subprocess, generic)
├── interfaces/
│   ├── cli.py             # Typer CLI commands
│   └── mcp_server.py      # MCP stdio server for Hermes
├── compare.py             # Main comparison orchestrator
├── apply.py               # Plan apply engine
└── config.py              # User config loading from ~/.config/qcompare/

providers/                  # Bundled example provider files
├── fake.yaml              # Fake provider for testing
└── [examples]

docs/
└── provider-authoring.md  # Guide for AI agents to write provider files

tests/
├── contract/              # Provider contract tests
├── integration/           # End-to-end with fake provider
└── unit/                  # Unit tests with recorded fixtures

tests/fixtures/
├── fake-provider.yaml     # Test provider
└── recorded/              # Recorded provider responses

data/
├── units.yaml             # Unit normalization data (not code)
└── fees.yaml              # Default fee rules (overridable per provider)
```

## Architecture Boundaries

**Core vs. Driver** (clarified per research.md):

- **Core** (`src/qcompare/core/`, `src/qcompare/registry/`, `src/qcompare/compare.py`, `src/qcompare/apply.py`, `src/qcompare/config.py`): Generic logic on Pydantic models. No provider-transport knowledge. Includes: models, units, matching, fees, planner, orchestrator, apply engine, config loader.

- **Driver** (`src/qcompare/drivers/`): Transport-specific communication code (MCP, HTTP, browser, CLI). Generic within transport type — no single-provider logic.

- **Interfaces** (`src/qcompare/interfaces/`): CLI + MCP server entrypoints. Presentation layer, not drivers.

- **Retry logic**: Lives in core (`compare.py` orchestrator), not in drivers.

**Template substitution grammar** (for provider `request_templates`):
- `{{item.name}}`, `{{item.brand}}`, `{{item.size}}`, `{{item.quantity}}` — GroceryItem fields
- `{{location.pincode}}`, `{{location.address}}` — Location fields
- `{{now}}` — Current ISO 8601 timestamp
- No arbitrary code; unknown variables left as-is with a warning

## Complexity Tracking

> No violations to report — all principles are satisfied without exception.