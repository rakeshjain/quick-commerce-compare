# Fix All Open Questions

## High Priority
- [x] 3. Add structured logging (JSON to ~/.config/qcompare/qcompare.log)
- [x] 4. Implement OAuth token refresh with 10s retry in mcp.py
- [x] 7. Add currency conversion for non-INR providers
- [x] 11. Make price drift threshold configurable in Preference model

## Medium Priority
- [x] 2. Add cleanup_old_plans() call in cli.py plan command
- [x] 6. Fix split plan fee calculation to use FeeCalculator
- [x] 9. Add concurrent modification handling in apply.py
- [x] 13. Implement tie-breaking: delivery fee → ETA → provider ID
- [x] 14. Add duplicate cart detection (product_id then fuzzy name)
- [x] 15. Add clock skew handling (>5 min future warning)

## Low Priority
- [x] 5. Make browser headless configurable via provider config/env
- [x] 8. Complete MCP tool schemas validation
- [x] 10. Add file size enforcement in loader.py