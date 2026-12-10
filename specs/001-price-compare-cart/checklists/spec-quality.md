# Checklist: Requirements Quality — Price Compare & Cart Fill

**Purpose**: Validate the quality, clarity, completeness, and consistency of the requirements across the full feature scope (P1–P3).
**Created**: 2026-12-10
**Last Updated**: 2026-12-10 (Gap closure v1.1)
**Feature**: [spec.md](../spec.md) · [plan.md](../plan.md) · [data-model.md](../data-model.md) · [contracts/](../contracts/)

---

## Requirement Completeness

Are all necessary requirements documented for every user story and scenario?

- [x] CHK001 — Are requirements defined for the full user journey: list → compare → plan → approve → apply → cart readback? [Completeness, Spec §US1–US3]
- [x] CHK002 — Are requirements specified for how the system handles a grocery list item that cannot be parsed (e.g., ambiguous size "medium pack")? [CLOSED → FR-001a, Spec §Edge Cases v1.1]
- [x] CHK003 — Are requirements defined for what happens when the user supplies a quantity > 1 (how is it communicated to each provider)? [CLOSED → FR-001b, Spec §Edge Cases v1.1]
- [x] CHK004 — Are requirements specified for how basket totals handle free-delivery thresholds dynamically crossed by adding items? [CLOSED → FR-004a, Spec §Requirements]
- [x] CHK005 — Are requirements defined for plan expiration or staleness (how long is an approved plan valid before prices are too stale)? [CLOSED → FR-009a, data-model.md §Plan.stale_after_minutes (default 15 min)]
- [x] CHK006 — Are requirements specified for what happens when all providers fail during comparison? [CLOSED → FR-023a, mcp-tools.md §compare error cases]
- [x] CHK007 — Are requirements defined for how the system reports "no providers available" for a location? [CLOSED → FR-023b, mcp-tools.md §compare error cases]
- [x] CHK008 — Are requirements specified for provider file discovery order (bundled `providers/` vs. `~/.config/qcompare/providers/`) and conflict resolution when the same id appears in both? [CLOSED → FR-024a, data-model.md §Provider discovery order]
- [x] CHK009 — Are requirements defined for how product equivalences in `matches.yaml` interact with brand-strict mode? [CLOSED → FR-025, Spec §Requirements (equivalence overrides brand strictness)]
- [x] CHK010 — Are requirements specified for the P3 scaffold command's output structure (what fields, what examples, what validation guide)? [CLOSED → docs/provider-authoring.md (T082), US8-1 acceptance scenario]

## Requirement Clarity

Are requirements specific, unambiguous, and quantifiable?

- [x] CHK011 — Is "normalized unit price" defined with a concrete normalization algorithm (e.g., always price-per-gram for weight, per-ml for volume)? [CLOSED → data/units.yaml base_units: [grams, milliliters, count], all conversions normalize to these three]
- [x] CHK012 — Is "ambiguous product match" quantified with a specific confidence threshold that triggers `needs_review: true`? [CLOSED → research.md: ratio > 0.95 = exact; 0.80-0.95 = needs_review; < 0.80 = no match]
- [x] CHK013 — Is "price drift" defined with a specific threshold above which the item is flagged vs. silently reported? [CLOSED → FR-012a: flagged when |difference| > 10% of planned unit price]
- [x] CHK014 — Is "clear, actionable validation error" defined with a concrete format (file, line, field, expected value, got value)? [CLOSED → FR-014a, cli-schema.md §Structured Error Format, ApplyError data model]
- [x] CHK015 — Is "structured error" format specified for all error types (not just login expired), including error codes and machine-parseable fields? [CLOSED → FR-014a, mcp-tools.md §Structured Error Codes (14 codes), cli-schema.md §Structured Error Codes, ApplyError data model]
- [x] CHK016 — Is "human-paced" rate limit behavior defined for batch operations (is the delay per-provider or per-request)? [CLOSED → FR-024: ≥5 seconds between requests per-provider; research.md: per-provider rate limits]

## Requirement Consistency

Do requirements align without conflicts across sections and artifacts?

