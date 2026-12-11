# Tasks: Price Compare & Cart Fill

**Input**: Design documents from `/specs/001-price-compare-cart/`

**Prerequisites**: plan.md (complete), spec.md (8 user stories), data-model.md (9 entities), contracts/ (MCP tools, CLI schema), research.md (8 decisions)

**Tests**: Included — spec requires test-first approach (Constitution X).

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., [US1], [US2])
- Include exact file paths in descriptions

## Path Conventions

- **Source**: `src/qcompare/` (Python package)
- **Tests**: `tests/` (unit, integration, contract)
- **Providers**: `providers/` (bundled YAML files)
- **Data**: `data/` (units.yaml, fees.yaml)
- **User config**: `~/.config/qcompare/` (runtime, not in repo)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [X] T001 Initialize Python 3.12 project with pyproject.toml, uv.lock, and dependencies (pydantic>=2, typer, mcp, httpx, playwright, jsonpath-ng, rapidfuzz, pytest, pyyaml)
- [X] T002 [P] Create project directory structure: src/qcompare/{core/,registry/,drivers/,interfaces/}, tests/{unit/,integration/,contract/}, providers/, data/, docs/
- [X] T003 [P] Configure pytest with recorded fixtures strategy in pyproject.toml (no live network in tests)
- [X] T004 [P] Create data/units.yaml with unit normalization rules (g→grams, kg→grams, ml→milliliters, l→milliliters, nos→count, pcs→count)
- [X] T005 [P] Create data/fees.yaml with default fee rule structure (delivery, handling, small_cart_fee, free_delivery_threshold, minimum_order_value)
- [X] T005b [P] Implement structured error format module in src/qcompare/errors.py (ApplyError model, error code registry, JSON stderr output per cli-schema.md)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST complete before ANY user story can be implemented. Includes the OAuth spike (highest-risk unknown per research.md).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T006 Implement Pydantic v2 Provider schema model in src/qcompare/registry/schema.py (id, display_name, transport, capabilities, allowlist, request_templates, response_mappings, cart, rate_limit, serves_pincodes)
- [X] T007 [P] Implement provider file validation with actionable error messages in src/qcompare/registry/validation.py
- [X] T008 [P] Implement capability check utility in src/qcompare/registry/capability.py
- [X] T009 Implement provider file loader in src/qcompare/registry/loader.py (load from providers/ and ~/.config/qcompare/providers/, conflict resolution for duplicate ids)
- [X] T010 Implement generic MCP transport driver in src/qcompare/drivers/mcp.py (stdio + remote, OAuth 2.1 + PKCE flow)
- [X] T011 [P] Implement generic HTTP transport driver in src/qcompare/drivers/http.py (httpx-based)
- [X] T012 [P] Implement generic browser transport driver in src/qcompare/drivers/browser.py (Playwright persistent profiles)
- [X] T013 [P] Implement generic CLI transport driver in src/qcompare/drivers/cli.py (subprocess)
- [X] T014 Implement Pydantic models in src/qcompare/core/models.py (GroceryItem, PriceQuote, Basket, Plan, CartAction, Location, ProductEquivalence, Preference, PriceDriftRecord, ApplyError) with new fields: Plan.stale_after_minutes, Plan.max_retention_days, PriceDriftRecord.drift_flag, Provider.currency, Location.pincode validation (FR-009a, FR-030, FR-035)
- [X] T015 Implement unit normalization engine in src/qcompare/core/units.py (reads data/units.yaml)
- [X] T016 Implement product matching engine in src/qcompare/core/matching.py (RapidFuzz with configurable confidence thresholds)
- [X] T017 Implement fee calculation engine in src/qcompare/core/fees.py (reads per-provider fee rules from data/fees.yaml + provider overrides)
- [X] T018 Implement user config loader in src/qcompare/config.py (load ~/.config/qcompare/config.yaml for locations, preferences)
- [X] T019 [SPIKE] Prove OAuth 2.1 + PKCE authentication and search against one real MCP provider — validate transport driver works end-to-end

