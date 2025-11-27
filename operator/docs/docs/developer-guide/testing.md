# Testing

Comprehensive guide to testing the Oculus Operator.

## Overview

The Oculus Operator uses **pytest** for testing with support for:

- **Unit tests**: Test individual components in isolation
- **Integration tests**: Test component interactions
- **Webhook tests**: Test validation webhooks
- **Mock support**: Mock Kubernetes API calls
- **Code coverage**: Track test coverage

## Running Tests

### Quick Start

```bash
# Run all tests
uv run pytest

# Run with verbose output
uv run pytest -v

# Run specific file
uv run pytest tests/test_handlers.py

# Run specific test
uv run pytest tests/test_handlers.py::test_create_platform

# Stop on first failure
uv run pytest -x

# Run last failed tests
uv run pytest --lf
```

### With Coverage

```bash
# Run with coverage
uv run pytest --cov=oculus_operator

# Generate HTML report
uv run pytest --cov=oculus_operator --cov-report=html

# View coverage
open htmlcov/index.html

# Show missing lines
uv run pytest --cov=oculus_operator --cov-report=term-missing
```

### By Test Category

Tests are organized with pytest markers:

```bash
# Unit tests only
uv run pytest -m unit

# Integration tests only
uv run pytest -m integration

# Webhook validation tests only
uv run pytest -m webhook

# Exclude integration tests
uv run pytest -m "not integration"
```

## Test Structure

### Directory Layout

```
tests/
├── conftest.py              # Pytest fixtures
├── test_handlers.py         # Kopf handler tests
├── test_models.py           # Pydantic model tests
├── test_builders/           # Builder tests
│   ├── test_mimir_builder.py
│   ├── test_loki_builder.py
│   └── test_gateway_builder.py
├── test_generators/         # Generator tests
│   ├── test_deployment_generator.py
│   └── test_service_generator.py
├── test_renderers/          # Renderer tests
│   ├── test_mimir_renderer.py
│   └── test_loki_renderer.py
└── fixtures/                # Test data
    ├── sample_specs.py
    └── mock_resources.py
```

### Test Categories

Tests are marked with decorators:

```python
import pytest

@pytest.mark.unit
def test_unit_example():
    """Fast, isolated unit test."""
    pass

@pytest.mark.integration
def test_integration_example():
    """Integration test with dependencies."""
    pass

@pytest.mark.webhook
def test_webhook_example():
    """Webhook validation test."""
    pass
```

## Writing Tests

### Unit Tests

Test individual functions/classes in isolation:

```python
import pytest
from oculus_operator.models import OculusSpec, MimirConfig

@pytest.mark.unit
def test_oculusspec_defaults():
    """Test OculusSpec default values."""
    spec = OculusSpec(
        namespace="test",
        storage={
            "backend": "s3",
            "s3": {
                "endpoint": "s3.amazonaws.com",
                "region": "us-east-1",
                "bucketName": "test-bucket"
            }
        }
    )
    
    # Check defaults
    assert spec.namespace == "test"
    assert spec.mimir.enabled is True
    assert spec.mimir.replicas == 3
    assert spec.loki.enabled is True

@pytest.mark.unit
def test_mimir_config_validation():
    """Test Mimir config validation."""
    config = MimirConfig(
        enabled=True,
        replicas=5,
        version="2.15.0"
    )
    
    assert config.replicas == 5
    
    # Test validation
    with pytest.raises(ValueError):
        MimirConfig(replicas=0)  # Should fail (min=1)
```

### Integration Tests

Test component interactions:

```python
import pytest
from oculus_operator.oculus_handler import OculusDeploymentManager
from oculus_operator.models import OculusSpec

@pytest.mark.integration
def test_full_deployment(sample_spec, mock_k8s_client):
    """Test full platform deployment."""
    manager = OculusDeploymentManager()
    
    # Deploy platform
    success = manager.deploy_all_resources("test-ns", sample_spec)
    assert success
    
    # Verify namespace created
    assert mock_k8s_client.namespace_exists("test-ns")
    
    # Verify secrets created
    secrets = mock_k8s_client.list_secrets("test-ns")
    assert "mimir-secret" in [s.metadata.name for s in secrets]
    
    # Verify deployments created
    deployments = mock_k8s_client.list_deployments("test-ns")
    assert len(deployments) > 0
```

### Webhook Tests

Test validation logic:

