# Feature Specification: Price Compare & Cart Fill

**Feature Branch**: `001-price-compare-cart`

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "qcompare lets me hand a grocery list to an AI agent and get back the best-value way to buy it across the quick-commerce apps available at my location, with the winning items placed in each app's cart for me to pay myself."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Compare Prices Across Providers (Priority: P1)

I give the agent a grocery list (item name, optional brand, size, quantity) and a saved location. The agent searches every enabled provider that serves my location and returns a normalized comparison: unit price, pack size, stock status, estimated delivery time, and basket totals including delivery, handling, and small-cart fees.

**Why this priority**: This is the core value proposition — without price comparison there is no product.

**Independent Test**: Can be fully tested by submitting a 3-item list against 2 providers (one fake fixture provider, one real) and verifying that the output contains normalized unit prices, provider timestamps, and basket totals for each.

**Acceptance Scenarios**:

1. **Given** I have a grocery list with 5 items and 2 enabled providers serving my location, **When** I run compare, **Then** I receive a normalized table showing unit price, pack size, stock status, ETA, and basket totals per provider.
2. **Given** one provider does not stock a requested item, **When** I run compare, **Then** that item is marked "out of stock" for that provider and excluded from that provider's basket total.
3. **Given** a provider returns a price without a timestamp, **When** I run compare, **Then** that figure is rejected and not shown.
4. **Given** two products are ambiguous matches for my item, **When** I run compare, **Then** both are flagged with `needs_review: true` rather than auto-selected.
5. **Given** my list has 10 items and 3 providers are enabled, **When** I run compare, **Then** the full comparison completes in under 60 seconds.

---

### User Story 2 - Generate and Approve a Shopping Plan (Priority: P1)

The agent produces two candidate plans: (A) entire basket from the cheapest single provider, (B) cheapest-per-item split across providers. It recommends plan A unless plan B saves more than my configured threshold. Providers per basket are capped.

**Why this priority**: Plan generation turns raw comparison data into an actionable recommendation — the bridge between seeing prices and acting on them.

**Independent Test**: Can be fully tested by feeding recorded comparison fixtures into the planner and verifying that (a) two plans are produced, (b) the recommendation follows the threshold rule, and (c) the plan is immutable once approved.

**Acceptance Scenarios**:

1. **Given** comparison results showing Provider X is cheapest overall, **When** I request a plan, **Then** I receive Plan A (all-from-X) and Plan B (split cheapest), with A recommended unless B exceeds my savings threshold.
2. **Given** Plan B saves 12% but my threshold is 15%, **When** I request a plan, **Then** Plan A is recommended.
3. **Given** I approve a plan, **When** I attempt to modify it, **Then** the system refuses — the plan is immutable.
4. **Given** my config caps providers at 3, **When** Plan B would use 4 providers, **Then** the plan is adjusted to the best 3 or flagged for review.

---

### User Story 3 - Apply Plan to Provider Carts (Priority: P1)

After I approve a plan, the agent adds items to each provider's cart, re-reads the carts, and reports final totals along with any price changes since the plan was generated.

**Why this priority**: Cart filling is the final step of the primary workflow. Without it, the user must manually re-enter items.

**Independent Test**: Can be fully tested by approving a plan against a fake provider with recorded cart fixtures and verifying that (a) items appear in the cart, (b) final totals are reported with provider and timestamp, and (c) price drift is flagged.

**Acceptance Scenarios**:

1. **Given** an approved plan for Provider X, **When** I apply it, **Then** the items are added to my cart on X and I receive final totals with timestamps.
2. **Given** an item's price increased between plan generation and apply, **When** I apply, **Then** the price change is reported and the item is still added (or flagged if the increase exceeds a threshold).
3. **Given** my login for Provider X expired, **When** I apply, **Then** I receive a structured error: "login expired for X: run `qcompare login x`".
4. **Given** the provider replaces my entire cart on update, **When** I apply, **Then** the system detects the replacement and reports what was lost.
5. **Given** an approved plan, **When** I apply it, **Then** no payment or order-placement action is triggered — carts are the end state.

---

### User Story 4 - Manage Providers by Dropping Files (Priority: P1)

