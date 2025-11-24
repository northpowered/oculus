# Operator Tests

Unit tests for the Oculus Kubernetes operator.

## Running Tests

### Run all tests

```bash
# Using uv
uv run pytest

# Or using Make
make test
```

### Run specific test files

```bash
uv run pytest tests/test_models.py
uv run pytest tests/test_handlers.py
```

### Run tests with coverage

```bash
uv run pytest --cov=oculus_operator --cov-report=html
```

Coverage report will be generated in `htmlcov/index.html`.

### Run tests by marker

```bash
# Run only unit tests
uv run pytest -m unit

# Run only webhook tests
uv run pytest -m webhook

# Run integration tests
uv run pytest -m integration
```

### Run with verbose output

```bash
uv run pytest -v
```

## Test Structure

```
tests/
├── __init__.py
├── conftest.py              # Shared fixtures
├── test_models.py          # Pydantic model tests
├── test_serialization.py   # Serialization utility tests
├── test_handlers.py        # Handler and webhook tests
├── test_oculus_handler.py  # OculusDeploymentManager tests
└── test_tenant_handler.py  # TenantManager tests
```

## Test Categories

- **Unit tests** (`@pytest.mark.unit`): Fast, isolated tests that don't require external dependencies
- **Webhook tests** (`@pytest.mark.webhook`): Tests for webhook validation logic
- **Integration tests** (`@pytest.mark.integration`): Tests that require Kubernetes cluster (not yet implemented)

## Writing Tests

### Example test

```python
import pytest
from oculus_operator.models import OculusSpec

@pytest.mark.unit
class TestOculusSpec:
    def test_valid_spec(self, sample_oculus_platform_spec):
        """Test valid OculusPlatform spec."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        assert spec.namespace == "oculus"
```

### Using fixtures

Fixtures are defined in `conftest.py`:

- `sample_oculus_platform_spec`: Sample OculusPlatform spec in Kubernetes format
- `sample_tenant_spec`: Sample Tenant spec in Kubernetes format
- `mock_k8s_api_exception_404`: Mock 404 ApiException
- `mock_k8s_core_v1`: Mock Kubernetes CoreV1Api
- And more...

## Test Coverage

Current test coverage includes:

- ✅ Pydantic model validation
- ✅ CRD serialization/deserialization
- ✅ Webhook validation logic
- ✅ Handler functions
- ✅ Manager classes (with mocked Kubernetes API)

## Continuous Integration

Tests should be run in CI/CD pipelines before merging code. The test suite is designed to:

- Run quickly (< 1 minute)
- Not require external dependencies (Kubernetes cluster)
- Provide good coverage of business logic