**Checkpoint**: Foundation ready — user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Compare Prices Across Providers (Priority: P1) 🎯 MVP

**Goal**: Given a grocery list and saved location, search every enabled provider and return normalized comparison with basket totals.

**Independent Test**: Submit a 3-item list against the fake provider and verify normalized unit prices, provider timestamps, and basket totals.

### Implementation for User Story 1

- [X] T020 [US1] Implement comparison orchestrator in src/qcompare/compare.py (iterate enabled providers, call search per item, collect PriceQuotes, compute Basket totals with fees)
- [X] T021 [P] [US1] Create fake provider file in providers/fake.yaml with all capabilities (serviceability, search, cart_get, cart_set, fees)
- [X] T022 [P] [US1] Create test fixture responses in tests/fixtures/recorded/fake-search.json (recorded provider responses for fake provider search capability)
- [X] T023 [US1] Implement Typer CLI compare command in src/qcompare/interfaces/cli.py (--location, --item, --brand, --size, --quantity, --json)
- [X] T024 [US1] Implement MCP tool: compare in src/qcompare/interfaces/mcp_server.py (accept items + location, return baskets with provenance)
- [X] T025 [US1] Implement graceful degradation in src/qcompare/compare.py (skip failing providers, continue with remaining, report gaps)
- [X] T026 [US1] Implement price provenance enforcement in src/qcompare/compare.py (reject PriceQuotes without fetched_at or source)
- [X] T027 [US1] Implement ambiguous match flagging in src/qcompare/core/matching.py (set needs_review=true when confidence < threshold)
- [X] T028 [P] [US1] Create unit test for unit normalization in tests/unit/test_units.py (with recorded fixtures)
- [X] T029 [P] [US1] Create unit test for product matching in tests/unit/test_matching.py (RapidFuzz confidence thresholds)
- [X] T030 [P] [US1] Create unit test for fee calculation in tests/unit/test_fees.py (delivery, handling, small-cart surcharges)
- [X] T031 [US1] Create integration test for compare flow with fake provider in tests/integration/test_compare.py

**Checkpoint**: US1 complete — price comparison works independently with fake provider

---

## Phase 4: User Story 2 - Generate and Approve Shopping Plans (Priority: P1)

**Goal**: Produce two candidate plans (single-provider cheapest, split-per-item cheapest) with recommendation logic based on savings threshold.

**Independent Test**: Feed recorded comparison fixtures into the planner and verify two plans are produced, recommendation follows threshold rule, and plans are immutable once approved.

### Implementation for User Story 2

- [X] T032 [US2] Implement plan generation engine in src/qcompare/core/planner.py (single-provider variant, split-per-item variant)
- [X] T033 [US2] Implement recommendation logic in src/qcompare/core/planner.py (compare savings vs. configured threshold, cap providers per basket)
- [X] T034 [US2] Implement plan immutability via SHA-256 hash in src/qcompare/core/models.py (plan_id derived from hash, reject mutations after approval)
- [X] T035 [US2] Implement plan storage in src/qcompare/config.py (write approved plans to ~/.config/qcompare/state/plans/<plan_id>.json)
- [X] T036 [US2] Implement Typer CLI plan command in src/qcompare/interfaces/cli.py (generate plans from comparison, --threshold, --json)
- [X] T037 [US2] Implement MCP tool: get_plan in src/qcompare/interfaces/mcp_server.py (generate and return plans)
- [X] T038 [P] [US2] Create unit test for plan generation in tests/unit/test_planner.py (single vs. split variants)
- [X] T039 [P] [US2] Create unit test for plan immutability in tests/unit/test_plan_immutability.py (reject post-approval mutations)
- [X] T040 [US2] Create integration test for plan workflow in tests/integration/test_plan.py (compare → generate plans → approve)

