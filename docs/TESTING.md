# Testing Guide

## Test Strategy

| Layer | Location | Purpose | Speed |
|-------|----------|---------|-------|
| Unit | `tests/unit/` | Test individual functions/classes in isolation | Fast (<1s) |
| Integration | `tests/integration/` | Test end-to-end flows with fake provider | Medium (5-30s) |
| Contract | `tests/contract/` | Validate provider schema contracts | Fast |

## Running Tests

```bash
# All tests
pytest

# Unit tests only
pytest tests/unit/

# Integration tests only
pytest tests/integration/

# With coverage
pytest --cov=src/qcompare

# Specific test file
pytest tests/unit/test_units.py -v

# Specific test
pytest tests/unit/test_units.py::TestUnitNormalizer::test_normalize_grams -v

# Parallel (if pytest-xdist installed)
pytest -n auto
```

## Test Structure

### Unit Tests (`tests/unit/`)

| File | Tests |
|------|-------|
| `test_units.py` | UnitNormalizer parsing, normalization, pricing |
| `test_fees.py` | FeeCalculator default/override calculations |
| `test_matching.py` | ProductMatcher fuzzy matching, equivalences, brand strict |
| `test_planner.py` | PlanGenerator single/split plans, recommendations |
| `test_loader.py` | ProviderLoader loading, precedence, disabled files |
| `test_validation.py` | Provider file validation, error messages |
| `test_cart_modes.py` | ApplyEngine replace/append cart logic |
| `test_brand_strict.py` | Brand strictness in matching |
| `test_equivalences.py` | Product equivalence handling |
| `test_serviceability.py` | Pincode serviceability checks |
| `test_plan_immutability.py` | Plan hash verification, state transitions |
| `test_drift.py` | Price drift detection |
| `test_scaffold.py` | Provider template generation |

### Integration Tests (`tests/integration/`)

| File | Tests |
|------|-------|
| `test_compare.py` | Full comparison flow with fake provider |
| `test_apply.py` | Full apply flow with plan approval |
| `test_plan.py` | Plan generation from comparison |
| `test_locations.py` | Location CRUD operations |
| `test_partial_provider.py` | Search-only provider handling |

### Contract Tests (`tests/contract/`)

| File | Tests |
|------|-------|
| `test_provider_schema.py` | ProviderFile schema validation |

## Fixtures

### Recorded Provider Responses (`tests/fixtures/recorded/`)
- `fake-search.json` - Product search results
- `fake-serviceability.json` - Serviceability check
- `fake-fees.json` - Fee calculation
- `fake-cart_get.json` - Cart contents

### Test HTTP Driver (`tests/fixtures/http_driver.py`)
`TestHTTPTransportDriver` - Returns recorded fixtures instead of making live requests.

**Usage in tests:**
```python
from unittest.mock import patch
from tests.fixtures.http_driver import create_test_http_driver

@patch("qcompare.drivers.http.create_http_driver", side_effect=create_test_http_driver)
async def test_compare(mock_driver):
    baskets = await compare_prices(items, location)
    assert len(baskets) > 0
```

### Common Fixtures (`conftest.py` patterns)
```python
@pytest.fixture
def sample_location():
    return Location(name="home", pincode="110001", is_default=True)

@pytest.fixture
def sample_items():
    return [
        GroceryItem(name="Amul Milk", brand="Amul", size="1L", quantity=1),
        GroceryItem(name="Brown Bread", brand="Modern", size="400g", quantity=1),
    ]
```

## Writing Tests

### Unit Test Pattern
```python
import pytest
from qcompare.core.units import UnitNormalizer

class TestUnitNormalizer:
    @pytest.fixture
    def normalizer(self):
        return UnitNormalizer()
    
    def test_normalize_grams(self, normalizer):
        result = normalizer.normalize("500g")
        assert result is not None
        assert result.base_unit == "grams"
        assert result.amount == 500.0
```

### Async Test Pattern
```python
import pytest
from qcompare.compare import compare_prices

@pytest.mark.asyncio
async def test_compare_returns_baskets(sample_items, sample_location):
    with patch("qcompare.drivers.http.create_http_driver", side_effect=create_test_http_driver):
        baskets = await compare_prices(sample_items, sample_location)
        assert len(baskets) > 0
```

### Integration Test Pattern
```python
import pytest
from qcompare.apply import apply_plan
from qcompare.config import save_plan

@pytest.mark.asyncio
async def test_apply_approved_plan(approved_plan, sample_location):
    with patch("qcompare.drivers.http.create_http_driver", side_effect=create_test_http_driver):
        results = await apply_plan(approved_plan.plan_id, sample_location)
        assert "fake" in results
        assert results["fake"].success is True
```

## Test Utilities

### Creating Mock Data
```python
from qcompare.core.models import (
    PriceQuote, Basket, FeeBreakdown, NormalizedUnit, Currency, MatchConfidence
)
from datetime import datetime

def create_mock_quote(item_name, provider_id, unit_price):
    return PriceQuote(
        provider_id=provider_id,
        item_name=item_name,
        matched_product_name=f"{item_name} - {provider_id}",
        unit_price=unit_price,
        normalized_unit=NormalizedUnit(
            base_unit="grams", amount=500, original_unit="g", original_amount=500
        ),
        total_price=unit_price * 500,
        quantity=1,
        currency=Currency.INR,
        fetched_at=datetime.utcnow(),
        confidence=MatchConfidence.EXACT,
    )
```

## Coverage

```bash
# Run with coverage
pytest --cov=src/qcompare --cov-report=term-missing

# HTML report
pytest --cov=src/qcompare --cov-report=html
```

**Target:** >80% coverage for core modules

## Continuous Integration

CI runs on every push/PR (`.github/workflows/ci.yml`):
```yaml
- name: Run Tests
  run: uv run pytest tests/ -v --tb=short
```

## Test Data Management

### Adding New Fixtures
1. Record real provider response
2. Save to `tests/fixtures/recorded/fake-<capability>.json`
3. Update `TestHTTPTransportDriver` if needed

### Fake Provider
The `providers/fake.yaml` provider is used for all integration tests. It simulates all capabilities with canned responses.

## Debugging Tests

```bash
# Verbose output
pytest tests/unit/test_units.py -v -s

# Stop on first failure
pytest -x

# Run failed tests only
pytest --lf

# Debug with pdb
pytest --pdb
```

## Mocking Guidelines

1. **Mock at the boundary** - Mock drivers, not internal functions
2. **Use fixtures** - Share common mock setups via fixtures
3. **Patch correctly** - Patch where the object is used, not where defined
4. **Async mocks** - Use `AsyncMock` for async methods

```python
from unittest.mock import AsyncMock, patch

mock_driver = AsyncMock()
mock_driver.search_products = AsyncMock(return_value=[...])
mock_driver.__aenter__ = AsyncMock(return_value=mock_driver)
mock_driver.__aexit__ = AsyncMock(return_value=None)

with patch("qcompare.compare.create_http_driver", return_value=mock_driver):
    # test code
```

## Performance

- Unit tests: < 1 second total
- Integration tests: < 30 seconds total
- Use `asyncio.gather` in tests where appropriate
- Avoid real network calls in tests