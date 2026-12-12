# Technical Debt and Risks

## Code Smells

### 1. Simplified Fee Calculation in Split Plan
**Location:** `src/qcompare/core/planner.py:_generate_split_plan()`
**Issue:** Split plan uses hardcoded simplified fee calculation instead of provider-specific `FeeCalculator`
**Impact:** Split plan totals may not match actual provider fees
**Fix:** Pass provider objects to planner, use `FeeCalculator` for each provider group

### 2. OAuth 2.1 + PKCE Not Implemented
**Location:** `src/qcompare/drivers/mcp.py:_get_oauth_token()`
**Issue:** Raises `NotImplementedError` for PKCE flow
**Impact:** Remote MCP providers with OAuth cannot authenticate automatically
**Fix:** Implement full PKCE authorization code flow with token refresh

### 3. Browser Driver Headless=False
**Location:** `src/qcompare/drivers/browser.py:__aenter__()`
**Issue:** Launches visible browser window
**Impact:** Not suitable for headless servers/CI
**Fix:** Make headless configurable, default to True

### 4. No Structured Logging
**Location:** Throughout codebase
**Issue:** Spec FR-036 requires JSON logging to `~/.config/qcompare/qcompare.log`
**Impact:** No observability in production
**Fix:** Implement structlog with JSON output

### 5. Plan Cleanup Not Automatic
**Location:** `src/qcompare/config.py:cleanup_old_plans()`
**Issue:** Only called manually, not on `qcompare plan` run (FR-035)
**Impact:** Old plans accumulate indefinitely
**Fix:** Call `cleanup_old_plans()` in plan command

### 6. Currency Handling Incomplete
**Location:** Multiple files
**Issue:** Assumes INR; multi-currency not fully implemented (FR-036)
**Impact:** Non-INR providers may have issues
**Fix:** Implement currency conversion or validation

### 7. Fee Recalculation in Apply
**Location:** `src/qcompare/apply.py:_apply_to_provider()`
**Issue:** Does not recalculate fees after cart modification
**Impact:** Final cart total may not match plan total
**Fix:** Call provider's `get_fees()` after cart update

## Fragile Areas

### 1. Provider Response Mapping
**Risk:** Provider API changes break JSONPath mappings
**Mitigation:** Graceful fallback in parsers; provider-authoring guide

### 2. Browser Selectors
**Risk:** Site structure changes break browser automation
**Mitigation:** Custom extraction scripts per provider; test command

### 3. MCP Tool Result Parsing
**Risk:** Assumes JSON in TextContent; fragile if format changes
**Mitigation:** Better error handling; type checking

### 4. Rate Limiting
**Risk:** Fixed 5s default may not match provider limits
**Mitigation:** Per-provider configurable; monitor for 429 errors

### 5. Plan Immutability Enforcement
**Risk:** Only enforced at apply time; could be bypassed
**Mitigation:** Hash verification on load; Pydantic validation

## Missing Tests

| Area | Missing Coverage |
|------|------------------|
| MCP Driver | No integration tests (requires live MCP server) |
| Browser Driver | No tests (requires browser) |
| CLI Driver | No tests (requires provider CLI) |
| OAuth Flow | Not testable until implemented |
| Multi-currency | No tests |
| Concurrent Apply | No tests for parallel cart modifications |
| Large Lists | Performance tests for 10+ items |

## TODO/FIXME Items

### From Code Comments
- `matching.py:219` - "Equivalence override for brand strictness" - needs output note
- `planner.py:219` - `_add_manual_add_notes()` is no-op placeholder
- `mcp.py:132` - OAuth PKCE flow not implemented
- `browser.py:67` - headless=False for debugging
- `compare.py:139` - Fee calculation uses simplified logic for split plan
- `apply.py:183` - Displaced items detection could be more robust

### From Spec (spec.md)
- FR-036: Structured JSON logging not implemented
- FR-035: Plan cleanup on `qcompare plan` run not implemented
- FR-034: OAuth token refresh retry logic not implemented
- FR-012a: Price drift flagging implemented but threshold not configurable

## Suggested Improvements

### High Priority
1. Implement OAuth PKCE flow for remote MCP
2. Add structured logging (FR-036)
3. Fix split plan fee calculation
4. Auto-cleanup old plans (FR-035)
5. Make browser driver headless by default

### Medium Priority
1. Add currency conversion/validation
2. Recalculate fees at apply time
3. Add performance benchmarks
4. Implement config validation on startup
5. Add provider health check endpoint

### Low Priority
1. Web UI for provider management
2. Plan sharing/export
3. Historical price tracking
4. Provider recommendation engine
5. Mobile app companion

## Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Provider API breaking changes | High | Medium | Versioned mappings, test command |
| OAuth implementation incomplete | High | Medium | Document limitation, stdio MCP works |
| Browser automation flakiness | Medium | Low | Prefer HTTP/MCP transports |
| Rate limiting causes failures | Medium | Low | Configurable delays, exponential backoff |
| Plan file corruption | Low | Medium | Hash verification, backup on write |
| Secret leakage in logs | Low | High | Structured errors, no secrets in output |