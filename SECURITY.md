# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 0.1.x   | :white_check_mark: |
| < 0.1   | :x:                |

## Reporting a Vulnerability

Please report security vulnerabilities to: **security@rakeshjain.example.com**

Do not file public issues for security vulnerabilities. We will:
1. Acknowledge receipt within 48 hours
2. Provide a timeline for fix within 5 business days
3. Keep you informed of progress

## Security Features

- **No checkout/payment code paths** - Constitution III prohibits any order placement code
- **Structured error handling** - No secrets in error messages
- **Secrets management** - OAuth tokens stored with 600 permissions
- **Rate limiting** - Per-provider configurable delays (≥5s default)
- **Allowlist enforcement** - Only declared endpoints/tools accessible per provider
- **Input validation** - Pydantic v2 models with strict validation

## Threat Model

| Threat | Mitigation |
|--------|------------|
| Credential leakage | Secrets stored in restricted files (600), never in logs |
| Unauthorized API access | Allowlist per provider, only declared capabilities |
| Rate limiting abuse | Per-provider configurable delays (≥5s) |
| Data injection | JSONPath extraction, Pydantic validation |
| MITM on HTTP | TLS required for all HTTP transports |