**Checkpoint**: US2 complete — plan generation works independently

---

## Phase 5: User Story 3 - Apply Plan to Provider Carts (Priority: P1)

**Goal**: After plan approval, add items to each provider's cart, re-read carts, and report final totals with price drift.

**Independent Test**: Approve a plan against the fake provider and verify items appear in cart, final totals are reported with provider and timestamp, and price drift is flagged.

### Implementation for User Story 3

- [X] T041 [US3] Implement apply engine in src/qcompare/apply.py (price re-verification at apply time, cart add per provider)
- [X] T042 [US3] Implement price drift detection in src/qcompare/apply.py (compare apply-time prices vs. plan prices, record PriceDriftRecord)
- [X] T043 [US3] Implement cart read-merge-write logic in src/qcompare/apply.py (handle replace-mode carts: read existing, merge plan items, write back)
- [X] T044 [US3] Implement structured error handling in src/qcompare/apply.py (login_expired, provider_down, cart_replaced — with remediation commands)
- [X] T045 [US3] Implement Typer CLI apply command in src/qcompare/interfaces/cli.py (--plan-id, --approve, --json)
- [X] T046 [US3] Implement MCP tool: apply_plan in src/qcompare/interfaces/mcp_server.py (requires approved plan_id)
- [X] T047 [US3] Implement MCP tool: get_carts in src/qcompare/interfaces/mcp_server.py (read current cart state)
- [X] T048 [P] [US3] Create unit test for price drift detection in tests/unit/test_drift.py
- [X] T049 [P] [US3] Create unit test for cart read-merge-write in tests/unit/test_cart_modes.py
- [X] T050 [US3] Create integration test for apply flow with fake provider in tests/integration/test_apply.py

**Checkpoint**: US3 complete — full compare → plan → apply flow works end-to-end

---

## Phase 6: User Story 4 - Manage Providers by Dropping Files (Priority: P1)

**Goal**: Add, remove, enable, disable, validate, and test providers via declarative files. Bad files produce clear validation errors.

**Independent Test**: Drop a valid fake provider file and an invalid one, verify validation loads the valid one and produces actionable errors for the invalid one.

### Implementation for User Story 4

- [ ] T051 [US4] Implement Typer CLI providers list command in src/qcompare/interfaces/cli.py (show all providers with status, capabilities)
- [ ] T052 [US4] Implement Typer CLI providers validate command in src/qcompare/interfaces/cli.py (validate provider file, output actionable errors)
- [ ] T053 [US4] Implement Typer CLI providers test command in src/qcompare/interfaces/cli.py (run capability test against live provider)
- [ ] T054 [US4] Implement provider enable/disable via file convention in src/qcompare/registry/loader.py (.disabled.yml suffix excludes provider)
- [ ] T055 [US4] Implement MCP tool: list_providers in src/qcompare/interfaces/mcp_server.py
- [ ] T056 [US4] Implement MCP tool: validate_provider in src/qcompare/interfaces/mcp_server.py
- [ ] T057 [US4] Implement MCP tool: test_provider in src/qcompare/interfaces/mcp_server.py
- [ ] T058 [P] [US4] Create unit test for provider validation errors in tests/unit/test_validation.py
- [ ] T059 [P] [US4] Create unit test for provider loading in tests/unit/test_loader.py
- [ ] T060 [US4] Create contract test for provider schema in tests/contract/test_provider_schema.py (JSON Schema generation from Pydantic)

**Checkpoint**: US4 complete — provider management works independently

---

## Phase 7: User Story 5 - Manage Multiple Locations (Priority: P2)

**Goal**: Save several locations (home, office), each with pincode and per-provider address. Exclude providers that don't serve a location.

**Independent Test**: Configure 2 locations and run compare against each, verifying providers are filtered by serviceability.

### Implementation for User Story 5

