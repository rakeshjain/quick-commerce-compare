# ADR-001: Declarative Provider Configuration

## Status
Accepted

## Date
2026-12-10

## Context
qcompare needs to support multiple quick-commerce providers (Blinkit, Zepto, BigBasket, etc.) with different APIs, authentication methods, and capabilities. Adding a new provider should not require code changes.

## Decision
Use declarative YAML files for provider configuration. Each provider is defined by a single YAML file specifying:
- Transport type (HTTP, MCP, Browser, CLI)
- Capabilities (search, serviceability, cart_get, cart_set, fees)
- Request templates with variable substitution
- Response mappings via JSONPath
- Fee overrides and rate limits

Providers are loaded from two directories with precedence:
1. User directory: `~/.config/qcompare/providers/` (high priority)
2. Bundled directory: `providers/` (low priority, examples)

Files ending in `.disabled.yaml` are excluded.

## Consequences

### Positive
- **Zero-code provider addition**: New providers via file drop only
- **AI-agent friendly**: Templates can be generated and filled by AI
- **Version control**: Provider configs tracked in git
- **Isolation**: Bad provider config doesn't break others
- **Testing**: Fake provider for CI without external dependencies

### Negative
- **Complexity**: YAML schema must handle all transport variations
- **Validation needed**: Invalid files must produce actionable errors
- **Learning curve**: Provider authors must understand schema

## Implementation
- `src/qcompare/registry/schema.py` - Pydantic models for validation
- `src/qcompare/registry/loader.py` - Loading with precedence
- `src/qcompare/registry/validation.py` - Actionable error messages
- `src/qcompare/registry/templates.py` - Scaffolding for new providers

## Related
- ADR-002: Transport Abstraction
- ADR-003: Immutable Plans