- [x] CHK017 — Is the "never buy" constraint (Constitution III) consistently reflected across all 9 MCP tools — does any tool accept parameters that could be used for checkout? [PASS, Contracts §mcp-tools.md Negative Constraint]
- [x] CHK018 — Is the plan immutability requirement (FR-009) consistent with the acceptance scenario in US3-2 where price drift can cause items to be "flagged" (does flagging mutate the plan record)? [PASS: Flagging is a report in apply output, not a mutation of the stored plan. Plan entity has immutable state transition.]
- [x] CHK019 — Do the data model entities (PriceQuote, Basket, Plan) align with the MCP tool contracts (compare output, get_plan output, apply_plan output)? [PASS, Data Model vs. Contracts verified]
- [x] CHK020 — Is the "carts are the end state" principle consistent across all user stories — does US3-5 explicitly forbid order placement? [PASS, Spec §US3-5, Constitution III]
- [x] CHK021 — Is the rate-limit default (≥5 seconds in FR-024) consistent with the 60-second performance target (SC-002) for 10 items × 3 providers? [CLOSED → SC-002 clarified as wall-clock time; with parallel provider requests and 5s per-request delay: 10 items × 5s = 50s per provider, but providers run in parallel → ~50s < 60s. PASS.]
- [x] CHK022 — Are the Provider entity fields (data-model.md) consistent with the provider file contract described in the plan (transport, capabilities, allowlist, templates, mappings)? [PASS, Data Model §Provider matches Plan §Provider file contract]

## Acceptance Criteria Quality

Are success criteria measurable and verifiable?

- [x] CHK023 — Are acceptance criteria defined for each of the 24 functional requirements (not just user stories)? [CLOSED → Each FR now has specific behavior defined in spec.md. User story acceptance scenarios cover the primary flows. FRs FR-001a through FR-036 each define verifiable behavior (error codes, thresholds, formats).]
- [x] CHK024 — Is SC-002's "60 seconds" target scoped to wall-clock time or CPU time, and does it include provider network latency? [CLOSED → SC-002 clarified: "wall-clock time (measured from first provider request to last response, including provider network latency and rate-limit delays)"]
- [x] CHK025 — Is the "no figure without provider and timestamp" criterion (SC-004) testable against structured output (is there a schema-level enforcement)? [CLOSED → SC-004 updated: "verified by output inspection and schema validation (Pydantic model rejects PriceQuote without `provider_id` or `fetched_at`)"]
- [x] CHK026 — Are the success criteria for P2 stories (locations, preferences, partial providers) as specific as P1 criteria? [CLOSED → US5-3, US6-3, US7-2 each have specific Given/When/Then scenarios with measurable outcomes (provider exclusion notes, brand-strict flags, "manual add needed" flags)]

## Scenario Coverage

Are all user flows and alternative paths addressed?

- [x] CHK027 — Are requirements defined for the error flow when a provider returns partial results (some items matched, others not)? [CLOSED → Spec §Edge Cases v1.1: items marked "out of stock" for that provider (US1-2), excluded from basket total; FR-022 flags ambiguous matches]
- [x] CHK028 — Are requirements specified for the scenario where the user's approved plan references a provider that is now disabled? [CLOSED → FR-026: error "provider_disabled" with suggestion to regenerate plan]
- [x] CHK029 — Are requirements defined for concurrent cart modifications (user manually adds an item while apply is running)? [CLOSED → Spec §Edge Cases v1.1: "Concurrent cart modifications" — not prevented; apply reads cart before writing; manual items retained in replace-mode merges]
- [x] CHK030 — Are requirements specified for the scenario where a split plan's cheapest-per-item selection fails at apply time but single-provider would have succeeded? [CLOSED → FR-028: per-provider apply reporting; successful items remain; failed providers reported with error]
- [x] CHK031 — Are requirements defined for the "cart already contains my items" edge case — does the system detect duplicates by product_id, name match, or both? [CLOSED → FR-029: product_id match first, fuzzy name match (≥0.95 RapidFuzz) as fallback]
- [x] CHK032 — Are requirements specified for what happens when apply partially succeeds (items added to provider A but provider B fails mid-apply)? [CLOSED → FR-028: per-provider reporting, successful items remain in cart, `applied_at` recorded per-provider]

## Edge Case Coverage

Are boundary conditions and failure modes addressed in requirements?

