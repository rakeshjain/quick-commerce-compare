# MCP Tools Contract

**Date**: 2026-12-10

These tools are exposed by the qcompare MCP stdio server to the Hermes AI agent. All tools return structured JSON. No tool can check out or place an order.

---

## list_providers

List all configured providers and their status.

**Input**: None

**Output**:
```json
{
  "providers": [
    {
      "id": "fake",
      "display_name": "Fake Provider",
      "enabled": true,
      "capabilities": ["search", "cart_get", "cart_set", "fees"],
      "transport_type": "http"
    }
  ]
}
```

---

## check_serviceability

Check which providers serve a given pincode.

**Input**:
```json
{
  "pincode": "400001"
}
```

**Output**:
```json
{
  "pincode": "400001",
  "serviceable": [
    {"provider_id": "fake", "status": "serviceable"}
  ],
  "not_serviceable": [
    {"provider_id": "zepto", "status": "not_serviceable", "reason": "Pincode 400001 not in delivery area"}
  ]
}
```

---

## search

Search for a single product across enabled providers.

**Input**:
```json
{
  "item": "Amul butter 500g",
  "location": "home",
  "provider_id": "fake"
}
```

**Output**:
```json
{
  "item": "Amul butter 500g",
  "provider_id": "fake",
  "results": [
    {
      "product_id": "fake-123",
      "product_name": "Amul Butter 500g",
      "brand": "Amul",
      "pack_price": 60.00,
      "pack_size": 500,
      "pack_unit": "grams",
      "unit_price": 0.12,
      "in_stock": true,
      "eta_minutes": 20,
      "fetched_at": "2026-12-10T12:00:00Z",
      "source": "fake://search",
      "match_confidence": 0.98
    }
  ]
}
```

---

## compare

Compare a grocery list across all enabled providers for a location.

**Input**:
```json
{
  "items": [
    {"name": "Amul butter", "brand": "Amul", "size": "500g", "quantity": 1},
    {"name": "Tata Salt", "size": "1kg", "quantity": 1}
  ],
  "location": "home"
}
```

**Output**:
```json
{
  "location": "home",
  "pincode": "400001",
  "baskets": [
    {
      "provider_id": "fake",
      "items": [...],
      "subtotal": 90.00,
      "delivery_fee": 0.00,
      "handling_fee": 0.00,
      "small_cart_fee": 0.00,
      "total": 90.00,
      "fetched_at": "2026-12-10T12:00:00Z"
    }
  ],
  "excluded_providers": [
    {"provider_id": "zepto", "reason": "not_serviceable"}
  ],
  "completed_in_seconds": 2.5
}
```

**Error cases**:
- Empty grocery list → `{"error": "empty_grocery_list", "message": "No items provided"}`
- All providers failed → `{"error": "all_providers_failed", "failures": [{"provider_id": "...", "reason": "..."}]}`
- No providers serviceable → `{"error": "no_providers_serviceable", "pincode": "...", "message": "No enabled providers service pincode <X>"}`
- Unparseable item size → `{"error": "unparseable_size", "item": "...", "message": "Cannot parse size '<value>' — specify weight (g/kg), volume (ml/l), or count"}`

---

## get_plan

Generate shopping plans from comparison results.

**Input**:
```json
{
  "items": [
    {"name": "Amul butter", "brand": "Amul", "size": "500g", "quantity": 1}
  ],
  "location": "home"
}
```

**Output**:
```json
{
  "plans": [
    {
      "plan_id": "abc123",
      "variant": "single",
      "provider_baskets": {"fake": ["Amul butter 500g"]},
      "estimated_total": 60.00,
      "recommended": true,
      "created_at": "2026-12-10T12:00:00Z"
    },
    {
      "plan_id": "def456",
      "variant": "split",
      "provider_baskets": {"fake": ["Amul butter 500g"]},
      "estimated_total": 60.00,
      "savings_vs_alternative": 0.00,
      "recommended": false,
      "created_at": "2026-12-10T12:00:00Z"
    }
  ]
}
```

---

## apply_plan

Apply an approved plan to provider carts. Requires an approved `plan_id`.

**Input**:
```json
{
  "plan_id": "abc123"
}
```

**Output**:
```json
{
  "plan_id": "abc123",
  "cart_actions": [
    {
      "provider_id": "fake",
      "items_added": 2,
      "final_total": 90.00,
      "price_drift": [],
      "applied_at": "2026-12-10T12:05:00Z"
    }
  ],
  "status": "completed"
}
```

