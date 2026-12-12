# Documentation Plan

## Project Overview
**qcompare** - Compare grocery prices across Indian quick-commerce providers and fill provider carts for manual checkout.

## Source Files to Document

### Core Modules (src/qcompare/)
| File | Purpose | Docs Target |
|------|---------|-------------|
| `__init__.py` | Public API exports | MODULES/core.md |
| `__main__.py` | Entry point | MODULES/core.md |
| `config.py` | User config loader | MODULES/config.md |
| `errors.py` | Structured error system | MODULES/errors.md |
| `compare.py` | Comparison orchestrator | MODULES/compare.md |
| `apply.py` | Plan apply engine | MODULES/apply.md |
| `core/models.py` | Pydantic data models | MODULES/models.md |
| `core/planner.py` | Plan generation engine | MODULES/planner.md |
| `core/matching.py` | Product matching engine | MODULES/matching.md |
| `core/units.py` | Unit normalization | MODULES/units.md |
| `core/fees.py` | Fee calculation | MODULES/fees.md |
| `registry/loader.py` | Provider file loader | MODULES/registry_loader.md |
| `registry/schema.py` | Provider schema (Pydantic) | MODULES/registry_schema.md |
| `registry/validation.py` | Provider file validation | MODULES/registry_validation.md |
| `registry/capability.py` | Capability checks | MODULES/registry_capability.md |
| `drivers/mcp.py` | MCP transport driver | MODULES/drivers_mcp.md |
| `drivers/http.py` | HTTP transport driver | MODULES/drivers_http.md |
| `drivers/browser.py` | Browser transport driver | MODULES/drivers_browser.md |
| `drivers/cli.py` | CLI transport driver | MODULES/drivers_cli.md |
| `interfaces/cli.py` | Typer CLI commands | MODULES/cli.md |
| `interfaces/mcp_server.py` | MCP stdio server | MODULES/mcp_server.md |

### Configuration & Data Files
| File | Purpose | Docs Target |
|------|---------|-------------|
| `data/units.yaml` | Unit conversion rules | CONFIGURATION.md |
| `data/fees.yaml` | Default fee rules | CONFIGURATION.md |
| `providers/fake.yaml` | Example provider | CONFIGURATION.md |

### Specifications
| File | Purpose | Docs Target |
|------|---------|-------------|
| `specs/001-price-compare-cart/spec.md` | Feature specification | OVERVIEW.md, ARCHITECTURE.md |
| `specs/001-price-compare-cart/data-model.md` | Data model | DATA_MODEL.md |
| `specs/001-price-compare-cart/plan.md` | Implementation plan | DEVELOPMENT_GUIDE.md |
| `specs/001-price-compare-cart/quickstart.md` | Quick start guide | GETTING_STARTED.md |

### Documentation to Create (Phase 3)

1. **README.md** (root) - Overview, features, quick start, links to all docs
2. **docs/OVERVIEW.md** - Purpose, goals, users, scope, tech stack, key concepts
3. **docs/ARCHITECTURE.md** - System diagram, components, layers, design patterns, data flow
4. **docs/GETTING_STARTED.md** - Prerequisites, installation, configuration, running locally
5. **docs/CONFIGURATION.md** - Every env var, config file, flag with type, default, purpose, example
6. **docs/PROJECT_STRUCTURE.md** - Annotated directory tree with responsibilities
7. **docs/MODULES/** - One file per module/package (18 files)
8. **docs/API_REFERENCE.md** - Every endpoint, command, public function with params, returns, errors
9. **docs/DATA_MODEL.md** - Schemas, entities, relationships (ER diagram), migrations, validation
10. **docs/DEVELOPMENT_GUIDE.md** - Workflow, coding conventions, branching, adding features
11. **docs/TESTING.md** - Test strategy, running tests, fixtures, coverage, writing tests
12. **docs/DEPLOYMENT.md** - Build, CI/CD, environments, infrastructure, release, rollback
13. **docs/SECURITY.md** - Auth, authorization, secrets, input validation, known risks
14. **docs/OBSERVABILITY.md** - Logging, metrics, monitoring, error handling
15. **docs/TROUBLESHOOTING.md** - Common errors, causes, fixes
16. **docs/DEPENDENCIES.md** - Major dependencies, why used, where
17. **docs/GLOSSARY.md** - Domain terms and project-specific jargon
18. **docs/DECISIONS/** - ADR-style records for major architectural choices
19. **docs/TECH_DEBT_AND_RISKS.md** - Code smells, TODOs, fragile areas, missing tests
20. **docs/OPEN_QUESTIONS.md** - Unverified items from code review
21. **docs/INDEX.md** - Table of contents linking all documents

### Areas Not Yet Covered by Tests/Code
- OAuth 2.1 + PKCE flow in MCP driver (NotImplementedError)
- Browser transport for production (headless=False)
- Real provider integrations (only fake provider tested)
- Logging to ~/.config/qcompare/qcompare.log (spec mentions but not implemented)
- MCP server entrypoint wiring (referenced but may need verification)
- Plan cleanup on `qcompare plan` run (FR-035 mentioned but cleanup_old_plans only called manually)

---

**Note**: This plan was created during Phase 1 (Discovery). Phase 2 will execute the plan and produce all documents under `/docs`.