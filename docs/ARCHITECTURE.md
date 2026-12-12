# Architecture

## System Diagram

```mermaid
graph TB
    subgraph "User Interfaces"
        CLI[Typer CLI\nqcompare]
        MCP[MCP stdio Server\nqcompare-mcp-server]
    end

    subgraph "Core Orchestration"
        COMPARE[ComparisonOrchestrator\ncompare.py]
        PLANNER[PlanGenerator\nplanner.py]
        APPLY[ApplyEngine\napply.py]
    end

    subgraph "Core Domain Logic"
        UNITS[UnitNormalizer\nunits.py]
        MATCHING[ProductMatcher\nmatching.py]
        FEES[FeeCalculator\nfees.py]
        MODELS[Pydantic Models\nmodels.py]
    end

    subgraph "Provider Registry"
        LOADER[ProviderLoader\nloader.py]
        SCHEMA[Provider Schema\nschema.py]
        VALIDATION[Validation\nvalidation.py]
        CAPABILITY[Capability Checks\ncapability.py]
    end

    subgraph "Transport Drivers"
        HTTP[HTTP Driver\nhttp.py]
        MCP_DRV[MCP Driver\nmcp.py]
        BROWSER[Browser Driver\nbrowser.py]
        CLI_DRV[CLI Driver\ncli.py]
    end

    subgraph "Configuration"
        CONFIG[Config Loader\nconfig.py]
        LOCATIONS[Locations]
        PREFERENCES[Preferences]
        EQUIVALENCES[Product Equivalences]
        PLANS[Plan Storage]
    end

    subgraph "External"
        PROVIDERS[Provider APIs\nMCP Servers\nWeb Sites\nCLI Tools]
    end

    CLI --> COMPARE
    CLI --> PLANNER
    CLI --> APPLY
    CLI --> CONFIG
    CLI --> LOADER

    MCP --> COMPARE
    MCP --> PLANNER
    MCP --> APPLY
    MCP --> CONFIG
    MCP --> LOADER

    COMPARE --> LOADER
    COMPARE --> UNITS
    COMPARE --> MATCHING
    COMPARE --> FEES
    COMPARE --> HTTP
    COMPARE --> MCP_DRV
    COMPARE --> BROWSER
    COMPARE --> CLI_DRV

    PLANNER --> MODELS
    PLANNER --> FEES
    PLANNER --> CONFIG

    APPLY --> LOADER
    APPLY --> UNITS
    APPLY --> FEES
    APPLY --> HTTP
    APPLY --> MCP_DRV
    APPLY --> BROWSER
    APPLY --> CLI_DRV
    APPLY --> CONFIG

    LOADER --> SCHEMA
    LOADER --> VALIDATION
    LOADER --> CAPABILITY

    HTTP --> PROVIDERS
    MCP_DRV --> PROVIDERS
    BROWSER --> PROVIDERS
    CLI_DRV --> PROVIDERS

    CONFIG --> LOCATIONS
    CONFIG --> PREFERENCES
    CONFIG --> EQUIVALENCES
    CONFIG --> PLANS
```

## Component Layers

### 1. Interface Layer
- **CLI** (`src/qcompare/interfaces/cli.py`): Typer-based command-line interface with Rich output
- **MCP Server** (`src/qcompare/interfaces/mcp_server.py`): stdio MCP server exposing all functionality as tools

### 2. Orchestration Layer
- **ComparisonOrchestrator** (`src/qcompare/compare.py`): Coordinates parallel search across providers, normalizes prices, calculates fees
- **PlanGenerator** (`src/qcompare/core/planner.py`): Generates single-provider and split-provider plans, applies recommendation logic
- **ApplyEngine** (`src/qcompare/apply.py`): Executes approved plans, re-verifies prices, reports drift, updates carts

