# Observability

## Logging

### Current State
- No structured logging implementation yet
- Spec FR-036 requires JSON log lines to `~/.config/qcompare/qcompare.log`
- Fields: `timestamp`, `level`, `provider`, `action`, `duration_ms`
- Levels: INFO (default), DEBUG (with `--verbose`)

### Planned Implementation
```python
import structlog
import json
from datetime import datetime

logger = structlog.get_logger()

def log_action(provider: str, action: str, duration_ms: int, **kwargs):
    logger.info(
        "provider_action",
        timestamp=datetime.utcnow().isoformat(),
        level="INFO",
        provider=provider,
        action=action,
        duration_ms=duration_ms,
        **kwargs
    )
```

### Log File
- Location: `~/.config/qcompare/qcompare.log`
- Format: JSON lines
- Rotation: Not implemented (manual cleanup)

## Metrics

### Not Currently Implemented
Planned metrics for future:
- Comparison latency (per provider, total)
- Apply success rate (per provider)
- Price drift frequency
- Provider error rates
- Cache hit rates (for OAuth tokens)

### Potential Tools
- Prometheus client for metrics endpoint
- OpenTelemetry for distributed tracing
- Custom counters in application code

## Monitoring

### Health Checks
```bash
# CLI health
qcompare --help

# Provider health
qcompare providers test <provider_id> --json

# Plan health
qcompare plans list --json
```

### Error Tracking
All errors output as structured JSON to stderr:
```json
{
  "error_code": "provider_down",
  "message": "Provider 'fake' is unreachable",
  "remediation": "Check network connectivity and provider status. Try again later.",
  "provider_id": "fake"
}
```

## Error Handling

### Error Categories

| Category | Handling |
|----------|----------|
| Validation | Fail fast with actionable error |
| Transport | Graceful degradation, continue with other providers |
| Authentication | Structured error with remediation command |
| Rate limiting | Wait and retry (configurable) |
| Provider down | Skip provider, report in results |

### Error Propagation
1. Transport errors → `ApplyError` with `TRANSPORT_*` codes
2. Provider errors → `ApplyError` with `PROVIDER_*` codes
3. Apply errors → Per-provider `ApplyResult` with `error` field
4. Fatal errors → `QCompareError` raised, caught at CLI/MCP layer

### Retry Logic
- OAuth token refresh: 1 retry after 10 seconds (FR-034)
- HTTP requests: No automatic retry (rate limited instead)
- MCP connections: No automatic retry

## Debugging

### Verbose Mode
```bash
qcompare --verbose compare --item "Milk 1L"
```
Enables DEBUG level logging (when implemented).

### MCP Server Debugging
```bash
# Run directly to see protocol messages
qcompare-mcp-server
```

### Provider Test Output
```bash
qcompare providers test fake --json
```
Shows capability test results with timing.

## Future Enhancements

1. **Structured logging** with structlog
2. **Metrics endpoint** (Prometheus)
3. **Distributed tracing** (OpenTelemetry)
4. **Log aggregation** (Loki, ELK)
5. **Alerting** on error rates
6. **Dashboard** for comparison/apply metrics