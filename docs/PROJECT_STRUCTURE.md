# Project Structure

## Directory Tree

```
quick-commerce-compare/
├── .github/
│   ├── dependabot.yml              # Dependabot configuration
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.yml          # Bug report template
│   │   └── feature_request.yml     # Feature request template
│   └── workflows/
│       └── ci.yml                  # CI pipeline (lint, type-check, test, security)
├── .specify/                       # Specify framework artifacts
│   ├── feature.json
│   ├── init-options.json
│   ├── integration.json
│   ├── memory/
│   │   └── constitution.md         # Project constitution
│   ├── scripts/bash/               # Bash scripts for feature workflows
│   ├── templates/                  # Specify templates (spec, plan, tasks, etc.)
│   └── workflows/
│       └── speckit/workflow.yml
├── .venv/                          # Virtual environment (gitignored)
├── data/
│   ├── units.yaml                  # Unit conversion rules (grams, ml, count)
│   └── fees.yaml                   # Default fee rules for providers
├── docs/                           # Documentation (this directory)
│   ├── ARCHITECTURE.md
│   ├── CONFIGURATION.md
│   ├── DATA_MODEL.md
│   ├── DEPENDENCIES.md
│   ├── DEPLOYMENT.md
│   ├── DEVELOPMENT_GUIDE.md
│   ├── GETTING_STARTED.md
│   ├── GLOSSARY.md
│   ├── INDEX.md
│   ├── MODULES/
│   ├── OPEN_QUESTIONS.md
│   ├── OVERVIEW.md
│   ├── PROJECT_STRUCTURE.md
│   ├── SECURITY.md
│   ├── TESTING.md
│   ├── TROUBLESHOOTING.md
│   └── DECISIONS/
├── providers/
│   └── fake.yaml                   # Example/fake provider for testing
├── pyproject.toml                  # Project metadata, dependencies, tool config
├── README.md                       # Project overview and quick start
├── SECURITY.md                     # Security policy
├── specs/
│   └── 001-price-compare-cart/     # Feature specification
│       ├── checklists/
│       ├── contracts/
│       ├── data-model.md
│       ├── plan.md
│       ├── quickstart.md
│       ├── research.md
│       ├── spec.md
│       └── tasks.md
├── src/
│   └── qcompare/
│       ├── __init__.py             # Public API exports
│       ├── __main__.py             # CLI entry point
│       ├── apply.py                # Plan apply engine
│       ├── compare.py              # Comparison orchestrator
│       ├── config.py               # User configuration loader
│       ├── errors.py               # Structured error system
│       ├── core/
│       │   ├── __init__.py
│       │   ├── fees.py             # Fee calculation engine
│       │   ├── matching.py         # Product matching engine
│       │   ├── models.py           # Pydantic domain models
│       │   ├── planner.py          # Plan generation engine
│       │   └── units.py            # Unit normalization engine
│       ├── drivers/
│       │   ├── __init__.py
│       │   ├── browser.py          # Browser transport (Playwright)
│       │   ├── cli.py              # CLI transport (subprocess)
│       │   ├── http.py             # HTTP transport (httpx + JSONPath)
│       │   └── mcp.py              # MCP transport (stdio/SSE + OAuth)
│       ├── interfaces/
│       │   ├── __init__.py
│       │   ├── cli.py              # Typer CLI commands
│       │   ├── mcp_entrypoint.py   # MCP server entry point
│       │   └── mcp_server.py       # MCP stdio server with tools
│       └── registry/
│           ├── __init__.py
│           ├── capability.py       # Capability check utilities
│           ├── loader.py           # Provider file loader
│           ├── schema.py           # Provider Pydantic schemas
│           ├── templates.py        # Provider file scaffolding
│           └── validation.py       # Provider file validation
└── tests/
    ├── __init__.py
    ├── conftest.py                 # pytest fixtures (if exists)
    ├── fixtures/
    │   ├── http_driver.py          # Test HTTP driver with recorded fixtures
    │   ├── recorded/               # Recorded provider responses
    │   │   ├── fake-cart_get.json
    │   │   ├── fake-fees.json
    │   │   ├── fake-search.json
    │   │   └── fake-serviceability.json
    │   └── search-only-provider.yaml
    ├── unit/
    │   ├── __init__.py
    │   ├── test_apply.py           # Apply engine unit tests (if exists)
    │   ├── test_brand_strict.py    # Brand strictness tests
    │   ├── test_cart_modes.py      # Cart replace/append mode tests
    │   ├── test_equivalences.py    # Product equivalence tests
    │   ├── test_fees.py            # Fee calculation tests
    │   ├── test_loader.py          # Provider loader tests
    │   ├── test_matching.py        # Product matching tests
    │   ├── test_planner.py         # Plan generation tests
    │   ├── test_plan_immutability.py # Plan immutability tests
    │   ├── test_scaffold.py        # Provider scaffold tests
    │   ├── test_serviceability.py  # Serviceability tests
    │   ├── test_units.py           # Unit normalization tests
    │   ├── test_validation.py      # Provider validation tests
    │   └── test_drift.py           # Price drift tests
    ├── integration/
    │   ├── __init__.py
    │   ├── test_apply.py           # Full apply flow integration tests
    │   ├── test_compare.py         # Comparison integration tests
    │   ├── test_locations.py       # Location management tests
    │   ├── test_plan.py            # Plan generation integration tests
    │   └── test_partial_provider.py # Search-only provider tests
    └── contract/
        ├── __init__.py
        └── test_provider_schema.py # Provider schema contract tests
```

