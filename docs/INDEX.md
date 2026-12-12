# Documentation Index

## Quick Links

| Category | Document | Description |
|----------|----------|-------------|
| **Start Here** | [README.md](../README.md) | Project overview, features, quick start |
| **Start Here** | [GETTING_STARTED.md](GETTING_STARTED.md) | Installation, configuration, first run |
| **Reference** | [CONFIGURATION.md](CONFIGURATION.md) | All config files, env vars, CLI flags |
| **Reference** | [API_REFERENCE.md](API_REFERENCE.md) | Python API, CLI commands, MCP tools |
| **Reference** | [DATA_MODEL.md](DATA_MODEL.md) | Schemas, entities, relationships |
| **Architecture** | [OVERVIEW.md](OVERVIEW.md) | Purpose, goals, tech stack, key concepts |
| **Architecture** | [ARCHITECTURE.md](ARCHITECTURE.md) | System diagram, components, data flow |
| **Architecture** | [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) | Directory tree with responsibilities |
| **Development** | [DEVELOPMENT_GUIDE.md](DEVELOPMENT_GUIDE.md) | Workflow, conventions, adding features |
| **Development** | [TESTING.md](TESTING.md) | Test strategy, running tests, fixtures |
| **Operations** | [DEPLOYMENT.md](DEPLOYMENT.md) | Build, CI/CD, release process |
| **Operations** | [SECURITY.md](SECURITY.md) | Auth, secrets, threat model |
| **Operations** | [OBSERVABILITY.md](OBSERVABILITY.md) | Logging, metrics, monitoring |
| **Operations** | [TROUBLESHOOTING.md](TROUBLESHOOTING.md) | Common errors, causes, fixes |
| **Reference** | [DEPENDENCIES.md](DEPENDENCIES.md) | Major dependencies and rationale |
| **Reference** | [GLOSSARY.md](GLOSSARY.md) | Domain terms and jargon |
| **Decisions** | [DECISIONS/](DECISIONS/) | Architectural decision records |
| **Maintenance** | [TECH_DEBT_AND_RISKS.md](TECH_DEBT_AND_RISKS.md) | Code smells, TODOs, fragile areas |
| **Maintenance** | [OPEN_QUESTIONS.md](OPEN_QUESTIONS.md) | Unverified items from code review |

## Module Documentation

| Module | Document | Description |
|--------|----------|-------------|
| Core | [MODULES/core.md](MODULES/core.md) | Public API exports, entry point |
| Core | [MODULES/models.md](MODULES/models.md) | Pydantic domain models |
| Core | [MODULES/compare.md](MODULES/compare.md) | Comparison orchestrator |
| Core | [MODULES/apply.md](MODULES/apply.md) | Plan apply engine |
| Core | [MODULES/planner.md](MODULES/planner.md) | Plan generation engine |
| Core | [MODULES/matching.md](MODULES/matching.md) | Product matching engine |
| Core | [MODULES/units.md](MODULES/units.md) | Unit normalization |
| Core | [MODULES/fees.md](MODULES/fees.md) | Fee calculation |
| Core | [MODULES/config.md](MODULES/config.md) | User configuration loader |
| Core | [MODULES/errors.md](MODULES/errors.md) | Structured error system |
| Registry | [MODULES/registry_loader.md](MODULES/registry_loader.md) | Provider file loader |
| Registry | [MODULES/registry_schema.md](MODULES/registry_schema.md) | Provider Pydantic schemas |
| Registry | [MODULES/registry_validation.md](MODULES/registry_validation.md) | Provider file validation |
| Registry | [MODULES/registry_capability.md](MODULES/registry_capability.md) | Capability check utilities |
| Drivers | [MODULES/drivers_http.md](MODULES/drivers_http.md) | HTTP transport driver |
| Drivers | [MODULES/drivers_mcp.md](MODULES/drivers_mcp.md) | MCP transport driver |
| Drivers | [MODULES/drivers_browser.md](MODULES/drivers_browser.md) | Browser transport driver |
| Drivers | [MODULES/drivers_cli.md](MODULES/drivers_cli.md) | CLI transport driver |
| Interfaces | [MODULES/cli.md](MODULES/cli.md) | Typer CLI commands |
| Interfaces | [MODULES/mcp_server.md](MODULES/mcp_server.md) | MCP stdio server |

## Decision Records

| ADR | Title | Status |
|-----|-------|--------|
| [001](DECISIONS/001-declarative-providers.md) | Declarative Provider Configuration | Accepted |
| [002](DECISIONS/002-transport-abstraction.md) | Transport Abstraction Layer | Accepted |
| [003](DECISIONS/003-immutable-plans.md) | Immutable Approved Plans | Accepted |
| [004](DECISIONS/004-price-drift-detection.md) | Price Drift Detection at Apply Time | Accepted |
| [005](DECISIONS/005-no-checkout.md) | No Checkout/Payment Code Paths | Accepted |

