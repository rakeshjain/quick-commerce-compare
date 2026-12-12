# Security Guide

## Security Policy

See [SECURITY.md](../SECURITY.md) for vulnerability reporting and supported versions.

## Threat Model

| Threat | Impact | Mitigation |
|--------|--------|------------|
| Credential leakage | High | Secrets stored in 600 files, never in logs/errors |
| Unauthorized API access | Medium | Allowlist per provider, only declared capabilities |
| Rate limiting abuse | Low | Per-provider configurable delays (≥5s default) |
| Data injection | Medium | JSONPath extraction, Pydantic validation on all inputs |
| MITM on HTTP | High | TLS required for all HTTP transports |
| OAuth token theft | High | Tokens cached with 600 permissions, PKCE flow |

## Security Features

### 1. No Checkout/Payment Code Paths
**Constitution III** explicitly prohibits any order placement code:
- `apply_plan()` only adds items to carts
- No payment processing, no order submission
- User manually completes checkout in provider app

### 2. Structured Error Handling
All errors use `ApplyError` with:
- `error_code`: Machine-readable
- `message`: Human-readable
- `remediation`: Actionable fix
- **No secrets in error messages** - provider_id, item_name only

### 3. Secrets Management
```
~/.config/qcompare/state/secrets/
├── blinkit_api_key          # 600 permissions
├── zepto_client_id
├── zepto_client_secret
└── ...
```

- Referenced in templates as `{{secrets.key}}`
- Never logged, never in test fixtures
- File permissions enforced on write

### 4. Allowlist Enforcement
Per-provider allowlist restricts accessible endpoints/tools:
```yaml
allowlist: ["search", "cart_get", "cart_set"]  # Only these allowed
```
- HTTP: template name must be in allowlist
- MCP: tool name must be in allowlist
- CLI: template name must be in allowlist

### 5. Rate Limiting
Per-driver async lock with configurable minimum interval:
```python
rate_limit_seconds: 5  # Minimum 5 seconds between requests
```
- Default: 5 seconds (configurable, min 5)
- Enforced in HTTP, MCP, Browser, CLI drivers

### 6. Input Validation
Pydantic v2 models with strict validation:
- All CLI inputs validated via Typer + Pydantic
- Provider files validated on load
- MCP tool inputs validated via JSON Schema
- JSONPath extraction with fallback handling

### 7. File Permissions
All config directories/files created with restrictive permissions:
```python
os.chmod(CONFIG_DIR, 0o700)
os.chmod(STATE_DIR, 0o700)
os.chmod(PLANS_DIR, 0o700)
os.chmod(CONFIG_FILE, 0o600)
os.chmod(MATCHES_FILE, 0o600)
os.chmod(plan_file, 0o600)
```

## Data Flow Security

```
User Input
    │
    ▼ (Pydantic validation)
CLI / MCP Tools
    │
    ▼ (Allowlist check)
Provider Registry
    │
    ▼ (Rate limit)
Transport Driver
    │
    ▼ (TLS for HTTP)
External Provider API
    │
    ▼ (JSONPath extraction + Pydantic)
Structured Response
    │
    ▼ (No secrets in output)
User / Agent
```

## OAuth 2.1 + PKCE (MCP Remote)

For remote MCP servers with OAuth:
1. Provider config includes OAuth parameters
2. Token cached in `~/.config/qcompare/state/{provider}_token.json` (600)
3. On token expiry: refresh token → PKCE authorization code flow
4. **Current status:** PKCE flow not fully implemented (raises NotImplementedError)

## Provider File Security

### Validation
- File size limit: 512KB (prevents resource exhaustion)
- YAML parsing with safe_load (no code execution)
- Pydantic schema validation
- Duplicate ID detection

### User vs Bundled Precedence
```
User directory (~/.config/qcompare/providers/)  HIGH PRIORITY
Bundled directory (providers/)                  LOW PRIORITY
```
- User can override bundled providers
- Disabled via `.disabled.yaml` suffix

## Browser Automation Security

- Persistent profiles store login state (cookies, localStorage)
- Profile directory: `~/.config/qcompare/browser_profiles/{provider_id}/` (700)
- Headless mode recommended for production (`headless=True`)
- Automation detection disabled via Chrome args

## CLI Transport Security

- Commands executed via `asyncio.create_subprocess_shell()`
- Variable substitution directly in shell command
- **Caution:** Special characters in variables could cause injection
- Mitigation: Provider authors should validate/escape inputs

## Known Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Provider API changes break mappings | Medium | Medium | JSONPath with graceful fallback; provider-authoring guide |
| OAuth implementation incomplete | High | Medium | Documented as NotImplementedError; stdio MCP works |
| Shell injection in CLI transport | Low | High | Provider authors validate inputs; allowlist restricts commands |
| Browser profile credential theft | Low | High | 700 permissions; user controls machine |
| Plan file tampering | Low | Low | Hash verification on load; immutable after approval |

## Security Checklist for Contributors

- [ ] No secrets in code, tests, or logs
- [ ] All new errors use `create_error()` with remediation
- [ ] New transport drivers enforce allowlist and rate limits
- [ ] New config files saved with 600 permissions
- [ ] Pydantic validation on all external inputs
- [ ] TLS enforced for HTTP transports
- [ ] No checkout/payment code paths added

## Audit Commands

```bash
# Check for secrets in codebase
grep -r "api_key\|secret\|password\|token" src/ --include="*.py" | grep -v "secrets\." | grep -v "test"

# Verify file permissions
ls -la ~/.config/qcompare/

# Security audit dependencies
pip-audit --desc

# Check for TODO/FIXME security items
grep -r "TODO\|FIXME" src/ --include="*.py" | grep -i "secur\|auth\|token\|secret"
```