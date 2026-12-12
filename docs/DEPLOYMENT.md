# Deployment Guide

## Build

### Package Build
```bash
# Using uv (recommended)
uv build

# Using pip
pip install build
python -m build
```

Output: `dist/qcompare-<version>.tar.gz` and `dist/qcompare-<version>-py3-none-any.whl`

### Development Install
```bash
# Editable install with dev dependencies
pip install -e ".[dev]"

# Or with uv
uv sync --all-extras
```

## CI/CD Pipeline

### GitHub Actions (`.github/workflows/ci.yml`)

**Triggers:** Push to main, Pull requests to main

**Jobs:**

#### lint-and-test
- Runs on ubuntu-latest
- Steps:
  1. Checkout code
  2. Setup Python 3.12
  3. Install uv
  4. Install dependencies: `uv sync --all-extras`
  5. Run Ruff: `uv run ruff check .`
  6. Run MyPy: `uv run mypy src/`
  7. Run Tests: `uv run pytest tests/ -v --tb=short`
  8. Security audit: `uv run pip-audit --desc --format=json --output=security-report.json`

#### release
- Runs on tag push (`refs/tags/*`)
- Needs: lint-and-test
- Steps:
  1. Checkout code
  2. Setup Python 3.12
  3. Install uv
  4. Install dependencies
  5. Build package: `uv build`
  6. Publish to PyPI: `pypa/gh-action-pypi-publish@release/v1`

### Required Secrets (GitHub)
- `PYPI_API_TOKEN` - For PyPI publishing

## Environments

### Local Development
```bash
# Install
pip install -e ".[dev]"

# Run CLI
qcompare --help

# Run MCP server
qcompare-mcp-server
```

### Production Installation
```bash
# From PyPI
pip install qcompare

# Or with uv
uv pip install qcompare
```

### MCP Server Deployment
For use with AI agents (Claude Desktop, etc.):

1. Install qcompare on the machine running the agent
2. Configure MCP client:
```json
{
  "mcpServers": {
    "qcompare": {
      "command": "qcompare-mcp-server"
    }
  }
}
```

## Release Process

### Version Bumping
1. Update version in `pyproject.toml`:
```toml
[project]
version = "0.2.0"
```

2. Create changelog entry (if CHANGELOG.md exists)

3. Commit and tag:
```bash
git add pyproject.toml
git commit -m "chore(release): bump version to 0.2.0"
git tag v0.2.0
git push origin main --tags
```

4. GitHub Actions automatically:
   - Runs CI on tag
   - Builds package
   - Publishes to PyPI

### Pre-release Checklist
- [ ] All tests pass locally
- [ ] Ruff linting clean
- [ ] MyPy type checking clean
- [ ] Security audit clean
- [ ] Version bumped in pyproject.toml
- [ ] Tag follows semantic versioning (vX.Y.Z)

## Infrastructure

### No External Infrastructure Required
qcompare is a local-first CLI tool with optional MCP server. No:
- Database servers
- Message queues
- Load balancers
- Kubernetes clusters

### User Data Storage
All user data stored locally:
- `~/.config/qcompare/config.yaml` - Locations, preferences
- `~/.config/qcompare/matches.yaml` - Product equivalences
- `~/.config/qcompare/state/plans/` - Approved plans
- `~/.config/qcompare/state/secrets/` - API keys, OAuth tokens
- `~/.config/qcompare/browser_profiles/` - Playwright profiles
- `~/.config/qcompare/providers/` - User provider files

### Permissions
All config directories/files created with restrictive permissions:
- Directories: 700 (owner only)
- Files: 600 (owner read/write only)

## Rollback

### Package Rollback
If bad release published to PyPI:
```bash
# Yank release (PyPI)
# Or publish patch version
git tag v0.2.1
git push origin v0.2.1
```

### Local Rollback
```bash
# Reinstall previous version
pip install qcompare==0.1.0
```

## Monitoring

### Health Checks
- CLI: `qcompare --help` returns 0
- MCP Server: `qcompare-mcp-server` starts without error
- Provider test: `qcompare providers test fake` succeeds

### Logs
Structured JSON logs (when implemented per FR-036):
- Location: `~/.config/qcompare/qcompare.log`
- Fields: timestamp, level, provider, action, duration_ms
- Levels: INFO (default), DEBUG (with --verbose)

## Security Considerations

- No secrets in code or logs
- OAuth tokens stored with 600 permissions
- TLS required for HTTP transports
- Allowlist enforcement per provider
- Rate limiting ≥5 seconds default

See [Security Guide](SECURITY.md) for details.