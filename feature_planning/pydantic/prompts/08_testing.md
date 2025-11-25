# Prompt 08: Comprehensive Testing

## Objective

Create a comprehensive test suite for all Pydantic models, renderers, and configuration generation.

## Context

Testing is critical to ensure the Pydantic refactoring maintains backward compatibility and correctly generates configurations for all observability components.

## Prerequisites

- Complete Prompts 01-07
- All config models and renderers implemented

## Test Structure

```
tests/
├── test_configs/
│   ├── __init__.py
│   ├── conftest.py              # Shared fixtures
│   ├── test_base.py             # Base config tests
│   ├── test_validators.py       # Validator tests
│   ├── test_mimir_configs.py
│   ├── test_loki_configs.py
│   ├── test_tempo_configs.py
│   └── test_grafana_configs.py
├── test_renderers/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_mimir_renderer.py
│   ├── test_loki_renderer.py
│   ├── test_tempo_renderer.py
│   └── test_grafana_renderer.py
├── test_integration/
│   ├── __init__.py
│   ├── test_end_to_end.py       # Full flow tests
│   └── test_regression.py        # Compare old vs new
└── test_crd_alignment.py        # CRD validation tests
```

## Files to Create

### 1. `tests/test_configs/conftest.py`

```python
"""Shared fixtures for config tests."""

import pytest
from oculus_operator.models import OculusSpec, ComponentConfig, S3StorageConfig


@pytest.fixture
def minimal_s3_config() -> dict:
    """Minimal valid S3 configuration."""
    return {
        "endpoint": "http://minio:9000",
        "region": "us-east-1",
    }


@pytest.fixture
def full_s3_config() -> dict:
    """Full S3 configuration with all options."""
    return {
        "endpoint": "http://minio:9000",
        "region": "us-east-1",
        "bucketName": "oculus-data",
        "forcePathStyle": True,
        "accessKeyId": "minioadmin",
        "secretAccessKey": "minioadmin",
        "components": {
            "mimir": {"bucket": "mimir-data"},
            "loki": {"bucket": "loki-data"},
            "tempo": {"bucket": "tempo-data"},
        }
    }


@pytest.fixture
def minimal_oculus_spec(minimal_s3_config) -> dict:
    """Minimal valid OculusSpec."""
    return {
        "storage": {
            "backend": "s3",
            "s3": minimal_s3_config,
        }
    }


@pytest.fixture
def full_oculus_spec(full_s3_config) -> dict:
    """Full OculusSpec with all options."""
    return {
        "namespace": "oculus",
        "useDynamicGeneration": True,
        "multitenancy": {
            "enabled": True,
            "tenantHeader": "X-Scope-OrgID",
            "defaultTenant": "default",
            "authEnabled": True,
        },
        "storage": {
            "backend": "s3",
            "s3": full_s3_config,
        },
        "mimir": {
            "enabled": True,
            "replicas": 3,
            "version": "2.15.0",
        },
        "loki": {
            "enabled": True,
            "replicas": 3,
            "version": "2.9.0",
        },
        "tempo": {
            "enabled": True,
            "replicas": 3,
            "version": "2.3.0",
        },
        "grafana": {
            "enabled": True,
            "replicas": 2,
            "version": "10.2.0",
            "ingress": {
                "enabled": True,
                "host": "grafana.example.com",
            }
        },
        "gateway": {
            "enabled": True,
            "replicas": 3,
        }
    }


@pytest.fixture
def oculus_spec_model(full_oculus_spec) -> OculusSpec:
    """Parsed OculusSpec model."""
    return OculusSpec.model_validate(full_oculus_spec)
```

### 2. `tests/test_configs/test_base.py`

```python
"""Tests for base configuration classes."""

import pytest
import yaml
from oculus_operator.configs.base import BaseConfig, LogLevel


class TestLogLevel:
    def test_valid_levels(self):
        assert LogLevel.DEBUG == "debug"
        assert LogLevel.INFO == "info"
        assert LogLevel.WARN == "warn"
        assert LogLevel.ERROR == "error"
    
    def test_case_insensitive(self):
        # Pydantic should handle case
        class TestConfig(BaseConfig):
            level: LogLevel = LogLevel.INFO
        
        config = TestConfig(level="debug")
        assert config.level == LogLevel.DEBUG


class TestBaseConfig:
    def test_to_yaml(self):
        class SimpleConfig(BaseConfig):
            name: str
            value: int
        
        config = SimpleConfig(name="test", value=42)
        yaml_output = config.to_yaml()
        
        assert "name: test" in yaml_output
        assert "value: 42" in yaml_output
        
        # Verify it's valid YAML
        parsed = yaml.safe_load(yaml_output)
        assert parsed["name"] == "test"
        assert parsed["value"] == 42
    
    def test_to_dict_excludes_none(self):
        class ConfigWithOptional(BaseConfig):
            required: str
            optional: str | None = None
        
        config = ConfigWithOptional(required="test")
        result = config.to_dict()
        
        assert "required" in result
        assert "optional" not in result
    
    def test_extra_fields_forbidden(self):
        class StrictConfig(BaseConfig):
            name: str
        
        with pytest.raises(Exception):  # ValidationError
            StrictConfig(name="test", unknown_field="value")
```

