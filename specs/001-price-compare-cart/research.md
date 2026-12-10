# Research: Phase 0 Findings

**Date**: 2026-12-10

All technical choices are specified by the user. This section resolves remaining ambiguities and documents best-practice decisions for the chosen stack.

---

## Decision: MCP OAuth 2.1 + PKCE for Provider Authentication

**Decision**: Use the official MCP Python SDK client with OAuth 2.1 + PKCE flow for remote MCP providers.

**Rationale**: Several Indian quick-commerce providers expose MCP endpoints that require OAuth 2.1. PKCE is required for public clients (CLI tools). The MCP SDK handles device authorization grant flow natively.

**Alternatives considered**:
- Direct OAuth without MCP: More complex, loses MCP standardization
- API key auth: Less secure, doesn't support refresh tokens

**Implementation note**: Tokens stored in `~/.config/qcompare/state/<provider>-tokens.json`. Never logged or written to provider files.

---

## Decision: Pydantic v2 for Provider Schema Validation

**Decision**: Define provider file schema as Pydantic v2 model with `model_json_schema()` to generate JSON Schema for external validation.

**Rationale**: Pydantic v2 provides:
- Runtime validation with clear error messages (FR-014)
- JSON Schema export for tooling (VS Code, AI agents)
- Discriminated unions for transport types
- Custom validators for allowlist checks

**Alternatives considered**:
- jsonschema directly: No Python-side validation, only JSON Schema
- Cerberus/Marshmallow: Less ecosystem integration, no JSON Schema generation

---

## Decision: RapidFuzz for Product Matching

**Decision**: Use RapidFuzz (Rust-backed fuzzy string matching) for initial product matching, with user-defined equivalences (matches.yaml) as exact overrides.

**Rationale**:
- RapidFuzz is fast (Rust core), memory-efficient
- Provides ratio, partial_ratio, token_sort_ratio for different match qualities
- Confidence scoring: ratio > 0.95 = exact match; 0.80-0.95 = flag for review; < 0.80 = no match

**Alternatives considered**:
- Levenshtein alone: Too slow for large catalogs
- NLP-based matching: Overkill for grocery items, adds model dependency

---

## Decision: Units.yaml for Normalization Data

**Decision**: Unit normalization rules (e.g., "500g" → 500 grams, "1 kg" → 1000 grams, "500 ml" → 500 ml) live in `data/units.yaml`, not in code.

**Rationale**: Constitution I (Data-Driven) and II (Declarative Only) — unit conversion is data, not logic. New units can be added without code changes.

**Structure**:
```yaml
# units.yaml excerpt
base_units: [grams, milliliters, count]
conversions:
  g: {to: grams, factor: 1}
  kg: {to: grams, factor: 1000}
  ml: {to: milliliters, factor: 1}
  l: {to: milliliters, factor: 1000}
  nos: {to: count, factor: 1}
  pcs: {to: count, factor: 1}
aliases:
  "500g pack": 500
  "1kg pack": 1000
```

---

## Decision: Playwright Persistent Profiles for Browser Transport

**Decision**: Use Playwright's `launch_persistent_context` for browser-based providers, storing profiles in `~/.config/qcompare/state/browser-profiles/<provider>/`.

**Rationale**:
- Persistent profiles maintain login sessions across runs (no re-login every time)
- Isolated per-provider — no cookie leakage between providers
- Constitution VII compliance — browser state is in user's home directory, not in provider files

**Alternatives considered**:
- Selenium: Slower, no built-in persistent profiles
- httpx only: Some providers require browser-based scraping

---

## Decision: Typer for CLI Framework

**Decision**: Use Typer for CLI command definition, with `--json` flag on all commands for machine-readable output.

**Rationale**:
- Typer is Python-native, auto-generates help and completion
- Natural fit for agent-first interface (Constitution VI)
- `--json` output uses `orjson` for speed

**Alternatives considered**:
- Click: More verbose, no built-in pydantic integration
- Argparse: Too low-level, no auto-help

---

## Decision: Fake Provider Design