## Key Directories Explained

### `src/qcompare/` - Main Package

| Subdirectory | Responsibility |
|--------------|----------------|
| `core/` | Domain logic: models, units, matching, fees, planning |
| `drivers/` | Transport implementations: HTTP, MCP, Browser, CLI |
| `interfaces/` | User interfaces: CLI (Typer), MCP Server |
| `registry/` | Provider management: loading, validation, schemas |

### `data/` - Static Data Files

| File | Purpose |
|------|---------|
| `units.yaml` | Weight/volume/count conversion rules for normalization |
| `fees.yaml` | Default fee rules (delivery, handling, thresholds) |

### `providers/` - Bundled Provider Examples

| File | Purpose |
|------|---------|
| `fake.yaml` | Test provider with all capabilities, used in CI/tests |

### `specs/` - Feature Specifications

Per Specify framework, each feature gets a directory with:
- `spec.md` - Feature specification with user stories
- `plan.md` - Implementation plan
- `tasks.md` - Task breakdown
- `data-model.md` - Entity definitions
- `quickstart.md` - User quickstart guide

### `tests/` - Test Suite

| Subdirectory | Purpose |
|--------------|---------|
| `unit/` | Fast, isolated unit tests with mocks |
| `integration/` | End-to-end tests with fake provider fixtures |
| `contract/` | Schema/contract validation tests |
| `fixtures/` | Test doubles and recorded responses |

### `.github/workflows/ci.yml` - CI Pipeline

Runs on push/PR to main:
1. Ruff linting
2. MyPy type checking
3. pytest (unit + integration)
4. pip-audit security scan

### Configuration Files

| File | Tool |
|------|------|
| `pyproject.toml` | Project metadata, dependencies, Ruff, MyPy, pytest config |
| `README.md` | Project overview |

## Module Dependencies

```mermaid
graph LR
    CLI[interfaces/cli.py] --> COMPARE[compare.py]
    CLI --> PLANNER[core/planner.py]
    CLI --> APPLY[apply.py]
    CLI --> CONFIG[config.py]
    CLI --> LOADER[registry/loader.py]

    MCP[interfaces/mcp_server.py] --> COMPARE
    MCP --> PLANNER
    MCP --> APPLY
    MCP --> CONFIG
    MCP --> LOADER

    COMPARE --> LOADER
    COMPARE --> UNITS[core/units.py]
    COMPARE --> MATCHING[core/matching.py]
    COMPARE --> FEES[core/fees.py]
    COMPARE --> DRIVERS[drivers/*]

    PLANNER --> MODELS[core/models.py]
    PLANNER --> FEES
    PLANNER --> CONFIG

    APPLY --> LOADER
    APPLY --> UNITS
    APPLY --> FEES
    APPLY --> DRIVERS
    APPLY --> CONFIG

    LOADER --> SCHEMA[registry/schema.py]
    LOADER --> VALIDATION[registry/validation.py]
    LOADER --> CAPABILITY[registry/capability.py]

    DRIVERS --> HTTP[drivers/http.py]
    DRIVERS --> MCP_DRV[drivers/mcp.py]
    DRIVERS --> BROWSER[drivers/browser.py]
    DRIVERS --> CLI_DRV[drivers/cli.py]
```

## Entry Points

| Script | Function | Purpose |
|--------|----------|---------|
| `qcompare` | `qcompare.interfaces.cli:app` | Main CLI |
| `qcompare-mcp-server` | `qcompare.interfaces.mcp_entrypoint:main` | MCP stdio server |

Defined in `pyproject.toml` under `[project.scripts]`.

## Adding New Code

### New Transport Driver
1. Create `src/qcompare/drivers/new_transport.py` implementing the standard async interface
2. Add factory function `create_new_transport_driver(provider: Provider)`
3. Register in `compare.py`, `apply.py`, `interfaces/mcp_server.py` in `_create_driver()`

### New Capability
1. Add to `Capability` enum in `core/models.py`
2. Add check function in `registry/capability.py`
3. Implement in all four drivers
4. Add to `get_supported_operations()`

### New CLI Command
1. Add function in `interfaces/cli.py` with `@app.command()` decorator
2. Add to appropriate Typer sub-app (`providers_app`, `locations_app`, etc.)

### New MCP Tool
1. Add to `_list_tools()` in `interfaces/mcp_server.py`
2. Add handler in `_call_tool()` dispatch
3. Implement `_tool_new_tool()` async function