- [ ] T061 [US5] Implement Location model persistence in src/qcompare/config.py (save/load locations from config.yaml)
- [ ] T062 [US5] Implement serviceability check in src/qcompare/compare.py (filter providers by serves_pincodes and location pincode)
- [ ] T063 [US5] Implement per-provider address override in src/qcompare/compare.py (use location.provider_addresses when calling provider)
- [ ] T064 [US5] Implement Typer CLI locations list command in src/qcompare/interfaces/cli.py
- [ ] T065 [US5] Implement Typer CLI locations add command in src/qcompare/interfaces/cli.py (--pincode, --address)
- [ ] T066 [US5] Implement Typer CLI locations remove command in src/qcompare/interfaces/cli.py
- [ ] T067 [US5] Implement MCP tool: check_serviceability in src/qcompare/interfaces/mcp_server.py
- [ ] T068 [P] [US5] Create unit test for serviceability filtering in tests/unit/test_serviceability.py
- [ ] T069 [US5] Create integration test for multi-location compare in tests/integration/test_locations.py

**Checkpoint**: US5 complete — location management works independently

---

## Phase 8: User Story 6 - Preferences and Product Matching (Priority: P2)

**Goal**: Configure brand strictness per item and define pinned equivalences across providers.

**Independent Test**: Set brand-strict preference and equivalence mapping, verify matches respect both.

### Implementation for User Story 6

- [ ] T070 [US6] Implement Preference model persistence in src/qcompare/config.py (split_savings_threshold, max_providers_per_basket, brand_strictness, default_location)
- [ ] T071 [US6] Implement ProductEquivalence loading in src/qcompare/config.py (read ~/.config/qcompare/matches.yaml)
- [ ] T072 [US6] Implement brand-strict filtering in src/qcompare/core/matching.py (skip non-matching brands when strict mode is on)
- [ ] T073 [US6] Implement equivalence-based matching in src/qcompare/core/matching.py (user-defined mappings override fuzzy matching)
- [ ] T074 [P] [US6] Create unit test for brand-strict matching in tests/unit/test_brand_strict.py
- [ ] T075 [P] [US6] Create unit test for product equivalences in tests/unit/test_equivalences.py

**Checkpoint**: US6 complete — preferences and matching work independently

---

## Phase 9: User Story 7 - Search-Only Partial Providers (Priority: P2)

**Goal**: Providers that can only search still participate in comparison and are marked "manual add needed".

**Independent Test**: Configure a search-only fake provider and verify it appears in comparisons with the "manual add needed" flag.

### Implementation for User Story 7

- [ ] T076 [US7] Implement search-only provider flagging in src/qcompare/compare.py (mark PriceQuotes from providers without cart_set capability)
- [ ] T077 [US7] Implement search-only handling in planner in src/qcompare/core/planner.py (note manual add required in plan output)
- [ ] T078 [P] [US7] Create search-only provider fixture in tests/fixtures/search-only-provider.yaml
- [ ] T079 [US7] Create integration test for search-only provider flow in tests/integration/test_partial_provider.py

**Checkpoint**: US7 complete — partial providers work independently

---

## Phase 10: User Story 8 - Scaffold New Provider Files (Priority: P3)

**Goal**: Scaffold a new provider file template and provide a guide for AI agents to write provider files.

**Independent Test**: Run the scaffold command and verify a valid template is produced with all required fields documented.

### Implementation for User Story 8

- [ ] T080 [US8] Implement Typer CLI providers scaffold command in src/qcompare/interfaces/cli.py (generate template provider file)
- [ ] T081 [US8] Create provider file template with all required fields, examples, and validation rules in src/qcompare/registry/ (embedded template string or file)
- [ ] T082 [US8] Write provider authoring guide in docs/provider-authoring.md (step-by-step guide for AI agents to write provider files by inspecting the app)
- [ ] T083 [US8] Create unit test for scaffold output validation in tests/unit/test_scaffold.py