I add, remove, enable, disable, validate, and test a provider by dropping a declarative file into a folder. Bad files produce clear validation errors with actionable fixes.

**Why this priority**: Data-driven providers are the foundation of the system. Without this, no providers exist to compare against.

**Independent Test**: Can be fully tested by dropping a valid fake provider file, an invalid one (missing required field), and verifying that the valid one loads and the invalid one produces a clear error.

**Acceptance Scenarios**:

1. **Given** a valid provider file dropped in the providers folder, **When** I run validate, **Then** the provider is recognized and listed as enabled.
2. **Given** a provider file missing the `transport` field, **When** I run validate, **Then** I receive: "providers/YAML: missing required field 'transport' — add transport: mcp|http|browser|cli".
3. **Given** an enabled provider, **When** I rename the file to end with `.disabled.yml`, **Then** the provider is excluded from comparisons.
4. **Given** a provider file with an unknown transform function, **When** I run validate, **Then** the error lists the closed set of allowed functions.
5. **Given** a new provider file added, **When** I run compare, **Then** no core code was modified — the new provider was picked up from the file alone.

---

### User Story 5 - Manage Multiple Locations (Priority: P2)

I save several locations (home, office), each with pincode and per-provider address. Providers that don't serve a location are excluded automatically.

**Why this priority**: Users shop from different places. Location awareness is essential for accurate serviceability checks.

**Independent Test**: Can be fully tested by configuring 2 locations and running compare against each, verifying that providers are filtered by serviceability.

**Acceptance Scenarios**:

1. **Given** locations "home" (pincode 400001) and "office" (pincode 400053), **When** I compare for "home", **Then** only providers serving 400001 are included.
2. **Given** Provider Z doesn't serve my office pincode, **When** I compare for "office", **Then** Z is excluded with a note: "Z does not serve 400053".
3. **Given** two locations with different per-provider addresses, **When** I compare, **Then** the correct address is used for each provider.

---

### User Story 6 - Preferences and Product Matching (Priority: P2)

I configure brand strictness per item and define my own pinned equivalences ("Amul butter 500g" on Provider A equals "Nestle butter 500g" on Provider B).

**Why this priority**: Brand preferences and cross-provider equivalences improve match accuracy and reduce manual review.

**Independent Test**: Can be tested by setting a brand-strict preference and an equivalence mapping, then verifying that matches respect both.

**Acceptance Scenarios**:

1. **Given** brand-strict mode for "milk", **When** comparing, **Then** only items matching my preferred brand are shown (or flagged if unavailable).
2. **Given** I pinned an equivalence between Product A on Provider X and Product B on Provider Y, **When** comparing, **Then** both are treated as the same product for pricing purposes.
3. **Given** no matching brand is available and strict mode is on, **When** comparing, **Then** the item is flagged "no brand match available" rather than substituted.

---

### User Story 7 - Search-Only Partial Providers (Priority: P2)

A provider that can only search (no cart access) still participates in comparison and is marked "manual add needed".

**Why this priority**: Some providers only expose search. Excluding them loses price data. Including them with a flag gives the user more information.

**Independent Test**: Can be tested by configuring a search-only fake provider and verifying it appears in comparisons with the "manual add needed" flag.

**Acceptance Scenarios**:

1. **Given** a search-only provider, **When** I compare, **Then** its prices appear in results marked "manual add needed".
2. **Given** a search-only provider wins the price comparison, **When** a plan is generated, **Then** the plan notes that manual cart addition is required for that provider.

---

### User Story 8 - Scaffold New Provider Files (Priority: P3)

The tool scaffolds a new provider file template and provides a guide so an AI agent can write one by inspecting the app.

**Why this priority**: Provider authoring is a one-time activity per provider. It's valuable but not on the critical path for first-time users.

**Independent Test**: Can be tested by running the scaffold command and verifying that a valid template is produced with all required fields documented.

**Acceptance Scenarios**:

1. **Given** I run the scaffold command for a new provider, **When** it completes, **Then** a template file is created with all required fields, examples, and validation rules.
2. **Given** a scaffolded template, **When** an AI agent fills it in, **Then** the file passes validation if all required fields are correct.

## Edge Cases