### 3. Domain Logic Layer
- **UnitNormalizer** (`src/qcompare/core/units.py`): Normalizes all quantities to base units (grams, milliliters, count) using `data/units.yaml`
- **ProductMatcher** (`src/qcompare/core/matching.py`): Fuzzy matching with RapidFuzz, supports equivalences and brand strictness
- **FeeCalculator** (`src/qcompare/core/fees.py`): Calculates delivery, handling, small cart fees using `data/fees.yaml` + provider overrides
- **Models** (`src/qcompare/core/models.py`): Pydantic v2 models for all domain entities

### 4. Provider Registry Layer
- **ProviderLoader** (`src/qcompare/registry/loader.py`): Loads providers from bundled (`providers/`) and user (`~/.config/qcompare/providers/`) directories
- **Schema** (`src/qcompare/registry/schema.py`): Pydantic models for provider file validation and JSON Schema generation
- **Validation** (`src/qcompare/registry/validation.py`): Validates provider files with actionable errors
- **Capability** (`src/qcompare/registry/capability.py`): Utility functions for capability checks

### 5. Transport Layer
- **HTTP Driver** (`src/qcompare/drivers/http.py`): Generic REST client with JSONPath extraction, variable substitution, rate limiting
- **MCP Driver** (`src/qcompare/drivers/mcp.py`): MCP client supporting stdio and remote SSE with OAuth 2.1 + PKCE
- **Browser Driver** (`src/qcompare/drivers/browser.py`): Playwright automation with persistent profiles, action sequences
- **CLI Driver** (`src/qcompare/drivers/cli.py`): Subprocess execution with variable substitution, JSON parsing

### 6. Configuration Layer
- **Config Loader** (`src/qcompare/config.py`): Loads/saves user config from `~/.config/qcompare/config.yaml` and `matches.yaml`
- Manages locations, preferences, product equivalences, and plan storage

## Data Flow

### Price Comparison Flow

```mermaid
sequenceDiagram
    participant User
    participant CLI/MCP
    participant Orchestrator
    participant Loader
    participant Driver
    participant Matcher
    participant Normalizer
    participant FeeCalc

    User->>CLI/MCP: compare --item "Milk 1L" --item "Bread 400g"
    CLI/MCP->>Orchestrator: compare_prices(items, location)
    Orchestrator->>Loader: load_enabled_providers()
    Loader-->>Orchestrator: List[Provider]
    loop For each provider (parallel)
        Orchestrator->>Driver: create_driver(provider)
        Driver-->>Orchestrator: TransportDriver
        loop For each item
            Orchestrator->>Driver: search_products(query, pincode)
            Driver-->>Orchestrator: Raw product list
            Orchestrator->>Matcher: match(item, products)
            Matcher-->>Orchestrator: MatchResult
            Orchestrator->>Normalizer: normalize(size)
            Normalizer-->>Orchestrator: NormalizedUnit
            Orchestrator->>Normalizer: unit_price(price, size)
            Normalizer-->>Orchestrator: unit_price
            Orchestrator->>Orchestrator: Create PriceQuote
        end
        Orchestrator->>FeeCalc: calculate(provider, subtotal)
        FeeCalc-->>Orchestrator: FeeBreakdown
        Orchestrator->>Orchestrator: Create Basket
    end
    Orchestrator-->>CLI/MCP: List[Basket]
    CLI/MCP-->>User: Formatted table / JSON
```

### Plan Generation Flow

```mermaid
sequenceDiagram
    participant User
    participant CLI/MCP
    participant Orchestrator
    participant Planner
    participant Config

    User->>CLI/MCP: plan --item "Milk 1L" --approve
    CLI/MCP->>Orchestrator: compare_prices(items, location)
    Orchestrator-->>CLI/MCP: List[Basket]
    CLI/MCP->>Config: load_preferences()
    Config-->>CLI/MCP: Preference
    CLI/MCP->>Planner: generate_plans(baskets)
    Planner->>Planner: _generate_single_provider_plan()
    Planner->>Planner: _generate_split_plan()
    Planner->>Planner: _apply_recommendation()
    Planner-->>CLI/MCP: List[Plan]
    alt --approve flag
        CLI/MCP->>Plan: mark_approved()
        CLI/MCP->>Config: save_plan(plan)
    end
    CLI/MCP-->>User: Plan details with recommendation
```

