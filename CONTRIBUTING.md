# Contributing to qcompare

Thank you for your interest in contributing! This guide will help you set up your development environment and understand our contribution workflow.

## Table of Contents

1. [Code of Conduct](#code-of-conduct)
2. [Getting Started](#getting-started)
3. [Development Environment Setup](#development-environment-setup)
4. [Running Tests](#running-tests)
5. [Code Style & Linting](#code-style--linting)
6. [Pull Request Workflow](#pull-request-workflow)
7. [Commit Message Conventions](#commit-message-conventions)
8. [Project Structure](#project-structure)

---

## Code of Conduct

By participating in this project, you agree to abide by our [Code of Conduct](CODE_OF_CONDUCT.md). Please be respectful and constructive in all interactions.

---

## Getting Started

### Prerequisites

- **Python 3.12+** (required)
- **uv** (recommended) or pip
- **Git**

### Quick Setup with uv (Recommended)

```bash
# Clone the repository
git clone https://github.com/your-org/quick-commerce-compare.git
cd quick-commerce-compare

# Install with all dev dependencies
uv sync --dev

# Or if using pip
pip install -e ".[dev]"
```

### Verify Installation

```bash
# Run tests
uv run pytest

# Or with pip
pytest

# Run linter
uv run ruff check .

# Type check
uv run mypy src/
```

---

## Development Environment Setup

### 1. Fork and Clone

```bash
# Fork on GitHub, then clone your fork
git clone https://github.com/YOUR_USERNAME/quick-commerce-compare.git
cd quick-commerce-compare

# Add upstream remote
git remote add upstream https://github.com/your-org/quick-commerce-compare.git
```

### 2. Create a Feature Branch

```bash
# Update main
git checkout main
git pull upstream main

# Create feature branch
git checkout -b feat/your-feature-name
# or for bug fixes
git checkout -b fix/your-bug-fix
```

### 3. Install Pre-commit Hooks (Optional but Recommended)

```bash
uv run pre-commit install
```

This runs ruff and mypy on every commit.

---

## Running Tests

### All Tests

```bash
uv run pytest
```

### Specific Test Suites

```bash
# Unit tests only
uv run pytest tests/unit/

# Integration tests only
uv run pytest tests/integration/

# Contract tests only
uv run pytest tests/contract/

# Specific test file
uv run pytest tests/unit/test_matching.py

# With verbose output
uv run pytest -v tests/unit/test_matching.py

# With coverage
uv run pytest --cov=qcompare --cov-report=html
```

### Test Configuration

Tests use pytest with these key configurations (in `pyproject.toml`):
- `asyncio_mode = "auto"`
- `testpaths = ["tests"]`
- `python_files = ["test_*.py"]`
- `addopts = "-v --tb=short"`

### Test Fixtures

Common fixtures are defined in:
- `tests/fixtures/http_driver.py` - Mock HTTP driver for integration tests
- `tests/conftest.py` - Shared fixtures (if exists)

---

## Code Style & Linting

### Linter: Ruff

We use **Ruff** for linting and formatting (configured in `pyproject.toml`):

```bash
# Check for issues
uv run ruff check .

# Auto-fix issues
uv run ruff check . --fix

# Format code
uv run ruff format .
```

Key Ruff settings:
- Line length: 100 characters
- Quote style: Double quotes
- Target: Python 3.12
- Select rules: E, F, I, N, W, UP, B, C4, SIM, T20
- Per-file ignores for tests (S101, S106, E501, etc.)

### Type Checker: MyPy

```bash
uv run mypy src/
```

MyPy settings:
- Python 3.12
- `warn_return_any = true`
- `no_implicit_optional = true`
- Various disabled error codes for gradual typing

### Pre-commit

```bash
# Run all pre-commit hooks
uv run pre-commit run --all-files
```

---

## Pull Request Workflow

### 1. Before Submitting

Ensure your branch:
- [ ] Passes all tests (`pytest`)
- [ ] Passes linting (`ruff check .`)
- [ ] Passes type checking (`mypy src/`)
- [ ] Has clear, descriptive commit messages
- [ ] Includes tests for new functionality
- [ ] Updates documentation if needed

### 2. Push and Create PR

```bash
# Push to your fork
git push origin feat/your-feature-name

# Create PR on GitHub targeting main branch
```

### 3. PR Requirements

- **Title**: Use conventional commit format (see below)
- **Description**: Explain what and why (not how)
- **Link related issues**: `Fixes #123` or `Relates to #456`
- **Screenshots**: For CLI/UI changes
- **Test plan**: How to verify the change

### 4. Review Process

1. Automated checks run (tests, lint, type check)
2. Maintainer review (1-2 reviewers)
3. Address feedback with follow-up commits
4. Squash and merge when approved

### 5. After Merge

```bash
# Delete your branch
git checkout main
git pull upstream main
git branch -d feat/your-feature-name
git push origin --delete feat/your-feature-name
```

---

## Commit Message Conventions

We follow **Conventional Commits** specification:

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types

| Type | Description |
|------|-------------|
| `feat` | New feature |
| `fix` | Bug fix |
| `docs` | Documentation changes |
| `chore` | Maintenance, dependencies, tooling |
| `refactor` | Code restructuring without behavior change |
| `test` | Adding/updating tests |
| `perf` | Performance improvements |
| `security` | Security fixes |

### Scopes

Common scopes: `cli`, `compare`, `apply`, `providers`, `matching`, `units`, `fees`, `planner`, `config`, `drivers`, `registry`, `mcp`, `tests`

### Examples

```bash
feat(cli): add --dry-run flag to apply command
fix(matching): handle case-insensitive brand matching
docs: update provider authoring guide with browser example
chore(deps): update pydantic to 2.10
refactor(compare): extract price quote creation to separate method
test(units): add test for milliliter to liter conversion
```

### Rules

- Subject line: max 72 chars, imperative mood ("add" not "added")
- Body: wrap at 72 chars, explain "what" and "why"
- Footer: reference issues, breaking changes

---

## Project Structure

```
quick-commerce-compare/
├── .github/                    # GitHub workflows, issue templates
│   ├── ISSUE_TEMPLATE/         # Bug report, feature request templates
│   └── workflows/              # CI/CD pipelines
├── .specify/                   # Spec-driven development artifacts
├── data/                       # Static data files (units.yaml, fees.yaml)
├── docs/                       # Comprehensive documentation
│   ├── DECISIONS/              # Architectural decision records
│   └── MODULES/                # Module-level documentation
├── providers/                  # Bundled provider YAML files
├── src/qcompare/               # Main source code
│   ├── __init__.py             # Public API exports
│   ├── __main__.py             # Entry point
│   ├── apply.py                # Plan application engine
│   ├── compare.py              # Price comparison orchestrator
│   ├── config.py               # User configuration management
│   ├── core/                   # Core business logic
│   │   ├── fees.py             # Fee calculation
│   │   ├── matching.py         # Product matching
│   │   ├── models.py           # Pydantic data models
│   │   ├── planner.py          # Plan generation
│   │   └── units.py            # Unit normalization
│   ├── drivers/                # Transport drivers
│   │   ├── browser.py          # Playwright browser automation
│   │   ├── cli.py              # CLI transport
│   │   ├── http.py             # HTTP/REST transport
│   │   └── mcp.py              # MCP transport
│   ├── errors.py               # Structured error handling
│   ├── interfaces/             # User interfaces
│   │   ├── cli.py              # Typer CLI
│   │   └── mcp_server.py       # MCP stdio server
│   └── registry/               # Provider registry
│       ├── capability.py       # Capability checks
│       ├── loader.py           # Provider loading
│       ├── schema.py           # Provider file schema
│       ├── templates.py        # Provider templates
│       └── validation.py       # Provider validation
├── tests/                      # Test suite
│   ├── contract/               # Contract/schema tests
│   ├── integration/            # Integration tests
│   ├── unit/                   # Unit tests
│   └── fixtures/               # Test fixtures
├── pyproject.toml              # Project config (deps, tools)
├── uv.lock                     # Locked dependencies
├── README.md                   # Project overview
├── CONTRIBUTING.md             # This file
├── SECURITY.md                 # Security policy
└── LICENSE                     # MIT License
```

---

## Adding a New Provider

1. Create provider YAML in `providers/` (for bundled) or user config directory
2. Use `qcompare providers scaffold` to generate template
3. Test with `qcompare providers test <provider-id>`
4. Add to documentation if bundled

See [Provider Authoring Guide](docs/provider-authoring.md) for details.

---

## Questions?

- Check existing [issues](https://github.com/your-org/quick-commerce-compare/issues)
- Read [documentation](docs/)
- Open a [discussion](https://github.com/your-org/quick-commerce-compare/discussions)

---

## License

By contributing, you agree that your contributions will be licensed under the MIT License.