```python
import pytest
import kopf
from oculus_operator.handlers import validate_oculus_platform

@pytest.mark.webhook
def test_validate_missing_storage():
    """Test validation fails without storage config."""
    spec = {
        "namespace": "test"
        # Missing storage
    }
    
    with pytest.raises(kopf.AdmissionError) as exc_info:
        validate_oculus_platform(
            spec=spec,
            name="test-platform",
            namespace="default"
        )
    
    assert "storage.s3.endpoint is required" in str(exc_info.value)

@pytest.mark.webhook
def test_validate_invalid_namespace():
    """Test validation fails for invalid namespace."""
    spec = {
        "namespace": "a" * 64,  # Too long
        "storage": {
            "s3": {"endpoint": "s3.amazonaws.com"}
        }
    }
    
    with pytest.raises(kopf.AdmissionError):
        validate_oculus_platform(
            spec=spec,
            name="test",
            namespace="default"
        )
```

## Fixtures

### Common Fixtures

Defined in `conftest.py`:

```python
import pytest
from oculus_operator.models import OculusSpec

@pytest.fixture
def sample_spec():
    """Sample OculusSpec for testing."""
    return OculusSpec(
        namespace="test",
        storage={
            "backend": "s3",
            "s3": {
                "endpoint": "minio.test.svc:9000",
                "region": "us-east-1",
                "bucketName": "test-bucket",
                "accessKeyId": "minioadmin",
                "secretAccessKey": "minioadmin",
                "forcePathStyle": True
            }
        },
        mimir={"enabled": True, "replicas": 1},
        loki={"enabled": True, "replicas": 1},
        tempo={"enabled": True, "replicas": 1},
        grafana={"enabled": True, "replicas": 1},
        consul={"enabled": True, "replicas": 1},
        minio={"enabled": True, "replicas": 1}
    )

@pytest.fixture
def mock_k8s_client(mocker):
    """Mock Kubernetes client."""
    mock_client = mocker.MagicMock()
    
    # Mock common methods
    mock_client.create_namespace.return_value = True
    mock_client.create_secret.return_value = True
    mock_client.create_deployment.return_value = True
    
    return mock_client
```

### Using Fixtures

```python
def test_with_fixtures(sample_spec, mock_k8s_client):
    """Test using fixtures."""
    # sample_spec and mock_k8s_client automatically provided
    assert sample_spec.namespace == "test"
    assert mock_k8s_client is not None
```

## Mocking

### Mocking Kubernetes API

```python
import pytest
from unittest.mock import Mock, MagicMock, patch

def test_deploy_namespace_new(mocker):
    """Test creating new namespace."""
    # Mock the Kubernetes API
    mock_core_v1 = mocker.MagicMock()
    
    # Simulate namespace doesn't exist
    from kubernetes.client.rest import ApiException
    mock_core_v1.read_namespace.side_effect = ApiException(status=404)
    
    # Test namespace creation
    mock_core_v1.create_namespace.return_value = True
    
    manager = OculusDeploymentManager()
    manager.core_v1 = mock_core_v1
    
    result = manager.deploy_namespace("test-ns")
    
    assert result is True
    mock_core_v1.create_namespace.assert_called_once()
```

### Mocking External Services

```python
@patch('oculus_operator.resource_applier.ResourceApplier')
def test_with_mocked_applier(mock_applier):
    """Test with mocked resource applier."""
    mock_applier.return_value.apply.return_value = True
    
    # Your test code here
    pass
```

## Test Data

### Sample Specifications

```python
# tests/fixtures/sample_specs.py

MINIMAL_SPEC = {
    "namespace": "test",
    "storage": {
        "backend": "s3",
        "s3": {
            "endpoint": "minio:9000",
            "bucketName": "test"
        }
    }
}

FULL_SPEC = {
    "namespace": "test",
    "storage": {
        "backend": "s3",
        "s3": {
            "endpoint": "s3.amazonaws.com",
            "region": "us-east-1",
            "bucketName": "oculus-prod",
            "accessKeyId": "key",
            "secretAccessKey": "secret"
        }
    },
    "multitenancy": {
        "enabled": True,
        "authEnabled": True
    },
    "mimir": {
        "enabled": True,
        "replicas": 3,
        "hpa": {
            "enabled": True,
            "minReplicas": 3,
            "maxReplicas": 10
        }
    },
    # ... more config
}
```

## Parameterized Tests

Test multiple scenarios:

```python
@pytest.mark.parametrize("replicas,expected", [
    (1, 1),
    (3, 3),
    (10, 10),
])
def test_replica_count(replicas, expected):
    """Test different replica counts."""
    config = MimirConfig(enabled=True, replicas=replicas)
    assert config.replicas == expected

@pytest.mark.parametrize("config,should_fail", [
    ({"replicas": 0}, True),    # Invalid
    ({"replicas": 1}, False),   # Valid
    ({"replicas": 11}, True),   # Invalid
])
def test_validation(config, should_fail):
    """Test validation with various configs."""
    if should_fail:
        with pytest.raises(ValueError):
            MimirConfig(**config)
    else:
        MimirConfig(**config)
```