### 3. `tests/test_configs/test_mimir_configs.py`

```python
"""Tests for Mimir configuration models."""

import pytest
import yaml
from pydantic import ValidationError
from oculus_operator.configs.mimir import (
    MimirDistributorFullConfig,
    MimirIngesterFullConfig,
    MimirQuerierFullConfig,
    MimirServerConfig,
    MimirLimitsConfig,
    MimirRingConfig,
)


class TestMimirServerConfig:
    def test_defaults(self):
        config = MimirServerConfig()
        assert config.http_listen_port == 8080
        assert config.grpc_listen_port == 9095
        assert config.log_level.value == "info"
    
    def test_port_validation(self):
        with pytest.raises(ValidationError):
            MimirServerConfig(http_listen_port=0)
        with pytest.raises(ValidationError):
            MimirServerConfig(http_listen_port=70000)


class TestMimirLimitsConfig:
    def test_defaults(self):
        limits = MimirLimitsConfig()
        assert limits.ingestion_rate == 10000
        assert limits.ingestion_burst_size == 20000
    
    def test_burst_greater_than_rate(self):
        # Valid
        limits = MimirLimitsConfig(
            ingestion_rate=5000,
            ingestion_burst_size=10000
        )
        assert limits.ingestion_burst_size == 10000
        
        # Invalid
        with pytest.raises(ValidationError) as exc:
            MimirLimitsConfig(
                ingestion_rate=10000,
                ingestion_burst_size=5000
            )
        assert "must be >=" in str(exc.value)


class TestMimirDistributorFullConfig:
    def test_from_oculus_spec(self):
        config = MimirDistributorFullConfig.from_oculus_spec(
            namespace="oculus",
            multitenancy_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="mimir-data",
            s3_region="us-east-1",
        )
        
        assert config.target == "distributor"
        assert config.multitenancy_enabled is True
        assert "consul.oculus" in config.distributor.ring.kvstore.consul.host
    
    def test_to_yaml_structure(self):
        config = MimirDistributorFullConfig.from_oculus_spec(
            namespace="oculus",
            multitenancy_enabled=True,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )
        
        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)
        
        # Verify structure
        assert parsed["target"] == "distributor"
        assert "server" in parsed
        assert "distributor" in parsed
        assert "common" in parsed
        assert parsed["multitenancy_enabled"] is True
    
    def test_environment_variable_substitution(self):
        config = MimirDistributorFullConfig.from_oculus_spec(
            namespace="oculus",
            multitenancy_enabled=True,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )
        
        yaml_output = config.to_yaml()
        
        # Verify env var placeholders are preserved
        assert "${S3_ENDPOINT}" in yaml_output
        assert "${MIMIR_BUCKET_NAME:-mimir-data}" in yaml_output


class TestMimirRingConfig:
    def test_replication_factor_warning(self):
        # Odd numbers should not warn
        config = MimirRingConfig(
            replication_factor=3,
            kvstore={"store": "consul", "consul": {"host": "localhost:8500"}}
        )
        assert config.replication_factor == 3
        
        # Even numbers should warn (test warning is raised)
        import warnings
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            config = MimirRingConfig(
                replication_factor=4,
                kvstore={"store": "consul", "consul": {"host": "localhost:8500"}}
            )
            # Check warning was raised
            assert len(w) >= 1
            assert "even" in str(w[0].message).lower()
```

### 4. `tests/test_renderers/conftest.py`