**Decision**: Ship a fake provider (`providers/fake.yaml`) with recorded fixture responses for all capabilities: search, cart_get, cart_set, fees, serviceability.

**Rationale**: Constitution X requires test-first with recorded fixtures. The fake provider enables:
- Unit tests without network
- Integration tests that exercise the full compare → plan → apply flow
- Demo capability for new users

**Implementation**: Fake provider uses `transport: http` pointing to a local test server (or mocked responses in fixtures).

---

## Decision: Plan Immutability via Hash

**Decision**: Approved plans are serialized to JSON and hashed (SHA-256). The hash is stored alongside the plan. Any modification attempt produces a different hash, which the engine rejects.

**Rationale**: Constitution IV requires immutable plans. Hash-based immutability is simple and verifiable.

**Storage**: `~/.config/qcompare/state/plans/<plan_id>.json` with `plan_id` derived from hash prefix.

---

## Decision: Spike Scope — First Task

**Decision**: First implementation task is a spike proving OAuth 2.1 + PKCE authentication and search against one real MCP provider.

**Rationale**: This is the highest-risk unknown — if OAuth doesn't work, the MCP transport driver needs redesign. Proving this early de-risks the entire project.

**Success criteria for spike**:
1. Complete OAuth 2.1 + PKCE flow with a real MCP provider
2. Cache tokens in state directory
3. Call the provider's search tool and receive product results
4. Handle token refresh automatically

---

## Decision: Core vs. Driver Boundary

**Decision**: The boundary between "core" and "driver" code is defined as follows:

- **Core** (`src/qcompare/core/`, `src/qcompare/registry/`, `src/qcompare/compare.py`, `src/qcompare/apply.py`, `src/qcompare/config.py`): Contains generic logic that operates on Pydantic models without knowing about provider transport mechanisms. This includes: models, unit normalization, product matching, fee calculation, planning, comparison orchestration, apply engine, and config loading.

- **Driver** (`src/qcompare/drivers/`): Contains transport-specific code that communicates with providers. This includes: MCP stdio/remote clients, HTTP clients, Playwright browser automation, and CLI subprocess wrappers. Drivers are generic within their transport type (e.g., `mcp.py` handles any MCP provider) but must not contain logic specific to a single provider.

- **Retry logic**: Lives in core (`compare.py` orchestrates and retries across providers), not in drivers. Drivers expose a single `call()` method that raises on failure; the orchestrator decides retry policy.

- **Interfaces** (`src/qcompare/interfaces/`): CLI and MCP server entrypoints that wire core to user-facing output. Not drivers — they are the "presentation layer."

**Rationale**: Keeps provider-specific network code isolated while keeping retry/recovery logic in one place (the orchestrator). Aligns with Constitution I (Data-Driven Providers) — core never knows which provider it's talking to.

---

## Decision: Template Substitution Grammar

**Decision**: Provider `request_templates` use a restricted sandbox syntax:

- `{{item.name}}` — Field reference to the `GroceryItem` input (e.g., `{{item.name}}`, `{{item.brand}}`, `{{item.size}}`, `{{item.quantity}}`)
- `{{location.pincode}}` — Field reference to the `Location` input
- `{{location.address}}` — Per-provider address override (from `location.provider_addresses[provider_id]` or empty)
- `{{now}}` — Current ISO 8601 timestamp (for anti-caching purposes)

No arbitrary code execution. The template engine replaces only these known variables. If a template references an unknown variable, it is left as-is (not an error, but logged as a warning).

**Rationale**: Simple enough for AI agents to generate, safe enough to prevent code injection via provider files (Constitution II).

---

## Decision: Logging Format

**Decision**: Structured JSON logging to `~/.config/qcompare/qcompare.log` with fields: `timestamp`, `level`, `provider`, `action`, `duration_ms`. Default level: `INFO`. Enable `DEBUG` via `--verbose` CLI flag or `preferences.verbose: true` in config.yaml.

**Rationale**: Machine-parseable logs for debugging provider interactions. Aligns with Constitution VI (Agent-First Interface). Max log size: 10MB, rotated to `qcompare.log.1` (single rotation only).