## Async Tests

Test async code:

```python
import pytest

@pytest.mark.asyncio
async def test_async_handler():
    """Test async handler."""
    result = await some_async_function()
    assert result is not None
```

## Test Helpers

### Assertions

```python
# Basic assertions
assert value == expected
assert value is True
assert value in collection
assert isinstance(value, MyClass)

# Approximate comparisons
assert pytest.approx(0.1 + 0.2) == 0.3

# Exception assertions
with pytest.raises(ValueError) as exc_info:
    raise ValueError("error message")
assert "error message" in str(exc_info.value)

# Warning assertions
with pytest.warns(UserWarning):
    warnings.warn("warning message", UserWarning)
```

### Test Markers

```python
@pytest.mark.skip(reason="Not implemented yet")
def test_future_feature():
    pass

@pytest.mark.skipif(sys.version_info < (3, 13), reason="Requires Python 3.13+")
def test_python_313_feature():
    pass

@pytest.mark.xfail(reason="Known issue")
def test_known_bug():
    pass
```

## Coverage

### Configuration

In `pyproject.toml`:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
addopts = [
    "-v",
    "--strict-markers",
    "--tb=short",
    "--cov=oculus_operator",
    "--cov-report=term-missing",
    "--cov-report=html",
]
markers = [
    "unit: Unit tests",
    "integration: Integration tests",
    "webhook: Webhook validation tests",
]
```

### Coverage Goals

- **Overall**: >80%
- **Critical paths**: >90%
- **New code**: 100%

### Checking Coverage

```bash
# Terminal report
uv run pytest --cov=oculus_operator --cov-report=term

# HTML report
uv run pytest --cov=oculus_operator --cov-report=html
open htmlcov/index.html

# XML report (for CI)
uv run pytest --cov=oculus_operator --cov-report=xml
```

## Continuous Integration

### GitHub Actions Example

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Install uv
        uses: astral-sh/setup-uv@v1
      
      - name: Install dependencies
        run: uv sync --all-groups
      
      - name: Run linters
        run: |
          uv run black --check oculus_operator/
          uv run isort --check oculus_operator/
          uv run flake8 oculus_operator/
      
      - name: Run tests
        run: uv run pytest --cov=oculus_operator --cov-report=xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

## Best Practices

### 1. Test Naming

```python
# Good: Descriptive name
def test_mimir_builder_creates_statefulset_with_correct_replicas():
    pass

# Bad: Vague name
def test_mimir():
    pass
```

### 2. Arrange-Act-Assert

```python
def test_example():
    # Arrange: Set up test data
    spec = OculusSpec(...)
    
    # Act: Execute the code under test
    result = function_under_test(spec)
    
    # Assert: Verify the result
    assert result == expected
```

### 3. One Concept Per Test

```python
# Good: Single concept
def test_validation_rejects_missing_endpoint():
    # Test one thing
    pass

def test_validation_rejects_invalid_replicas():
    # Test another thing
    pass

# Bad: Multiple concepts
def test_validation():
    # Tests multiple things
    pass
```

### 4. Use Fixtures

```python
# Good: Reusable fixture
@pytest.fixture
def sample_spec():
    return OculusSpec(...)

def test_one(sample_spec):
    # Use fixture
    pass

def test_two(sample_spec):
    # Reuse fixture
    pass
```

### 5. Mock External Dependencies

```python
# Good: Mock Kubernetes API
def test_deploy(mock_k8s_client):
    manager = OculusDeploymentManager()
    manager.core_v1 = mock_k8s_client
    # Test without real cluster
```

## Troubleshooting

### Tests Fail Locally

```bash
# Clean pytest cache
rm -rf .pytest_cache/

# Reinstall dependencies
uv sync --all-groups

# Run with verbose output
uv run pytest -vv
```

### Import Errors

```bash
# Verify package installed
uv run python -c "import oculus_operator"

# Reinstall in editable mode
uv sync
```

### Coverage Not Generated

```bash
# Install coverage plugin
uv add --group dev pytest-cov

# Verify .coveragerc exists
cat .coveragerc
```

## Next Steps

- :material-folder: [Project Structure](project-structure.md) - Code organization
- :material-puzzle: [Extending](extending/index.md) - Add features
- :material-account-group: [Contributing](contributing.md) - Contribute code

