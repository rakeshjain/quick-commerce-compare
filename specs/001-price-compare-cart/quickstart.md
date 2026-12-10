# Quickstart: Validation Guide

**Date**: 2026-12-10

This guide validates that the qcompare feature works end-to-end using the fake provider shipped with the project.

---

## Prerequisites

- Python 3.12 installed
- `uv` installed (`pip install uv` or per [docs.astral.sh](https://docs.astral.sh/uv/))
- Working directory: project root

---

## Setup

```bash
# Install dependencies
uv sync

# Run the test suite (should pass with fake provider)
uv run pytest tests/ -v
```

---

## Validation Scenario 1: Provider File Validation

**Goal**: Verify that valid provider files load and invalid ones produce actionable errors.

```bash
# Validate the fake provider
uv run qcompare providers validate providers/fake.yaml

# Expected: "providers/fake.yaml: valid (capabilities: search, cart_get, cart_set, fees)"

# Test with an invalid file (missing transport)
echo "id: bad-provider" > /tmp/bad.yaml
uv run qcompare providers validate /tmp/bad.yaml

# Expected: "/tmp/bad.yaml: missing required field 'transport' — add transport: mcp|http|browser|cli"
```

---

## Validation Scenario 2: Compare Prices

**Goal**: Compare a 3-item list against the fake provider and verify normalized output.

```bash
# Compare using fake provider
uv run qcompare compare \
  --location home \
  --item "Amul butter 500g" \
  --item "Tata Salt 1kg" \
  --item "Nestle Milk 1L" \
  --json

# Expected output (JSON):
# {
#   "baskets": [{
#     "provider_id": "fake",
#     "items": [{
#       "product_name": "...",
#       "unit_price": 0.12,
#       "pack_price": 60.00,
#       "pack_size": 500,
#       "pack_unit": "grams",
#       "in_stock": true,
#       "eta_minutes": 20,
#       "fetched_at": "2026-12-10T...",
#       "source": "fake://search"
#     }, ...],
#     "subtotal": 150.00,
#     "delivery_fee": 0.00,
#     "total": 150.00
#   }],
#   "completed_in_seconds": 0.5
# }
```

**Success criteria**:
- Every price has `provider_id`, `fetched_at`, and `source` (Constitution V)
- Unit prices are normalized (e.g., price per gram)
- Completion time < 60 seconds (SC-002)

---

## Validation Scenario 3: Plan Generation

**Goal**: Generate plans and verify the recommendation logic.

```bash
# Generate plans from comparison
uv run qcompare plan --json

# Expected output:
# {
#   "plans": [
#     {
#       "variant": "single",
#       "provider_baskets": {"fake": ["Amul butter 500g", "Tata Salt 1kg", "Nestle Milk 1L"]},
#       "estimated_total": 150.00,
#       "recommended": true
#     },
#     {
#       "variant": "split",
#       "provider_baskets": {"fake": ["Amul butter 500g", "Tata Salt 1kg", "Nestle Milk 1L"]},
#       "estimated_total": 150.00,
#       "recommended": false
#     }
#   ]
# }
```

**Success criteria**:
- Two plans produced (single + split)
- With only one provider, both plans route to the same provider
- Single plan is recommended by default (FR-007)

---

## Validation Scenario 4: Apply Plan to Cart

**Goal**: Apply an approved plan and verify cart state.

```bash
# Approve and apply the recommended plan
uv run qcompare apply --plan-id <plan_id> --approve --json

# Expected output:
# {
#   "plan_id": "...",
#   "cart_actions": [{
#     "provider_id": "fake",
#     "items_added": 3,
#     "final_total": 150.00,
#     "price_drift": []
#   }],
#   "applied_at": "2026-12-10T..."
# }
```

**Success criteria**:
- Items added to fake provider's cart
- Final totals reported with provider and timestamp
- No payment initiated (Constitution III)
- Price drift reported (empty array if no drift)

---

## Validation Scenario 5: MCP Tools (Hermes Integration)

**Goal**: Verify MCP server exposes all required tools.

```bash
# Start MCP server and list tools
uv run qcompare mcp-server --list-tools

# Expected output includes:
# - list_providers
# - check_serviceability
# - search
# - compare
# - get_plan
# - apply_plan
# - get_carts
# - validate_provider
# - test_provider
```

**Success criteria**:
- All 9 MCP tools listed
- No checkout/payment tool exists (Constitution III)
- `apply_plan` requires `approved` plan_id

---

## Validation Scenario 6: Graceful Degradation

**Goal**: Verify that a failing provider doesn't block comparison.

```bash
# Configure a failing provider alongside fake
# Run compare with both
uv run qcompare compare --location home --item "Butter 500g" --json

# Expected: Comparison returns fake provider results
#           with a warning about the failing provider
```

**Success criteria**:
- Results returned from working providers (Constitution IX)
- Failing provider reported in output with reason

---

## Running Full Test Suite

```bash
# All tests (unit + integration + contract)
uv run pytest tests/ -v

# Expected: All pass, no network calls
# Duration: < 10 seconds (fixtures only, no live providers)
```

---

## Next Steps After Validation

1. **Add a real provider**: Follow `docs/provider-authoring.md` to scaffold and fill in a provider file
2. **Run the spike**: Complete OAuth + search against a real MCP provider (first task in tasks.md)
3. **Record fixtures**: Capture real provider responses for test fixtures