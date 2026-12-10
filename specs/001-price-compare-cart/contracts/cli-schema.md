# CLI Command Schema

**Date**: 2026-12-10

All commands support `--json` for machine-readable output and `--help` for usage.

---

## qcompare compare

Compare prices for a grocery list across providers.

```
qcompare compare \
  --location <id> \
  --item "<name>" [--brand <brand>] [--size <size>] [--quantity <n>] \
  [--json]
```

**Exit codes**: 0 = success, 1 = error (structured error on stderr)

---

## qcompare plan

Generate shopping plans from comparison.

```
qcompare plan \
  --location <id> \
  --item "<name>" ... \
  [--threshold <percent>] \
  [--json]
```

---

## qcompare apply

Apply an approved plan to provider carts.

```
qcompare apply \
  --plan-id <id> \
  [--approve] \
  [--json]
```

`--approve` approves the plan before applying (for one-shot workflows). Without it, the plan must already be approved.

---

## qcompare providers

Manage provider configuration files.

```
qcompare providers list                    # List all providers
qcompare providers validate <file>         # Validate a provider file
qcompare providers test <provider-id>      # Test live connection
qcompare providers scaffold <name>         # Scaffold a new provider file
```

---

## qcompare locations

Manage saved locations.

```
qcompare locations list
qcompare locations add <id> --pincode <code> [--address <addr>]
qcompare locations remove <id>
```

---

## qcompare mcp-server

Start the MCP stdio server for Hermes.

```
qcompare mcp-server [--list-tools]
```

---

## Structured Error Format (stderr)

All errors are written to stderr as JSON. The format follows the `ApplyError` data model (data-model.md):

```json
{
  "error": "<machine_readable_code>",
  "message": "<human_readable_description>",
  "remediation": "<optional_actionable_fix>",
  "provider_id": "<optional_provider>",
  "file": "<optional_file_path>",
  "line": <optional_line_number>,
  "field": "<optional_field_name>"
}
```

**Complete error code list** (see also `mcp-tools.md`):

| Code | Context | Description |
|------|---------|-------------|
| `plan_not_found` | apply | Referenced plan does not exist |
| `plan_not_approved` | apply | Plan exists but is not approved |
| `plan_stale` | apply | Plan approved >15 min ago (FR-009a) |
| `login_expired` | apply, providers test | Provider session token is expired |
| `provider_disabled` | apply | Plan references a disabled/missing provider (FR-026) |
| `all_providers_failed` | compare | Every enabled provider failed (FR-023a) |
| `no_providers_serviceable` | compare | No providers serve the location (FR-023b) |
| `empty_grocery_list` | compare | Input list is empty or whitespace-only (FR-027) |
| `unparseable_size` | compare | Item size cannot be normalized (FR-001a) |
| `provider_file_too_large` | providers validate | File exceeds 512KB (FR-032) |
| `token_refresh_failed` | apply, providers test | OAuth refresh server unreachable (FR-034) |
| `unsupported_currency` | compare | Provider returned non-INR without conversion (FR-036) |
| `invalid_pincode` | locations add, compare | Pincode doesn't match `^[1-9][0-9]{5}$` (FR-030) |
| `product_unavailable` | apply | product_id changed/removed between compare and apply |
| `mapping_failure` | compare | Provider response mapping missed a field (schema drift) |

**Example — login expired**:
```json
{"error": "login_expired", "provider_id": "blinkit", "message": "Login expired for blinkit", "remediation": "run qcompare login blinkit"}
```

**Example — all providers failed**:
```json
{"error": "all_providers_failed", "message": "All providers failed", "failures": [{"provider_id": "blinkit", "reason": "connection_refused"}, {"provider_id": "zepto", "reason": "timeout"}]}
```

**Example — provider file validation error**:
```json
{"error": "validation_error", "file": "/tmp/bad.yaml", "line": 1, "field": "transport", "message": "missing required field 'transport' — add transport: mcp|http|browser|cli"}
```