# Dependencies

## Runtime Dependencies

| Package | Version | Purpose | Where Used |
|---------|---------|---------|------------|
| `pydantic` | >=2.10 | Data validation, settings, serialization | All models, config, schemas |
| `typer` | >=0.12 | CLI framework | `interfaces/cli.py` |
| `mcp` | >=1.0 | Model Context Protocol SDK | `drivers/mcp.py`, `interfaces/mcp_server.py` |
| `httpx` | >=0.27 | Async HTTP client | `drivers/http.py` |
| `playwright` | >=1.40 | Browser automation | `drivers/browser.py` |
| `jsonpath-ng` | >=1.6 | JSONPath extraction | `drivers/http.py`, `registry/schema.py` |
| `rapidfuzz` | >=3.8 | Fuzzy string matching | `core/matching.py` |
| `pyyaml` | >=6.0 | YAML parsing | `config.py`, `registry/loader.py`, `registry/validation.py` |

## Development Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `pytest` | >=8.3 | Test framework |
| `pytest-asyncio` | >=0.23 | Async test support |
| `pytest-mock` | >=3.14 | Mocking utilities |
| `ruff` | >=0.5 | Linting and formatting |
| `mypy` | >=1.11 | Static type checking |
| `pip-audit` | >=2.7 | Security vulnerability scanning |

## Dependency Rationale

### Pydantic v2
- **Why:** Fast, modern validation with Rust core; v2 has better performance and stricter typing
- **Alternative considered:** dataclasses + manual validation (too verbose), attrs (less features)

### Typer
- **Why:** Built on Click, native async support, automatic help generation, Rich integration
- **Alternative considered:** Click (more verbose), argparse (no Rich, less ergonomic)

### MCP SDK
- **Why:** Official Python SDK for Model Context Protocol; required for MCP server/client
- **Alternative considered:** Custom implementation (reinventing protocol)

### httpx
- **Why:** Async-first, HTTP/2 support, compatible with asyncio
- **Alternative considered:** aiohttp (larger), requests (sync only)

### Playwright
- **Why:** Reliable cross-browser automation, persistent contexts, good async API
- **Alternative considered:** Selenium (slower, flakier), raw CDP (complex)

### jsonpath-ng
- **Why:** Standard JSONPath implementation, supports all JSONPath features
- **Alternative considered:** jmespath (different syntax), custom extraction (brittle)

### RapidFuzz
- **Why:** Fast fuzzy matching (C++ backend), multiple algorithms, Pythonic API
- **Alternative considered:** fuzzywuzzy (slower, pure Python), difflib (limited)

### PyYAML
- **Why:** Standard YAML parser, safe_load prevents code execution
- **Alternative considered:** ruamel.yaml (more features, larger)

### Ruff
- **Why:** Extremely fast (Rust), replaces flake8+isort+black, configurable
- **Alternative considered:** flake8+black+isort (slower, multiple tools)

### MyPy
- **Why:** Industry standard static type checker, catches bugs early
- **Alternative considered:** pyright (faster, but less mature ecosystem)

## Version Pinning Strategy

- **Runtime:** Minimum versions with upper bounds only if breaking changes known
- **Dev:** Pinned to recent stable versions in `uv.lock`
- **Updates:** Dependabot configured for weekly checks (`.github/dependabot.yml`)

## Security

- `pip-audit` runs in CI on every PR
- No known vulnerabilities in current dependencies
- All dependencies from PyPI (no git dependencies)

## License Compatibility

All dependencies use permissive licenses (MIT, Apache-2.0, BSD):
- pydantic: MIT
- typer: MIT
- mcp: MIT
- httpx: BSD-3-Clause
- playwright: Apache-2.0
- jsonpath-ng: MIT
- rapidfuzz: MIT
- pyyaml: MIT
- pytest: MIT
- ruff: MIT
- mypy: MIT
- pip-audit: MIT

Compatible with project's MIT license.