```python
"""Shared fixtures for renderer tests."""

import pytest
from oculus_operator.models import OculusSpec


@pytest.fixture
def test_namespace() -> str:
    return "oculus-test"


@pytest.fixture
def test_spec() -> OculusSpec:
    return OculusSpec.model_validate({
        "namespace": "oculus-test",
        "multitenancy": {
            "enabled": True,
            "tenantHeader": "X-Scope-OrgID",
            "defaultTenant": "default",
            "authEnabled": True,
        },
        "storage": {
            "backend": "s3",
            "s3": {
                "endpoint": "http://minio:9000",
                "region": "us-east-1",
                "forcePathStyle": True,
                "components": {
                    "mimir": {"bucket": "mimir-data"},
                    "loki": {"bucket": "loki-data"},
                    "tempo": {"bucket": "tempo-data"},
                }
            }
        },
        "mimir": {"enabled": True, "replicas": 3},
        "loki": {"enabled": True, "replicas": 3},
        "tempo": {"enabled": True, "replicas": 3},
        "grafana": {
            "enabled": True,
            "replicas": 2,
            "ingress": {
                "enabled": True,
                "host": "grafana.example.com",
            }
        }
    })
```

### 5. `tests/test_renderers/test_mimir_renderer.py`

```python
"""Tests for Mimir renderer."""

import pytest
import yaml
from oculus_operator.renderers import MimirRenderer
from oculus_operator.models import OculusSpec


class TestMimirRenderer:
    def test_render_distributor(self, test_namespace, test_spec):
        renderer = MimirRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("distributor")
        
        config = yaml.safe_load(yaml_output)
        
        assert config["target"] == "distributor"
        assert config["multitenancy_enabled"] is True
        assert "distributor" in config
        assert "common" in config
    
    def test_render_all_components(self, test_namespace, test_spec):
        renderer = MimirRenderer(test_namespace, test_spec)
        
        components = [
            "distributor",
            "ingester",
            "querier",
            "query-frontend",
            "store-gateway",
            "compactor",
        ]
        
        for component in components:
            yaml_output = renderer.render(component)
            config = yaml.safe_load(yaml_output)
            
            # All should have server config
            assert "server" in config
            assert config["server"]["http_listen_port"] == 8080
    
    def test_invalid_component(self, test_namespace, test_spec):
        renderer = MimirRenderer(test_namespace, test_spec)
        
        with pytest.raises(ValueError, match="Unknown Mimir component"):
            renderer.render("invalid")
    
    def test_namespace_in_consul_host(self, test_namespace, test_spec):
        renderer = MimirRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("distributor")
        
        # Verify namespace is used in consul host
        assert f"consul.{test_namespace}" in yaml_output
    
    def test_bucket_name_from_spec(self, test_namespace, test_spec):
        renderer = MimirRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("distributor")
        
        # Verify bucket name is from spec
        assert "mimir-data" in yaml_output
```

### 6. `tests/test_integration/test_regression.py`

```python
"""Regression tests comparing old templates with new renderers."""

import pytest
import yaml
from oculus_operator.models import OculusSpec

# Old templates
from oculus_operator.templates import (
    MimirDistributorConfig as OldMimirDistributorConfig,
    LokiDistributorConfig as OldLokiDistributorConfig,
)

# New renderers
from oculus_operator.renderers import MimirRenderer, LokiRenderer


def normalize_yaml(yaml_str: str) -> dict:
    """Parse and normalize YAML for comparison."""
    return yaml.safe_load(yaml_str)


class TestMimirRegression:
    @pytest.fixture
    def test_spec(self) -> OculusSpec:
        return OculusSpec.model_validate({
            "storage": {
                "s3": {
                    "endpoint": "http://minio:9000",
                    "region": "us-east-1",
                }
            }
        })
    
    def test_distributor_output_matches(self, test_spec):
        """Compare old template output with new renderer output."""
        namespace = "oculus"
        
        # Old approach
        old_template = OldMimirDistributorConfig()
        old_output = old_template.render(namespace, test_spec)
        old_config = normalize_yaml(old_output)
        
        # New approach
        renderer = MimirRenderer(namespace, test_spec)
        new_output = renderer.render("distributor")
        new_config = normalize_yaml(new_output)
        
        # Compare key fields
        assert old_config["target"] == new_config["target"]
        assert old_config["multitenancy_enabled"] == new_config["multitenancy_enabled"]
        assert old_config["server"]["http_listen_port"] == new_config["server"]["http_listen_port"]
        
        # Storage config should match
        assert old_config["common"]["storage"]["backend"] == new_config["common"]["storage"]["backend"]


class TestFullIntegration:
    def test_complete_config_generation(self, test_spec):
        """Test generating all configs for all components."""
        namespace = "integration-test"
        
        renderers = [
            MimirRenderer(namespace, test_spec),
            LokiRenderer(namespace, test_spec),
        ]
        
        components = {
            MimirRenderer: ["distributor", "ingester", "querier"],
            LokiRenderer: ["distributor", "ingester", "querier"],
        }
        
        for renderer in renderers:
            renderer_type = type(renderer)
            for component in components.get(renderer_type, []):
                yaml_output = renderer.render(component)
                
                # Should be valid YAML
                config = yaml.safe_load(yaml_output)
                assert config is not None
                
                # Should have server config
                assert "server" in config
```