**Checkpoint**: US8 complete — provider scaffolding works independently

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] T084 [P] Implement structured error format across all error paths in src/qcompare/ (JSON on stderr with error code, message, remediation)
- [ ] T085 [P] Implement rate limiting enforcement in src/qcompare/compare.py (per-provider delays, ≥5s default, refuse zero-delay)
- [ ] T086 Implement MCP stdio server entrypoint in src/qcompare/interfaces/mcp_server.py (full server with all 9 tools: list_providers, check_serviceability, search, compare, get_plan, apply_plan, get_carts, validate_provider, test_provider)
- [ ] T087 Implement allowlist enforcement engine (refuse any tool/endpoint not in provider's allowlist per Constitution III)
- [ ] T088 [P] Run full integration test suite end-to-end (compare → plan → apply with fake provider)
- [ ] T089 Update docs/provider-authoring.md with real examples from fake provider
- [ ] T090 Validate quickstart.md scenarios all pass

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories
- **User Stories (Phase 3–10)**: All depend on Foundational phase completion
  - US1–US4 (P1) can proceed in parallel after Phase 2
  - US5–US7 (P2) can proceed after Phase 2 (independent of US1–US4)
  - US8 (P3) can proceed after Phase 2 (independent)
- **Polish (Final Phase)**: Depends on all desired user stories being complete

### User Story Dependencies

- **US1 (Compare)**: Can start after Foundational (Phase 2) — no dependencies on other stories
- **US2 (Plan)**: Can start after Foundational (Phase 2) — uses models from T014, but no dependency on US1 implementation
- **US3 (Apply)**: Can start after Foundational (Phase 2) — depends on US2 plan model, but not US2 implementation tasks
- **US4 (Manage Providers)**: Can start after Foundational (Phase 2) — registry layer is shared, but CLI commands are independent
- **US5 (Locations)**: Can start after Foundational (Phase 2) — independent
- **US6 (Preferences)**: Can start after Foundational (Phase 2) — independent
- **US7 (Partial Providers)**: Can start after US1 or independently — extends compare.py
- **US8 (Scaffold)**: Can start after Foundational (Phase 2) — independent

### Within Each User Story

- Models before services
- Services before endpoints
- Core implementation before integration
- Story complete before moving to next priority

### Parallel Opportunities

- All Setup tasks marked [P] can run in parallel
- All Foundational tasks marked [P] can run in parallel (T007, T008, T011, T012, T013, T028-T030)
- Once Foundational phase completes, all user stories can start in parallel
- Within a story, unit tests marked [P] can run in parallel with implementation (test-first)
- Different user stories can be worked on in parallel by different team members

---

## Implementation Strategy

### MVP First (US1 + US2 + US3)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories, includes OAuth spike)
3. Complete Phase 3: US1 Compare
4. Complete Phase 4: US2 Plan
5. Complete Phase 5: US3 Apply
6. **STOP and VALIDATE**: Full compare → plan → apply flow with fake provider
7. Deploy/demo if ready

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add US1 (Compare) → Test independently → Core value
3. Add US2 (Plan) → Test independently → Decision engine
4. Add US3 (Apply) → Test independently → Full MVP
5. Add US4 (Manage Providers) → Test independently → Provider lifecycle
6. Add US5 (Locations) → Test independently → Multi-location
7. Add US6 (Preferences) → Test independently → Personalization
8. Add US7 (Partial Providers) → Test independently → Search-only support
9. Add US8 (Scaffold) → Test independently → Provider authoring
10. Polish → Full validation

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together (includes T019 spike)
2. Once Foundational is done:
   - Developer A: US1 → US2 → US3 (critical path)
   - Developer B: US4 → US5 (provider management)
   - Developer C: US6 → US7 → US8 (preferences, edge cases)
3. Stories complete and integrate independently

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- [SPIKE] T019 is highest-risk unknown — resolve early in Foundational phase
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence