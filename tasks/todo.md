# Codebase Audit & Improvement Tasks

## 1. CODEBASE HEALTH & READABILITY
- [x] Refactor long functions into smaller, single-purpose functions
  - [x] `compare.py: _search_provider` → extracted `_search_and_match_item`, `_create_price_quote`, `_create_basket`, `_convert_quotes_currency`
  - [x] `apply.py: _apply_to_provider` → extracted `_load_existing_cart`, `_get_final_cart`, `_check_displaced_items`, `_apply_single_item`, `_check_price_drift`, `_handle_apply_error`
  - [x] `cli.py: compare/plan` commands → extracted `_parse_grocery_items`, `_read_items_from_stdin`, `_get_items_or_exit`, `_get_location_or_exit`, `_run_comparison`, `_print_comparison_results`, `_print_plans`
  - [x] `mcp_server.py: _tool_get_carts` → driver creation already shared via imports
- [x] Improve variable/function naming for clarity
- [x] Remove redundant code (e.g., duplicated item parsing)
- [x] Add meaningful docstrings where logic is complex
- [x] Ensure consistent type annotations

## 2. ARCHITECTURE & CODE STYLE CONSISTENCY
- [x] Verify folder structure follows industry standards
- [x] Ensure ruff/mypy configs are optimal
- [x] Run linting and fix all issues

## 3. COMMUNITY ONBOARDING FOUNDATIONS
- [x] Create CONTRIBUTING.md with setup, testing, PR workflow
- [x] README.md is already comprehensive
- [x] Issue templates are complete (bug_report.yml, feature_request.yml)

## 4. VERIFICATION
- [x] Run all tests to ensure no regressions (262 passed, 3 skipped)
- [x] Run ruff check (all passed)
- [x] Run mypy check (success: no issues found)