### 7. `tests/test_integration/test_end_to_end.py`

```python
"""End-to-end tests for complete configuration flow."""

import pytest
import yaml
from oculus_operator.models import OculusSpec
from oculus_operator.serialization import from_crd_dict
from oculus_operator.renderers import MimirRenderer, LokiRenderer, TempoRenderer, GrafanaRenderer


class TestEndToEnd:
    def test_crd_to_configs_flow(self):
        """Test complete flow from CRD YAML to generated configs."""
        # Simulate CRD input
        crd_data = {
            "apiVersion": "oculus.io/v1",
            "kind": "OculusPlatform",
            "metadata": {
                "name": "test-platform",
                "namespace": "oculus"
            },
            "spec": {
                "namespace": "oculus",
                "storage": {
                    "s3": {
                        "endpoint": "http://minio:9000",
                        "region": "us-east-1",
                        "forcePathStyle": True,
                    }
                },
                "mimir": {"enabled": True, "replicas": 3},
                "loki": {"enabled": True, "replicas": 3},
                "tempo": {"enabled": True, "replicas": 3},
                "grafana": {"enabled": True, "replicas": 2},
            }
        }
        
        # Parse CRD
        spec = from_crd_dict(OculusSpec, crd_data["spec"])
        namespace = crd_data["metadata"]["namespace"]
        
        # Generate all configs
        configs = {}
        
        # Mimir
        mimir_renderer = MimirRenderer(namespace, spec)
        for component in ["distributor", "ingester", "querier"]:
            configs[f"mimir-{component}"] = mimir_renderer.render(component)
        
        # Loki
        loki_renderer = LokiRenderer(namespace, spec)
        for component in ["distributor", "ingester", "querier"]:
            configs[f"loki-{component}"] = loki_renderer.render(component)
        
        # Grafana
        grafana_renderer = GrafanaRenderer(namespace, spec)
        configs["grafana-server"] = grafana_renderer.render("server")
        configs["grafana-datasources"] = grafana_renderer.render("datasources")
        
        # Verify all configs are valid
        for name, config_yaml in configs.items():
            if name == "grafana-server":
                # INI format, just check it's non-empty
                assert len(config_yaml) > 0
                assert "[server]" in config_yaml
            else:
                # YAML format
                parsed = yaml.safe_load(config_yaml)
                assert parsed is not None, f"Failed to parse {name}"
    
    def test_multitenancy_propagation(self):
        """Test that multitenancy settings propagate to all configs."""
        spec = OculusSpec.model_validate({
            "multitenancy": {
                "enabled": True,
                "tenantHeader": "X-Custom-Tenant",
                "authEnabled": True,
            },
            "storage": {
                "s3": {"endpoint": "http://minio:9000"}
            }
        })
        
        namespace = "test"
        
        # Mimir should have multitenancy_enabled: true
        mimir = MimirRenderer(namespace, spec)
        config = yaml.safe_load(mimir.render("distributor"))
        assert config["multitenancy_enabled"] is True
        
        # Loki should have auth_enabled: true
        loki = LokiRenderer(namespace, spec)
        config = yaml.safe_load(loki.render("distributor"))
        assert config["auth_enabled"] is True
```

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=oculus_operator --cov-report=html

# Run specific test categories
pytest tests/test_configs/ -v
pytest tests/test_renderers/ -v
pytest tests/test_integration/ -v

# Run with markers
pytest -m unit tests/
pytest -m integration tests/
```

## Expected Coverage

| Module | Target Coverage |
|--------|-----------------|
| `configs/` | > 95% |
| `renderers/` | > 90% |
| `models.py` | > 95% |
| `serialization.py` | > 95% |

## Next Steps

After completing this task:
1. Ensure all tests pass: `pytest tests/ -v`
2. Check coverage: `pytest tests/ --cov=oculus_operator --cov-report=term-missing`
3. Proceed to Prompt 09: Documentation

