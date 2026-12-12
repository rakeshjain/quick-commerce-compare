# Development Guide

## Workflow

### Branching (GitHub Flow)
- `main` is the only permanent branch - always deployable
- Create feature branches from `main`:
  - Features: `feat/short-description`
  - Bug fixes: `fix/short-description`
  - Chores: `chore/short-description`
- Branch names: lowercase, hyphen-separated
- Never commit directly to `main`

### Commit Messages (Conventional Commits)
```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types:** feat, fix, docs, chore, refactor, test
**Subject:** max 72 chars, imperative mood ("add login" not "added login")

**Examples:**
```
feat(compare): add parallel provider search
fix(apply): handle rate limit errors gracefully
docs(readme): update quick start guide
chore(deps): upgrade pydantic to 2.10
```

### Pull Request Process
1. Create branch from `main`
2. Make small, focused commits
3. Push and open PR
4. PR title matches branch type and description
5. PR description explains what and why
6. After review and CI pass → merge to `main`
7. Delete feature branch

### CI Pipeline
Runs on every push/PR to `main`:
1. Ruff linting
2. MyPy type checking
3. pytest (unit + integration)
4. pip-audit security scan

## Coding Conventions

### Python Style
- **Line length:** 100 chars (Ruff configured)
- **Quotes:** Double quotes (Ruff configured)
- **Type hints:** Required for public APIs, encouraged everywhere
- **Imports:** Grouped (stdlib, third-party, local), sorted
- **Async:** Use `async/await` throughout; no sync blocking in async functions

### Naming
- **Classes:** PascalCase (`PlanGenerator`)
- **Functions/Variables:** snake_case (`compare_prices`)
- **Constants:** UPPER_SNAKE_CASE (`EXACT_THRESHOLD`)
- **Private:** Leading underscore (`_internal_method`)

### Error Handling
- Use structured `ApplyError` for all user-facing errors
- Wrap in `QCompareError` for exceptions
- Never expose secrets in error messages
- Include remediation action in every error

### Testing
- Write tests alongside features (not after)
- Unit tests in `tests/unit/` - fast, isolated, mocked
- Integration tests in `tests/integration/` - real fixtures
- Use `pytest-asyncio` for async tests
- Fixtures in `tests/fixtures/`

## Adding a Feature

### 1. Plan
- Create spec in `specs/<feature-id>/spec.md`
- Define data model in `specs/<feature-id>/data-model.md`
- Create tasks in `specs/<feature-id>/tasks.md`

### 2. Implement
- Add models to `src/qcompare/core/models.py`
- Add domain logic to appropriate core module
- Add CLI command in `src/qcompare/interfaces/cli.py`
- Add MCP tool in `src/qcompare/interfaces/mcp_server.py`
- Add transport support if needed

### 3. Test
- Unit tests for new logic
- Integration tests for end-to-end flows
- Update existing tests if behavior changes

### 4. Document
- Update relevant docs in `docs/`
- Add/update provider-authoring.md if provider-related

### 5. Review
- Self-review: run lint, type-check, tests
- Open PR with clear description

## Adding a New Provider

### 1. Scaffold Template
```bash
qcompare providers scaffold my-provider "My Provider" --transport http --output my-provider.yaml
```

### 2. Configure Provider
Edit the generated template:
- Set `id`, `display_name`, `transport`
- Add `capabilities` (min: search)
- Configure `request_templates` for each capability
- Set `response_mappings` for field extraction
- Add `fees` overrides if needed
- Set `serves_pincodes` if limited

### 3. Validate
```bash
qcompare providers validate my-provider.yaml
```

### 4. Test
```bash
qcompare providers test my-provider
```

### 5. Install
Place in `~/.config/qcompare/providers/my-provider.yaml`

### 6. Use
```bash
qcompare compare --item "Milk 1L" --provider my-provider
```

## Adding a New Transport

### 1. Create Driver
Create `src/qcompare/drivers/new_transport.py`:
```python
class NewTransportDriver:
    async def __aenter__(self): ...
    async def __aexit__(self, *args): ...
    
    async def search_products(self, query, pincode, address=None): ...
    async def check_serviceability(self, pincode, address=None): ...
    async def get_cart(self): ...
    async def set_cart(self, items, mode="append"): ...
    async def get_fees(self, cart_items, pincode): ...
```

### 2. Add Factory
```python
async def create_new_transport_driver(provider: Provider) -> NewTransportDriver:
    return NewTransportDriver(provider)
```

### 3. Register
Add to `_create_driver()` in:
- `src/qcompare/compare.py`
- `src/qcompare/apply.py`
- `src/qcompare/interfaces/mcp_server.py`

### 4. Add Transport Type
Add to `TransportType` enum in `src/qcompare/core/models.py`

### 5. Test
Create test fixtures and integration tests.

## Debugging Tips

### Enable Verbose Logging
```bash
qcompare --verbose compare --item "Milk 1L"
```

### Inspect Provider Files
```bash
qcompare providers list --json
qcompare providers validate providers/fake.yaml --json
```

### Test Provider Live
```bash
qcompare providers test fake --json
```

### View Saved Plans
```bash
qcompare plans list --json
qcompare plans show <plan-id> --json
```

### Check Configuration
```bash
qcompare locations list --json
qcompare preferences show --json
qcompare matches list --json
```

### MCP Server Debugging
Run server directly:
```bash
qcompare-mcp-server
```
Check stdin/stdout for protocol messages.

### Common Issues

| Issue | Debug Steps |
|-------|-------------|
| Provider not found | Check `qcompare providers list`, verify file in `~/.config/qcompare/providers/` |
| No serviceable providers | Check pincode in location, provider `serves_pincodes` |
| Price mismatch | Check unit normalization, provider fee overrides |
| Plan not applying | Check plan status (must be approved), provider cart_set capability |
| Auth errors | Run `qcompare providers test <id>` to re-authenticate |

## Project Structure for New Code

```
src/qcompare/
├── core/
│   ├── models.py          # Add new Pydantic models
│   ├── <new_domain>.py    # Add domain logic
├── drivers/
│   ├── <new_transport>.py # Add transport driver
├── interfaces/
│   ├── cli.py             # Add CLI commands
│   ├── mcp_server.py      # Add MCP tools
├── registry/
│   ├── schema.py          # Add provider schema fields
```

## Dependencies

### Adding New Dependencies
1. Add to `pyproject.toml` under `dependencies` or `dev-dependencies`
2. Run `uv sync` or `pip install -e ".[dev]"`
3. Update `docs/DEPENDENCIES.md` with rationale

### Current Major Dependencies
| Package | Purpose | Version |
|---------|---------|---------|
| pydantic | Data validation | >=2.10 |
| typer | CLI framework | >=0.12 |
| mcp | MCP protocol | >=1.0 |
| httpx | HTTP client | >=0.27 |
| playwright | Browser automation | >=1.40 |
| rapidfuzz | Fuzzy matching | >=3.8 |
| jsonpath-ng | JSONPath extraction | >=1.6 |
| pyyaml | YAML parsing | >=6.0 |
| pytest | Testing | >=8.3 |
| ruff | Linting | >=0.5 |
| mypy | Type checking | >=1.11 |

## Release Process

1. Update version in `pyproject.toml`
2. Update CHANGELOG (if exists)
3. Create and push tag: `git tag v0.2.0 && git push origin v0.2.0`
4. GitHub Actions `release` job builds and publishes to PyPI
5. Verify package on PyPI

## Code Quality Checks

```bash
# Lint
ruff check .

# Type check
mypy src/

# Tests
pytest

# Security audit
pip-audit --desc
```

All must pass before merging to `main`.