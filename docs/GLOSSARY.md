# Glossary

## Domain Terms

| Term | Definition |
|------|------------|
| **Quick-commerce** | Ultra-fast delivery (10-30 min) grocery/apps in India (Blinkit, Zepto, BigBasket, etc.) |
| **Provider** | A quick-commerce platform integrated via declarative YAML configuration |
| **Grocery List** | User's shopping list: items with name, optional brand, size, quantity |
| **Price Quote** | Normalized price from a provider for a specific item (unit price, pack size, confidence) |
| **Basket** | Collection of price quotes from a single provider with calculated fees |
| **Plan** | Immutable shopping strategy: single-provider or split-per-item with recommendation |
| **Unit Normalization** | Converting all quantities to base units (grams, milliliters, count) for fair comparison |
| **Product Matching** | Fuzzy matching user items to provider catalog using RapidFuzz |
| **Product Equivalence** | User-defined mapping of same product across providers (e.g., Amul butter on Blinkit = Amul butter on Zepto) |
| **Brand Strictness** | Preference to only match exact brand, not substitutes |
| **Serviceability** | Whether a provider delivers to a given pincode |
| **Cart Mode** | How items are added: APPEND (add to existing) or REPLACE (clear then add) |
| **Price Drift** | Price change between plan generation and apply time (>10% flagged) |
| **Stale Plan** | Approved plan older than 15 minutes (configurable) |

## Technical Terms

| Term | Definition |
|------|------------|
| **MCP** | Model Context Protocol - standard for AI tool integration |
| **Transport** | Communication mechanism: HTTP, MCP, Browser, CLI |
| **Capability** | Provider operation: serviceability, search, cart_get, cart_set, fees |
| **Allowlist** | Per-provider list of permitted endpoints/tools |
| **Rate Limit** | Minimum delay between requests to a provider (≥5s) |
| **JSONPath** | Query language for extracting data from JSON responses |
| **Pydantic** | Data validation library using Python type hints |
| **Typer** | CLI framework built on Click with Rich support |
| **Playwright** | Browser automation library for web scraping |
| **RapidFuzz** | Fast fuzzy string matching library |
| **Structured Error** | JSON error format with code, message, remediation |

## File Types

| Extension | Purpose |
|-----------|---------|
| `.yaml` / `.yml` | Provider files, config, equivalences |
| `.json` | Plan files, recorded fixtures, MCP protocol |
| `.disabled.yaml` | Disabled provider files (excluded from loading) |

## Directories

| Path | Purpose |
|------|---------|
| `providers/` | Bundled provider examples (low priority) |
| `~/.config/qcompare/providers/` | User provider files (high priority) |
| `~/.config/qcompare/config.yaml` | Locations and preferences |
| `~/.config/qcompare/matches.yaml` | Product equivalences |
| `~/.config/qcompare/state/plans/` | Approved plans |
| `~/.config/qcompare/state/secrets/` | API keys, OAuth tokens |
| `~/.config/qcompare/browser_profiles/` | Playwright persistent contexts |
| `data/units.yaml` | Unit conversion rules |
| `data/fees.yaml` | Default fee rules |

## Enums

| Enum | Values |
|------|--------|
| TransportType | MCP, HTTP, BROWSER, CLI |
| Capability | SERVICEABILITY, SEARCH, CART_GET, CART_SET, FEES |
| CartMode | APPEND, REPLACE |
| ProviderStatus | ENABLED, DISABLED, ERROR |
| MatchConfidence | EXACT, NEEDS_REVIEW, NO_MATCH |
| PlanStatus | DRAFT, APPROVED, APPLIED, EXPIRED |
| PlanVariant | SINGLE_PROVIDER, SPLIT_PER_ITEM |
| Currency | INR, USD |

## Error Codes

| Category | Codes |
|----------|-------|
| Provider File | PROVIDER_FILE_NOT_FOUND, PROVIDER_FILE_INVALID, PROVIDER_FILE_TOO_LARGE, PROVIDER_DUPLICATE_ID |
| Provider Capability | PROVIDER_DISABLED, PROVIDER_NOT_SERVING, PROVIDER_MISSING_CAPABILITY |
| Auth/Transport | AUTH_LOGIN_EXPIRED, AUTH_TOKEN_REFRESH_FAILED, AUTH_PROVIDER_DOWN, TRANSPORT_* |
| Validation | VALIDATION_EMPTY_GROCERY_LIST, VALIDATION_INVALID_PINCODE, VALIDATION_PLAN_* |
| Apply | APPLY_CART_REPLACED, APPLY_PARTIAL_SUCCESS, APPLY_PRICE_DRIFT, APPLY_RATE_LIMITED |
| Config | CONFIG_NOT_FOUND, CONFIG_INVALID, CONFIG_PERMISSION_DENIED |

## Abbreviations

| Abbreviation | Full Form |
|--------------|-----------|
| MCP | Model Context Protocol |
| API | Application Programming Interface |
| CLI | Command Line Interface |
| UI | User Interface |
| AI | Artificial Intelligence |
| JSON | JavaScript Object Notation |
| YAML | YAML Ain't Markup Language |
| HTTP | Hypertext Transfer Protocol |
| TLS | Transport Layer Security |
| OAuth | Open Authorization |
| PKCE | Proof Key for Code Exchange |
| SSE | Server-Sent Events |
| ETA | Estimated Time of Arrival |
| SKU | Stock Keeping Unit |
| PIN | Postal Index Number (Indian pincode) |