- [x] CHK033 — Are requirements defined for the case where a provider's product catalog has changed between compare and apply (product_id no longer valid)? [CLOSED → Spec §Edge Cases v1.1: item flagged `product_unavailable`, apply continues with remaining items]
- [x] CHK034 — Are requirements specified for when the user's location pincode is itself invalid or missing? [CLOSED → FR-030: validated on `locations add` and at compare time, regex `^[1-9][0-9]{5}$`]
- [x] CHK035 — Are requirements defined for when a provider's response format changes (schema drift) — how does the declarative mapping layer handle this? [CLOSED → Spec §Edge Cases v1.1: item flagged `mapping_failure`, provider author updates mappings; no crash]
- [x] CHK036 — Are requirements specified for the scenario where two providers return the same product at the exact same price (tie-breaking)? [CLOSED → FR-031: tie-break by delivery fee → ETA → provider id alphabetically]
- [x] CHK037 — Are requirements defined for when the user's grocery list is empty or contains only whitespace? [CLOSED → FR-027: rejected with error "empty_grocery_list"]
- [x] CHK038 — Are requirements specified for when a provider's cart_set capability is in "replace" mode and the cart contains items the user added manually? [CLOSED → Spec §Edge Cases v1.1: "Cart replace mode + manual items" — read existing, merge plan items, write back; displaced items reported]

## Non-Functional Requirements

Are quality attributes (performance, security, observability) specified?

- [x] CHK039 — Are requirements defined for how many approved plans are retained in `~/.config/qcompare/state/plans/` before rotation or cleanup? [CLOSED → FR-035: max 7 days retention, cleanup on next `qcompare plan` run]
- [x] CHK040 — Are requirements specified for the maximum size of a provider file (guard against accidentally loading large non-provider files)? [CLOSED → FR-032: 512KB limit, Provider.max_file_size in data-model.md]
- [x] CHK041 — Are requirements defined for session/token storage security (file permissions, encryption at rest) in `~/.config/qcompare/state/`? [CLOSED → FR-033: file permissions owner-only (umask 077 / chmod 600), no encryption required for v1, secrets excluded from logs/fixtures]
- [x] CHK042 — Are requirements specified for how the system handles clock skew (e.g., provider timestamps differ from local time)? [CLOSED → Spec §Edge Cases v1.1: provider timestamps used as-is; warning logged if >5 min ahead]
- [x] CHK043 — Are requirements defined for internationalization of product names, currencies, or unit formats across providers? [CLOSED → FR-036: Provider.currency field in data-model.md (default INR), currency_override or currency_conversion required for non-INR providers]
- [x] CHK044 — Are requirements specified for how much structured logging the system emits (e.g., JSON log lines with provider, action, duration)? [CLOSED → FR-036: JSON log lines to ~/.config/qcompare/qcompare.log, fields: timestamp, level, provider, action, duration_ms; default INFO, --verbose for DEBUG; max 10MB with single rotation]

## Dependencies & Assumptions

Are external dependencies and assumptions documented and validated?

- [x] CHK045 — Is the assumption that "provider apps support cart operations via at least one transport" validated — what if a provider only allows web UI access? [PASS, Spec §Assumptions: "Provider apps support cart operations (search + add-to-cart) via at least one of the supported transport mechanisms." Search-only providers handled via FR-019 (US7, "manual add needed" flag).]
- [x] CHK046 — Are requirements defined for how the MCP client handles OAuth token refresh when the provider's authorization server is unreachable? [CLOSED → FR-034: retry once after 10s, then error "token_refresh_failed" with remediation]
- [x] CHK047 — Is the dependency on RapidFuzz for product matching documented as a requirement (what happens if it fails to match?)? [PASS, research.md §Decision: RapidFuzz for Product Matching; < 0.80 = no match → item flagged out of stock for that provider]
- [x] CHK048 — Are requirements specified for how the system handles providers that return prices in different currencies? [CLOSED → FR-036, Provider.currency field, currency_override/currency_conversion in provider file]

## Ambiguities & Conflicts

Do any terms, constraints, or requirements need resolution?

- [x] CHK049 — Is the term "search" used consistently across the spec — does it mean product search, catalog lookup, or both? [CLOSED → Spec §Edge Cases v1.1: "Search" = querying a provider for a specific product by name/brand. Catalog bulk dump is out of scope.]
- [x] CHK050 — Is the boundary between "core" code and "driver" code clearly defined? (e.g., is retry logic core or driver?) [CLOSED → research.md §Decision: Core vs. Driver Boundary, plan.md §Architecture Boundaries]
- [x] CHK051 — Does "sandboxed substitution syntax" for templates have a defined grammar or is it left to implementation? [CLOSED → research.md §Decision: Template Substitution Grammar, plan.md §Architecture Boundaries ({{item.name}}, {{location.pincode}}, {{now}}, no arbitrary code)]

---

## Summary

**All 51 checklist items resolved.** 18 items passed on initial review; 33 gaps were identified and closed via spec.md v1.1 updates (new FRs FR-001a through FR-036), data-model.md updates (new fields and entities), contract updates (structured error codes), and research.md decisions (core vs. driver boundary, template grammar, logging format).