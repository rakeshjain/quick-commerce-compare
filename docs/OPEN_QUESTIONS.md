# Open Questions

## Unverified from Code Review

### 1. MCP Server Entrypoint Wiring
**Question:** Is `qcompare-mcp-server` entry point correctly wired to `mcp_entrypoint.py:main`?
**Evidence:** `pyproject.toml` shows `qcompare-mcp-server = "qcompare.interfaces.mcp_entrypoint:main"` but `mcp_entrypoint.py` not found in source tree
**File:** `src/qcompare/interfaces/mcp_entrypoint.py` - NOT FOUND
**Risk:** MCP server may not start

### 2. Plan Cleanup on `qcompare plan` Run
**Question:** Does `cleanup_old_plans()` get called automatically?
**Evidence:** Spec FR-035 says "eligible for cleanup on next `qcompare plan` run" but `cli.py` plan command doesn't call it
**File:** `src/qcompare/interfaces/cli.py:plan()` - no cleanup call
**Risk:** Old plans accumulate indefinitely

### 3. Structured Logging Implementation
**Question:** Is JSON logging to `~/.config/qcompare/qcompare.log` implemented?
**Evidence:** Spec FR-036 requires it but no logging code found in codebase
**Files:** No `logging` or `structlog` imports in source
**Risk:** No observability in production

### 4. OAuth Token Refresh Retry
**Question:** Is 10-second retry on OAuth token refresh implemented?
**Evidence:** Spec FR-034 requires it but `mcp.py:_get_oauth_token()` raises NotImplementedError
**File:** `src/qcompare/drivers/mcp.py:132`
**Risk:** Token refresh failures not handled gracefully

### 5. Browser Driver Production Readiness
**Question:** Is `headless=False` intentional for production?
**Evidence:** `browser.py:67` has `headless=False` with comment "Set to True for production"
**File:** `src/qcompare/drivers/browser.py:67`
**Risk:** Visible browser windows in production

### 6. Split Plan Fee Calculation Accuracy
**Question:** Does split plan use correct provider-specific fees?
**Evidence:** `planner.py:_generate_split_plan()` uses hardcoded simplified fees (lines 137-143)
**File:** `src/qcompare/core/planner.py:137-143`
**Risk:** Split plan totals may not match reality

### 7. Currency Conversion for Non-INR Providers
**Question:** How are non-INR provider prices handled?
**Evidence:** Spec FR-036 mentions `currency_override` field but not implemented; `FeeCalculator` uses provider currency but comparison assumes INR
**Files:** `core/models.py`, `core/fees.py`, `compare.py`
**Risk:** Price comparison incorrect for non-INR providers

### 8. MCP Server Tool Schemas Complete
**Question:** Are all MCP tool input schemas complete and correct?
**Evidence:** `mcp_server.py` tools have schemas but some optional fields may be missing validation
**File:** `src/qcompare/interfaces/mcp_server.py:66-202`

### 9. Apply Plan Concurrent Modification Handling
**Question:** How are concurrent cart modifications handled?
**Evidence:** Spec mentions "Concurrent cart modifications" edge case but apply reads cart once (REPLACE) or not at all (APPEND)
**File:** `src/qcompare/apply.py:_apply_to_provider()`

### 10. Provider File Max Size Enforcement
**Question:** Is 512KB limit enforced at load time or only validation?
**Evidence:** `validation.py` checks file size but `loader.py` doesn't re-check
**Files:** `registry/validation.py:43-54`, `registry/loader.py:54-56`

### 11. Price Drift Threshold Configurability
**Question:** Is 10% drift threshold configurable?
**Evidence:** Hardcoded in `apply.py:148` (`drift_percent > 10.0`), not in Preference model
**File:** `src/qcompare/apply.py:148`

### 12. Search Term vs Catalog Lookup
**Question:** Does "search" capability mean query-by-name or catalog dump?
**Evidence:** Spec FR-174 says "search" = query for specific product, catalog dump out of scope
**Files:** All drivers implement search as query-by-name

### 13. Tie-Breaking Implementation
**Question:** Is tie-breaking (delivery fee → ETA → provider ID) implemented?
**Evidence:** Spec FR-031 defines it but planner only uses alphabetical provider ID
**File:** `src/qcompare/core/planner.py:236-248` (test shows alphabetical)

### 14. Duplicate Cart Detection Method
**Question:** Is duplicate detection using product_id then fuzzy name match implemented?
**Evidence:** Spec FR-029 defines it but apply engine doesn't appear to check for duplicates before adding
**File:** `src/qcompare/apply.py:_apply_to_provider()`

### 15. Clock Skew Handling
**Question:** Is future timestamp (>5 min ahead) warning implemented?
**Evidence:** Spec FR-036 mentions it but no timestamp validation in `enforce_provenance()`
**File:** `src/qcompare/compare.py:246-258`

## Areas Needing Clarification

### Architecture
- How should multi-currency providers be handled in comparison?
- Should split plan fee calculation use actual provider FeeCalculator?
- What's the expected behavior when user manually adds items during apply?

### Provider Authoring
- Are there real provider examples beyond fake.yaml?
- How should browser selectors be maintained when sites change?
- What's the recommended OAuth flow for remote MCP?

### Testing
- How to test OAuth flow without real provider?
- How to test browser driver in CI?
- Should integration tests run against real providers periodically?

### Operations
- How should users migrate plans between machines?
- What's the backup strategy for `~/.config/qcompare/state/`?
- How to rotate secrets safely?