### Plan Apply Flow

```mermaid
sequenceDiagram
    participant User
    participant CLI/MCP
    participant ApplyEngine
    participant Loader
    participant Driver
    participant Normalizer
    participant FeeCalc
    participant Config

    User->>CLI/MCP: apply <plan-id> --approve
    CLI/MCP->>Config: load_plan(plan_id)
    Config-->>CLI/MCP: Plan
    alt Plan not approved
        CLI/MCP->>Plan: mark_approved()
        CLI/MCP->>Config: save_plan(plan)
    end
    CLI/MCP->>ApplyEngine: apply_plan(plan_id, location)
    ApplyEngine->>Loader: get_enabled_provider(basket.provider_id)
    loop For each basket in plan
        ApplyEngine->>Driver: create_driver(provider)
        Driver-->>ApplyEngine: TransportDriver
        alt REPLACE mode
            ApplyEngine->>Driver: get_cart()
            Driver-->>ApplyEngine: Existing cart items
        end
        loop For each quote in basket
            ApplyEngine->>Driver: search_products(matched_name, pincode)
            Driver-->>ApplyEngine: Current product data
            ApplyEngine->>Normalizer: normalize(current_size)
            Normalizer-->>ApplyEngine: NormalizedUnit
            ApplyEngine->>ApplyEngine: Calculate price drift
            ApplyEngine->>Driver: set_cart(item, mode)
            Driver-->>ApplyEngine: Updated cart
        end
        ApplyEngine->>Driver: get_cart()
        Driver-->>ApplyEngine: Final cart
    end
    ApplyEngine->>Config: save_plan(plan)  # status = APPLIED
    ApplyEngine-->>CLI/MCP: Dict[provider_id, ApplyResult]
    CLI/MCP-->>User: Success/failure per provider with drift report
```

## Key Design Patterns

### 1. Strategy Pattern - Transport Drivers
Each transport (HTTP, MCP, Browser, CLI) implements the same async interface:
```python
async def search_products(query, pincode, address) -> list[dict]
async def check_serviceability(pincode, address) -> dict
async def get_cart() -> dict
async def set_cart(items, mode) -> dict
async def get_fees(items, pincode) -> dict
```
Factory functions (`create_http_driver`, `create_mcp_driver`, etc.) return the appropriate driver.

### 2. Pipeline Pattern - Comparison Orchestration
```
Load Providers → Filter by Serviceability → Parallel Search → Match Products → Normalize Units → Calculate Fees → Build Baskets
```
Each stage transforms data and passes to the next.

### 3. Immutable Plan Pattern
- Plans have a content hash computed on creation
- `verify_immutable()` checks hash matches current content
- State transitions: DRAFT → APPROVED → APPLIED (one-way)
- `mark_approved()` and `mark_applied()` enforce valid transitions

### 4. Graceful Degradation
- Provider failures don't block other providers
- `asyncio.gather(*tasks, return_exceptions=True)` collects all results
- Failed providers return `Basket` with `serviceable=False` and error notes
- If all providers fail: structured error `all_providers_failed`

### 5. Configuration Precedence
```
User config (~/.config/qcompare/) > Bundled config (providers/) > Defaults
```
Same for provider files: user directory takes precedence over bundled for duplicate IDs.

### 6. Provenance Enforcement
Every `PriceQuote` must have `provider_id` and `fetched_at`. `ComparisonOrchestrator.enforce_provenance()` rejects quotes without both.

## Critical Data Structures