- **Out of stock**: Item unavailable on a provider — excluded from that provider's basket total, flagged in comparison.
- **Price changes between compare and apply**: Re-verified at apply time; drift reported to user before cart modification.
- **Expired login**: Structured error with remediation command (e.g., "login expired for X: run `qcompare login x`").
- **Provider down or rate limited**: Provider skipped gracefully; comparison continues with remaining providers. User is informed of the gap.
- **Pack-size mismatch**: Normalized unit price shown alongside actual pack size. User can compare apples-to-apples.
- **Free-delivery threshold crossed by adding an item**: Basket totals recalculate dynamically. The plan reflects the threshold effect.
- **Cart already contains my items**: The system detects existing cart items and avoids duplicates. If the provider replaces the entire cart on update, the system reports what was displaced.
- **Minimum order value**: If the basket doesn't meet the provider's minimum, the user is told how much short they are.
- **Address not serviceable**: Provider excluded from comparison with a clear reason.
- **Provider replaces the entire cart on update**: System detects cart replacement and reports displaced items.

### Additional Edge Cases (v1.1)

- **Unparseable item size** (e.g., "medium pack"): Rejected with item-level error before comparison starts (FR-001a).
- **Quantity > 1**: Communicated to provider via the method declared in `request_templates` (FR-001b).
- **All providers fail**: Error returned with list of failures, no empty result (FR-023a).
- **No providers serve location**: Error returned with pincode (FR-023b).
- **Approved plan references disabled/missing provider**: Error with suggestion to regenerate (FR-026).
- **Provider catalog changed between compare and apply** (product_id invalid): Item is flagged `product_unavailable` in apply output; apply continues with remaining items.
- **Provider response schema drift**: Provider's `response_mappings` use JSONPath; if a mapped field is missing, the item is flagged `mapping_failure` rather than crashing. Provider author is expected to update mappings (FR-035 → provider-authoring.md).
- **Empty or whitespace-only grocery list**: Rejected before comparison (FR-027).
- **Invalid user pincode**: Rejected on `locations add` and at compare time (FR-030).
- **Same price tie across providers**: Tie-broken by delivery fee → ETA → provider id (FR-031).
- **Partial apply failure** (provider A succeeds, provider B fails mid-apply): Per-provider reporting; successful items remain in cart (FR-028).
- **Cart replace mode + manual items**: When provider uses `cart.set_mode: replace`, the system reads existing cart items, merges plan items, writes back. Manually added items that are not in the plan are retained unless they conflict with a plan item (same `product_id`). Displaced items are reported in `cart_replaced` output.
- **Clock skew**: Provider timestamps are used as-is. If provider returns a future timestamp (>5 min ahead), a warning is logged but the data is accepted (FR-036).
- **Multi-currency responses**: All provider prices MUST be in INR (₹). If a provider returns another currency, the provider file MUST include a `currency_override` field or a `currency_conversion` mapping. Without it, prices are rejected with `error: "unsupported_currency"`. Initial implementation assumes all Indian quick-commerce providers return INR (FR-036).
- **Concurrent cart modifications** (user adds item manually while apply runs): Not prevented. The apply engine reads cart before writing. If the user added items concurrently, they are retained in replace-mode merges (see "Cart replace mode + manual items" above). In add-mode, plan items are appended to whatever the cart contained at read time.
- **Search term ambiguity** ("search" vs "catalog lookup"): "Search" in the spec refers to the `search` capability — querying a provider for a specific product by name/brand. Catalog-level bulk dump is out of scope.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST accept a grocery list as input (item name, optional brand, size, quantity).
- **FR-001a**: System MUST reject unparseable size specifications (e.g., "medium pack" with no inferable unit) with an item-level error: "item <N>: cannot parse size '<value>' — specify weight (g/kg), volume (ml/l), or count".
- **FR-001b**: When quantity > 1, System MUST communicate the quantity to each provider via the method declared in the provider's `request_templates` for the `search` capability (e.g., as a `quantity` field in the search payload, or by adding the item N times).
- **FR-002**: System MUST search every enabled provider that serves the user's selected location.
- **FR-003**: System MUST return normalized unit prices, pack sizes, stock status, and ETA for each item per provider.
- **FR-004**: System MUST calculate basket totals including delivery fees, handling fees, and small-cart surcharges.
- **FR-004a**: System MUST recalculate basket totals dynamically when items are added, reflecting free-delivery threshold effects (if adding an item crosses the threshold, the delivery fee MUST drop to zero and the basket total MUST be updated).
- **FR-005**: Every price figure shown MUST include provider name, fetch timestamp (ISO 8601), and source mechanism.
- **FR-006**: System MUST produce two candidate plans: single-provider cheapest and split-cheapest-per-item.
- **FR-007**: System MUST recommend the single-provider plan unless the split plan exceeds the user's configured savings threshold.
- **FR-008**: System MUST cap the number of providers used in a split plan per user configuration.
- **FR-009**: Approved plans MUST be immutable — no modification after approval.
- **FR-009a**: Approved plans MUST be considered stale if more than 15 minutes have elapsed since `approved_at`. The system MUST warn the user before applying a stale plan: "Plan <id> was approved 14 min ago — prices may have changed. Re-compare for fresh quotes?"
- **FR-010**: System MUST re-verify prices at apply time before modifying carts.
- **FR-011**: System MUST add items to provider carts after plan approval and report final totals.
- **FR-012**: System MUST report price drift between plan generation and apply.
- **FR-012a**: Price drift MUST be flagged (not silently reported) when the absolute difference exceeds 10% of the planned unit price. Flagged items are shown in the apply output with `drift_flag: true` but are still added to the cart.
- **FR-013**: System MUST support adding, removing, enabling, disabling, validating, and testing providers via declarative files.
- **FR-014**: Invalid provider files MUST produce clear, actionable validation errors.
- **FR-014a**: Structured error format MUST be consistent across all error types. Every structured error on stderr MUST include: `error` (machine-readable code), `message` (human-readable), and optionally `remediation` (actionable fix), `provider_id`, `file`, `line`, `field`.
- **FR-015**: System MUST support multiple saved locations with pincode and per-provider addresses.
- **FR-016**: System MUST automatically exclude providers that don't serve the selected location.
- **FR-017**: System MUST support per-item brand strictness preferences.
- **FR-018**: System MUST support user-defined product equivalences across providers.
- **FR-019**: Search-only providers MUST participate in comparisons with a "manual add needed" flag.
- **FR-020**: System MUST scaffold new provider configuration files with templates and authoring guides.
- **FR-021**: System MUST NOT contain any code path that places an order, completes checkout, or initiates payment.
- **FR-022**: Ambiguous product matches MUST be flagged (`needs_review: true`) rather than auto-resolved.
- **FR-023**: System MUST gracefully skip failing providers and continue comparison with remaining providers.
- **FR-023a**: When ALL enabled providers fail, System MUST return an error: `"error": "all_providers_failed"` with the list of providers and their failure reasons — no empty comparison result.
- **FR-023b**: When NO providers serve the selected location, System MUST return: `"error": "no_providers_serviceable"` with the pincode and message "No enabled providers service pincode <X>".
- **FR-024**: System MUST respect per-provider rate limits with conservative defaults (≥5 seconds between requests).
- **FR-024a**: When provider files exist in both `providers/` (bundled) and `~/.config/qcompare/providers/` (user) with the same `id`, the user's file MUST take precedence. If the user file has the same id but is named `*.disabled.yml`, the provider is excluded.
- **FR-025**: When brand-strict mode is enabled for an item and a user-defined product equivalence maps a non-matching-brand product, the equivalence MUST take precedence (user's pinned mapping overrides brand strictness), with a note in the output: "equivalence override for <item>".
- **FR-026**: If an approved plan references a provider that is now disabled or missing, System MUST return: `"error": "provider_disabled"` with the provider id and a suggestion to regenerate the plan.
- **FR-027**: System MUST reject empty or whitespace-only grocery lists with: `"error": "empty_grocery_list"` — no comparison is run.
- **FR-028**: When partial apply fails (items added to provider A but provider B fails mid-apply), System MUST report which providers succeeded and which failed. Successfully added items remain in those provider carts. The `applied_at` timestamp is recorded per-provider, not globally.
- **FR-029**: Duplicate cart detection MUST use `product_id` match first, falling back to fuzzy name match (≥0.95 confidence via RapidFuzz) when `product_id` is unavailable. Duplicates are skipped with a note.
- **FR-030**: System MUST warn when the user's configured pincode is invalid (not a valid Indian pincode format: 6 digits). Validation occurs on `locations add` and at compare time.
- **FR-031**: When two providers return the same product at the exact same unit price, tie-breaking order is: (1) lower delivery fee, (2) shorter ETA, (3) provider id alphabetically.
- **FR-032**: Provider file size MUST NOT exceed 512 KB. Files exceeding this limit are rejected with: `"error": "provider_file_too_large"`.
- **FR-033**: OAuth tokens and browser state stored in `~/.config/qcompare/state/` MUST have file permissions restricted to the owner (umask 077 or explicit `chmod 600`). No encryption at rest is required for the initial implementation, but secrets MUST NOT appear in logs, error messages, or test fixtures.
- **FR-034**: When the provider's OAuth authorization server is unreachable during token refresh, System MUST retry once after 10 seconds. If still unreachable, return: `"error": "token_refresh_failed", "remediation": "Check network or run qcompare login <provider>"`.
- **FR-035**: Approved plans stored in `~/.config/qcompare/state/plans/` MUST be retained for a maximum of 7 days. Plans older than 7 days are eligible for cleanup on next `qcompare plan` run.
- **FR-036**: System MUST emit structured JSON log lines to `~/.config/qcompare/qcompare.log` with fields: `timestamp`, `level`, `provider`, `action`, `duration_ms`. Log level defaults to `INFO` and can be set to `DEBUG` via `--verbose`.

### Key Entities

- **GroceryItem**: User-requested product — name, optional brand, size (weight/volume/count), quantity.
- **Provider**: Declarative configuration defining transport, field mappings, fees, rate limits, and capabilities for a quick-commerce app.
- **PriceQuote**: Normalized price record — unit price, pack size, stock status, ETA, provider, fetched_at timestamp, source mechanism.
- **Basket**: Collection of PriceQuotes for a single provider representing the full grocery list (or what's available).
- **Plan**: Immutable shopping strategy — two variants (single-provider, split-provider), with recommended flag and user-approved state.
- **Location**: Saved shopping location — name, pincode, per-provider address overrides.
- **CartAction**: Record of items added to a provider's cart during apply, with final totals and price drift notes.
- **ProductEquivalence**: User-defined mapping between products across providers (e.g., "Amul butter 500g" on X = "Nestle butter 500g" on Y).
- **Preference**: User configuration — brand strictness per item category, savings threshold for split-plan recommendation, max providers per basket.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new provider can be added without touching any core code — measured by adding a provider file and running a successful comparison.
- **SC-002**: Comparing 10 items across 3 providers completes in under 60 seconds wall-clock time (measured from first provider request to last response, including provider network latency and rate-limit delays).
- **SC-003**: Zero code paths exist that can place an order, complete checkout, or initiate payment — verified by code review and schema validation.
- **SC-004**: No price figure is displayed without an accompanying provider name and timestamp — verified by output inspection and schema validation (Pydantic model rejects PriceQuote without `provider_id` or `fetched_at`).
- **SC-005**: Invalid provider files produce actionable error messages that identify the file, the missing/invalid field, and the fix — verified by testing with deliberately broken files.
- **SC-006**: Failing providers are skipped and reported without blocking the overall comparison — verified by simulating provider failures.
- **SC-007**: Approved plans cannot be modified — verified by attempting post-approval mutations.

## Assumptions

- The user has active accounts on each quick-commerce provider they want to compare.
- The user runs the tool from a Linux/macOS environment with access to the provider apps via MCP, HTTP API, browser automation, or CLI.
- Provider apps support cart operations (search + add-to-cart) via at least one of the supported transport mechanisms.
- The user's network connection is stable during compare and apply operations.
- Provider rate limits tolerate human-paced requests (≥5 seconds between calls).
- The user is responsible for completing checkout manually in each provider app.
- Initial provider files are authored by AI agents following the scaffolded template and authoring guide.
- The project ships with a fake provider for testing and demonstration purposes.