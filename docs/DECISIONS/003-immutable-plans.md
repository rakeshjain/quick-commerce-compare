# ADR-003: Immutable Approved Plans

## Status
Accepted

## Date
2026-12-10

## Context
Shopping plans must be trustworthy - once a user approves a plan, the prices and items shouldn't change unexpectedly. Plans are generated from live price data but become the "contract" for apply.

## Decision
Plans are immutable after approval:
1. Content hash (SHA-256) computed on creation from variant + basket items
2. State machine: DRAFT → APPROVED → APPLIED (one-way transitions)
3. `verify_immutable()` checks hash matches current content
4. `mark_approved()` and `mark_applied()` enforce valid transitions
5. Staleness check: plans >15 min old warn at apply time

## Consequences

### Positive
- **Trust**: Users know plan won't change after approval
- **Auditability**: Hash proves plan content at approval time
- **Safety**: Prevents accidental/modification after approval
- **Staleness detection**: Automatic warning for old plans

### Negative
- **No edits**: Can't tweak approved plan (must regenerate)
- **Storage**: Must persist full plan content (not just ID)
- **Hash computation**: Adds complexity to Plan model

## Implementation
- `src/qcompare/core/models.py` - Plan model with hash, state transitions
- `src/qcompare/apply.py` - Validates status, checks staleness
- `src/qcompare/config.py` - Plan persistence (JSON with datetime handling)

## Related
- ADR-004: Price Drift Detection at Apply Time