### Provider (from models.py)
```python
class Provider(BaseModel):
    id: str                          # lowercase, hyphens only
    display_name: str
    transport: TransportType         # MCP | HTTP | BROWSER | CLI
    capabilities: list[Capability]   # SEARCH, SERVICEABILITY, CART_GET, CART_SET, FEES
    allowlist: list[str]             # Allowed tools/endpoints
    request_templates: dict          # Per-capability request templates
    response_mappings: dict          # JSONPath/field mappings
    cart_mode: CartMode              # APPEND | REPLACE
    rate_limit_seconds: int          # >= 5
    serves_pincodes: list[str]       # Empty = all
    currency: Currency               # INR | USD
    fee_overrides: dict              # Overrides for default fees
    status: ProviderStatus           # ENABLED | DISABLED | ERROR
```

### Plan (from models.py)
```python
class Plan(BaseModel):
    plan_id: str                     # UUID prefix (8 chars)
    variant: PlanVariant             # SINGLE_PROVIDER | SPLIT_PER_ITEM
    baskets: list[Basket]
    recommended: bool
    savings_vs_next_best: float
    total_items: int
    total_cost: float
    status: PlanStatus               # DRAFT | APPROVED | APPLIED | EXPIRED
    created_at: datetime
    approved_at: datetime | None
    applied_at: datetime | None
    stale_after_minutes: int = 15
    max_retention_days: int = 7
    hash: str                        # SHA-256 of plan content
```

### Basket (from models.py)
```python
class Basket(BaseModel):
    provider_id: str
    provider_name: str
    items: list[PriceQuote]
    fees: FeeBreakdown | None
    serviceable: bool
    serviceability_notes: str | None
    manual_add_needed: bool          # No cart_set capability
    fetched_at: datetime
```

## Concurrency Model

- **Comparison**: All providers searched in parallel via `asyncio.gather`
- **Per-provider**: Items searched sequentially (rate limited)
- **Apply**: Providers processed sequentially; items within provider sequential
- **Rate limiting**: Per-driver async lock with configurable minimum interval

## Error Handling Strategy

1. **Structured Errors**: All errors use `ApplyError` with `ErrorCode`, `message`, `remediation`, optional `details`
2. **Graceful Provider Failure**: Individual provider errors don't stop comparison
3. **Validation Errors**: Caught at config/provider load time with actionable messages
4. **Transport Errors**: Wrapped in `ApplyError` with provider context
5. **Apply Errors**: Per-provider results with `success` flag, `items_added`, `items_failed`, `price_drift_records`

## Security Boundaries

```
┌─────────────────────────────────────────────────────┐
│                    User Space                        │
│  ~/.config/qcompare/                                 │
│  ├── config.yaml          (locations, preferences)  │
│  ├── matches.yaml         (product equivalences)    │
│  ├── state/secrets/       (OAuth tokens, API keys)  │
│  ├── state/plans/         (approved plans)          │
│  └── browser_profiles/    (Playwright profiles)     │
└─────────────────────────────────────────────────────┘
                              │
                              ▼ (file permissions 600/700)
┌─────────────────────────────────────────────────────┐
│                  Application                         │
│  - No secrets in logs/errors                         │
│  - Allowlist enforcement per provider                │
│  - Rate limiting (≥5s default)                       │
│  - Pydantic validation on all inputs                 │
└─────────────────────────────────────────────────────┘
                              │
                              ▼ (TLS for HTTP)
┌─────────────────────────────────────────────────────┐
│              External Providers                      │
│  - MCP servers (stdio/SSE)                           │
│  - HTTP APIs (REST)                                  │
│  - Web sites (browser automation)                    │
│  - CLI tools (subprocess)                            │
└─────────────────────────────────────────────────────┘
```

## Extension Points

1. **New Provider**: Drop YAML file in `~/.config/qcompare/providers/`
2. **New Transport**: Implement driver with standard interface, add to `_create_driver()`
3. **New Capability**: Add to `Capability` enum, add check in `capability.py`, implement in drivers
4. **Custom Fee Rules**: Override in provider file `fee_overrides`
5. **Product Equivalences**: Add via `qcompare matches add` or edit `matches.yaml`