**Error cases**:
- Plan not found → `{"error": "plan_not_found", "plan_id": "..."}`
- Plan not approved → `{"error": "plan_not_approved", "plan_id": "..."}`
- Login expired → `{"error": "login_expired", "provider_id": "...", "remediation": "run qcompare login <provider>"}`
- Provider disabled → `{"error": "provider_disabled", "provider_id": "...", "remediation": "Regenerate plan with an enabled provider"}`
- Plan stale → `{"error": "plan_stale", "plan_id": "...", "message": "Plan was approved >15 min ago", "remediation": "Re-compare for fresh prices"}`
- All providers failed → `{"error": "all_providers_failed", "failures": [{"provider_id": "...", "reason": "..."}]}`

---

## get_carts

Read current cart state from providers.

**Input**:
```json
{
  "provider_id": "fake"
}
```

**Output**:
```json
{
  "provider_id": "fake",
  "cart": {
    "items": [
      {"product_id": "fake-123", "name": "Amul Butter 500g", "quantity": 1, "price": 60.00}
    ],
    "total": 60.00,
    "read_at": "2026-12-10T12:10:00Z"
  }
}
```

---

## validate_provider

Validate a provider configuration file.

**Input**:
```json
{
  "file_path": "providers/fake.yaml"
}
```

**Output**:
```json
{
  "file_path": "providers/fake.yaml",
  "valid": true,
  "capabilities": ["search", "cart_get", "cart_set", "fees"]
}
```

Or on error:
```json
{
  "file_path": "/tmp/bad.yaml",
  "valid": false,
  "errors": [
    {
      "field": "transport",
      "message": "missing required field 'transport' — add transport: mcp|http|browser|cli",
      "line": 1
    }
  ]
}
```

File-too-large error:
```json
{
  "file_path": "/tmp/huge.yaml",
  "valid": false,
  "errors": [
    {
      "error": "provider_file_too_large",
      "message": "Provider file exceeds 512KB limit",
      "field": null,
      "line": null
    }
  ]
}
```

---

## test_provider

Run a capability test against a live provider.

**Input**:
```json
{
  "provider_id": "fake",
  "capability": "search",
  "test_item": "butter 500g"
}
```

**Output**:
```json
{
  "provider_id": "fake",
  "capability": "search",
  "status": "pass",
  "latency_ms": 120,
  "details": "Found 3 results for 'butter 500g'"
}
```

---

## Negative Constraint

**No tool in this contract can check out, place an order, or initiate payment.** This is enforced by:
1. Schema validation — no checkout-related fields exist
2. Allowlist enforcement — any endpoint not in the provider's allowlist is refused
3. Constitution III (Never Buy) — structural guarantee

## Structured Error Codes (Complete List)

All tools return errors in the format defined by the `ApplyError` data model (data-model.md). The complete set of machine-readable error codes is:

| Code | Context | Description |
|------|---------|-------------|
| `plan_not_found` | apply_plan | Referenced plan does not exist |
| `plan_not_approved` | apply_plan | Plan exists but is not approved |
| `plan_stale` | apply_plan | Plan approved >15 min ago (FR-009a) |
| `login_expired` | apply_plan, test_provider | Provider session token is expired |
| `provider_disabled` | apply_plan | Plan references a disabled/missing provider (FR-026) |
| `all_providers_failed` | compare, search | Every enabled provider failed (FR-023a) |
| `no_providers_serviceable` | compare, check_serviceability | No providers serve the location (FR-023b) |
| `empty_grocery_list` | compare, search | Input list is empty or whitespace-only (FR-027) |
| `unparseable_size` | compare, search | Item size cannot be normalized (FR-001a) |
| `provider_file_too_large` | validate_provider | File exceeds 512KB (FR-032) |
| `token_refresh_failed` | apply_plan, test_provider | OAuth refresh server unreachable (FR-034) |
| `unsupported_currency` | compare | Provider returned non-INR without conversion (FR-036) |
| `invalid_pincode` | locations add, compare | Pincode doesn't match `^[1-9][0-9]{5}$` (FR-030) |
| `product_unavailable` | apply_plan | product_id changed/removed between compare and apply |
| `mapping_failure` | compare, search | Provider response mapping missed a field (schema drift) |