## External Documentation

| Document | Location |
|----------|----------|
| Provider Authoring Guide | [docs/provider-authoring.md](../docs/provider-authoring.md) |
| Feature Specification | [specs/001-price-compare-cart/spec.md](../specs/001-price-compare-cart/spec.md) |
| Data Model (Spec) | [specs/001-price-compare-cart/data-model.md](../specs/001-price-compare-cart/data-model.md) |
| Quickstart (Spec) | [specs/001-price-compare-cart/quickstart.md](../specs/001-price-compare-cart/quickstart.md) |
| Security Policy | [SECURITY.md](../SECURITY.md) |

## Navigation by Task

### I want to...
- **Install and run** → [GETTING_STARTED.md](GETTING_STARTED.md)
- **Add a provider** → [CONFIGURATION.md](CONFIGURATION.md#provider-files) + [Provider Authoring Guide](../docs/provider-authoring.md)
- **Understand the architecture** → [ARCHITECTURE.md](ARCHITECTURE.md)
- **Use the Python API** → [API_REFERENCE.md](API_REFERENCE.md#public-python-api)
- **Use the CLI** → [API_REFERENCE.md](API_REFERENCE.md#cli-commands)
- **Use the MCP server** → [API_REFERENCE.md](API_REFERENCE.md#mcp-tools) + [MODULES/mcp_server.md](MODULES/mcp_server.md)
- **Configure locations/preferences** → [CONFIGURATION.md](CONFIGURATION.md#user-config-configyaml)
- **Add product equivalences** → [CONFIGURATION.md](CONFIGURATION.md#product-equivalences-matchesyaml)
- **Debug a failing comparison** → [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- **Contribute code** → [DEVELOPMENT_GUIDE.md](DEVELOPMENT_GUIDE.md)
- **Run tests** → [TESTING.md](TESTING.md)
- **Deploy/release** → [DEPLOYMENT.md](DEPLOYMENT.md)
- **Understand security model** → [SECURITY.md](SECURITY.md)
- **Find a term definition** → [GLOSSARY.md](GLOSSARY.md)
- **See architectural decisions** → [DECISIONS/](DECISIONS/)
- **Check known issues** → [TECH_DEBT_AND_RISKS.md](TECH_DEBT_AND_RISKS.md) + [OPEN_QUESTIONS.md](OPEN_QUESTIONS.md)

## File Map

```
docs/
├── INDEX.md                      # This file
├── README.md                     # (root) Project overview
├── OVERVIEW.md                   # Purpose, goals, tech stack
├── ARCHITECTURE.md               # System design, data flow
├── GETTING_STARTED.md            # Installation, first run
├── CONFIGURATION.md              # All config reference
├── PROJECT_STRUCTURE.md          # Directory tree
├── MODULES/
│   ├── core.md                   # Public API, entry point
│   ├── models.md                 # Domain models
│   ├── compare.md                # Comparison orchestrator
│   ├── apply.md                  # Apply engine
│   ├── planner.md                # Plan generator
│   ├── matching.md               # Product matcher
│   ├── units.md                  # Unit normalizer
│   ├── fees.md                   # Fee calculator
│   ├── config.md                 # Config loader
│   ├── errors.md                 # Error system
│   ├── registry_loader.md        # Provider loader
│   ├── registry_schema.md        # Provider schemas
│   ├── registry_validation.md    # Provider validation
│   ├── registry_capability.md    # Capability checks
│   ├── drivers_http.md           # HTTP driver
│   ├── drivers_mcp.md            # MCP driver
│   ├── drivers_browser.md        # Browser driver
│   ├── drivers_cli.md            # CLI driver
│   ├── cli.md                    # CLI interface
│   └── mcp_server.md             # MCP server
├── API_REFERENCE.md              # Complete API reference
├── DATA_MODEL.md                 # Entities, relationships
├── DEVELOPMENT_GUIDE.md          # Dev workflow
├── TESTING.md                    # Test guide
├── DEPLOYMENT.md                 # Build, CI/CD, release
├── SECURITY.md                   # Security guide
├── OBSERVABILITY.md              # Logging, metrics
├── TROUBLESHOOTING.md            # Error solutions
├── DEPENDENCIES.md               # Dependency list
├── GLOSSARY.md                   # Terminology
├── DECISIONS/
│   ├── 001-declarative-providers.md
│   ├── 002-transport-abstraction.md
│   ├── 003-immutable-plans.md
│   ├── 004-price-drift-detection.md
│   └── 005-no-checkout.md
├── TECH_DEBT_AND_RISKS.md        # Code smells, risks
└── OPEN_QUESTIONS.md             # Unverified items
```