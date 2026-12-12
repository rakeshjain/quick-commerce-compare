# Troubleshooting Guide

## Common Errors

### Configuration Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `No default location set` | No location configured | Run `qcompare locations add home --pincode 110001 --default` |
| `Invalid pincode` | Pincode not 6 digits starting with 1-9 | Use valid Indian pincode (e.g., 110001, 400001) |
| `Location 'X' not found` | Location name typo or not added | Check `qcompare locations list` |
| `Config file not found` | First run, no config created | Run any command to auto-create, or `qcompare locations add` |

### Provider Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `No enabled providers available` | No providers in enabled state | Check `qcompare providers list`, enable providers |
| `Provider 'X' not found or disabled` | Provider file missing or disabled | Add provider file to `~/.config/qcompare/providers/` or remove `.disabled` suffix |
| `Provider does not serve pincode` | Pincode not in provider's `serves_pincodes` | Add pincode to provider file or use different location |
| `Provider does not support search capability` | Missing `search` in capabilities | Add `search` to provider capabilities |
| `Provider missing capability: cart_set` | Provider can't write to cart | Provider is search-only; manual add needed |
| `Provider file too large` | File > 512KB | Reduce file size (remove comments, split providers) |
| `Duplicate provider ID` | Same ID in user + bundled or same dir | Rename one provider or remove duplicate |

### Comparison Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `Grocery list is empty` | No items provided | Use `--item` flags or stdin JSON |
| `All providers failed` | All enabled providers errored | Check provider test output, network connectivity |
| `No providers serviceable` | No providers serve the pincode | Check pincode, provider `serves_pincodes` |
| `Item unavailable on all providers` | Product not found | Check spelling, try broader search term |

### Plan Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `Plan 'X' not found` | Plan ID wrong or not saved | Run `qcompare plans list` to see valid IDs |
| `Plan is not approved` | Plan in draft status | Run `qcompare apply <id> --approve` or approve separately |
| `Plan is stale (>15 min)` | Approved too long ago | Run `qcompare plan` to generate fresh plan |
| `Plan references disabled provider` | Provider disabled after plan creation | Regenerate plan with `qcompare plan` |

### Apply Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `Login expired for provider` | Session/token expired | Run `qcompare providers test <provider_id>` to re-authenticate |
| `Provider down` | Network or provider outage | Check network, try again later |
| `Rate limited` | Too many requests | Wait before retrying (check `rate_limit_seconds`) |
| `Price drift >10%` | Price changed since plan | Review drift report, re-run plan if needed |
| `Cart replaced, items displaced` | Provider uses REPLACE mode | Check displaced items list, re-add manually |
| `Product unavailable at apply time` | Product removed/changed | Item flagged `product_unavailable`, re-compare |

### Transport Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `HTTP error: 401` | Invalid/missing API key | Check `secrets` file, provider auth |
| `HTTP error: 404` | Wrong endpoint URL | Verify provider `request_templates` URLs |
| `MCP connection failed` | MCP server not running | Check MCP config, stdio command or SSE URL |
| `Browser error: selector not found` | Site structure changed | Update browser action selectors in provider file |
| `CLI error: command not found` | Provider CLI not installed | Install provider CLI tool, check PATH |

## Debugging Steps

### 1. Verify Configuration
```bash
qcompare locations list --json
qcompare preferences show --json
qcompare providers list --json
qcompare matches list --json
```

### 2. Test Provider
```bash
qcompare providers test <provider_id> --json
```

### 3. Validate Provider File
```bash
qcompare providers validate ~/.config/qcompare/providers/<provider>.yaml --json
```

### 4. Run with Verbose Output
```bash
qcompare --verbose compare --item "Milk 1L"
```

### 5. Check Plan Details
```bash
qcompare plans show <plan_id> --json
```

### 6. Test MCP Server
```bash
qcompare-mcp-server
# Check stdin/stdout for protocol messages
```

## Common Scenarios

### "Comparison returns no results"
1. Check `qcompare providers list` - are providers enabled?
2. Check `qcompare locations list` - is pincode valid?
3. Run `qcompare providers test <id>` - does provider work?
4. Check item spelling - try simpler search terms

### "Plan recommends single provider but split looks cheaper"
1. Check `split_savings_threshold` in preferences (default 10%)
2. Compare actual totals including fees
3. Split plan uses simplified fee calculation

### "Apply fails with login expired"
1. Run `qcompare providers test <provider_id>`
2. For browser providers: check browser profile has valid login
3. For HTTP/MCP: check secrets file has valid credentials

### "Price drift detected"
1. Check drift report in apply output
2. If drift >10%, consider re-running plan
3. Small drift (<10%) is normal, items still added

### "Cart items not appearing after apply"
1. Check provider uses `cart_mode: append` or `replace`
2. For REPLACE mode: check displaced items report
3. Verify `cart_set` capability enabled

## Getting Help

1. Run command with `--json` for structured output
2. Check `qcompare --help` for all options
3. Review [Provider Authoring Guide](provider-authoring.md) for provider issues
4. Check [GitHub Issues](https://github.com/rakeshjain/qcompare/issues) for known bugs
5. File new issue with:
   - Command that failed
   - Full error output (with `--json`)
   - Provider file (sanitized)
   - Steps to reproduce