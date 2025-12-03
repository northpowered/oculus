# Agent Prompt: Create Tests for Self-Monitoring

## Objective

Create comprehensive tests for the self-monitoring feature including unit tests and integration tests.

## Test Files to Create

### 1. Unit Tests for Config Renderer

**File**: `operator/tests/test_alloy_config.py`

```python
"""Tests for Alloy River configuration generation."""

import pytest
from oculus_operator.configs.alloy import AlloyRiverConfig


class TestAlloyRiverConfig:
    """Test cases for AlloyRiverConfig."""

    def test_basic_config_generation(self):
        """Test basic configuration generation."""
        config = AlloyRiverConfig(namespace="test-ns", tenant="default")
        river = config.to_river()
        
        assert "test-ns" in river
        assert 'X-Scope-OrgID" = "default"' in river
        assert "prometheus.scrape" in river
        assert "loki.write" in river

    def test_namespace_scoping(self):
        """Test namespace is correctly applied to discovery."""
        config = AlloyRiverConfig(namespace="my-namespace")
        river = config.to_river()
        
        assert 'names = ["my-namespace"]' in river

    def test_custom_tenant(self):
        """Test custom tenant is applied."""
        config = AlloyRiverConfig(namespace="test", tenant="production")
        river = config.to_river()
        
        assert 'X-Scope-OrgID" = "production"' in river

    def test_custom_scrape_interval(self):
        """Test custom scrape interval."""
        config = AlloyRiverConfig(namespace="test", scrape_interval="15s")
        river = config.to_river()
        
        assert 'scrape_interval = "15s"' in river

    def test_metrics_only(self):
        """Test metrics-only configuration."""
        config = AlloyRiverConfig(
            namespace="test",
            metrics_enabled=True,
            logs_enabled=False
        )
        river = config.to_river()
        
        assert "prometheus.scrape" in river
        assert "prometheus.remote_write" in river
        assert "loki.source.kubernetes" not in river
        assert "loki.write" not in river

    def test_logs_only(self):
        """Test logs-only configuration."""
        config = AlloyRiverConfig(
            namespace="test",
            metrics_enabled=False,
            logs_enabled=True
        )
        river = config.to_river()
        
        assert "prometheus.scrape" not in river
        assert "loki.source.kubernetes" in river
        assert "loki.write" in river

    def test_gateway_url(self):
        """Test gateway URL generation."""
        config = AlloyRiverConfig(namespace="oculus")
        river = config.to_river()
        
        assert "oculus-gateway.oculus.svc.cluster.local:8080" in river

    def test_custom_gateway_url(self):
        """Test custom gateway URL."""
        config = AlloyRiverConfig(
            namespace="test",
            gateway_url="http://custom-gateway:8080"
        )
        river = config.to_river()
        
        assert "custom-gateway:8080" in river
```

### 2. Unit Tests for Renderer

**File**: `operator/tests/test_alloy_renderer.py`

```python
"""Tests for AlloyRenderer."""

import pytest
from oculus_operator.models import OculusSpec, SelfMonitoringConfig
from oculus_operator.renderers.alloy_renderer import AlloyRenderer


class TestAlloyRenderer:
    """Test cases for AlloyRenderer."""

    def test_render_enabled(self):
        """Test rendering when enabled."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            self_monitoring=SelfMonitoringConfig(enabled=True)
        )
        renderer = AlloyRenderer("test", spec)
        config = renderer.render("config")
        
        assert config != ""
        assert "test" in config

    def test_render_disabled(self):
        """Test rendering when disabled."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            self_monitoring=SelfMonitoringConfig(enabled=False)
        )
        renderer = AlloyRenderer("test", spec)
        config = renderer.render("config")
        
        assert config == ""

    def test_render_with_custom_tenant(self):
        """Test rendering with custom tenant."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            self_monitoring=SelfMonitoringConfig(
                enabled=True,
                tenant="my-tenant"
            )
        )
        renderer = AlloyRenderer("test", spec)
        config = renderer.render("config")
        
        assert "my-tenant" in config
```

### 3. Unit Tests for Builder

**File**: `operator/tests/test_alloy_builder.py`

```python
"""Tests for AlloyBuilder."""

import pytest
from oculus_operator.models import OculusSpec, SelfMonitoringConfig
from oculus_operator.builders.alloy_builder import AlloyBuilder


class TestAlloyBuilder:
    """Test cases for AlloyBuilder."""

    def test_build_all_enabled(self):
        """Test building all resources when enabled."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": True},
            self_monitoring=SelfMonitoringConfig(enabled=True)
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        kinds = [r["kind"] for r in resources]
        assert "ServiceAccount" in kinds
        assert "Role" in kinds
        assert "RoleBinding" in kinds
        assert "ConfigMap" in kinds
        assert "Deployment" in kinds
        assert "Service" in kinds

    def test_build_all_disabled(self):
        """Test no resources when disabled."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            self_monitoring=SelfMonitoringConfig(enabled=False)
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        assert len(resources) == 0

    def test_build_requires_gateway(self):
        """Test no resources when gateway disabled."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": False},
            self_monitoring=SelfMonitoringConfig(enabled=True)
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        assert len(resources) == 0

    def test_rbac_is_namespace_scoped(self):
        """Test RBAC uses Role not ClusterRole."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": True},
            self_monitoring=SelfMonitoringConfig(enabled=True)
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        kinds = [r["kind"] for r in resources]
        assert "Role" in kinds
        assert "ClusterRole" not in kinds

    def test_custom_resources(self):
        """Test custom resource limits are applied."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": True},
            self_monitoring={
                "enabled": True,
                "resources": {
                    "requests": {"cpu": "200m", "memory": "512Mi"},
                    "limits": {"cpu": "1", "memory": "1Gi"}
                }
            }
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        deployment = next(r for r in resources if r["kind"] == "Deployment")
        container = deployment["spec"]["template"]["spec"]["containers"][0]
        
        assert container["resources"]["requests"]["cpu"] == "200m"
        assert container["resources"]["limits"]["memory"] == "1Gi"
```

### 4. Model Tests

**File**: `operator/tests/test_self_monitoring_models.py`

```python
"""Tests for SelfMonitoringConfig model."""

import pytest
from oculus_operator.models import SelfMonitoringConfig


class TestSelfMonitoringConfig:
    """Test cases for SelfMonitoringConfig."""

    def test_defaults(self):
        """Test default values."""
        config = SelfMonitoringConfig()
        
        assert config.enabled == True
        assert config.version == "1.4.0"
        assert config.replicas == 1
        assert config.tenant == "default"
        assert config.log_level == "info"
        assert config.scrape_interval == "30s"

    def test_invalid_log_level(self):
        """Test invalid log level raises error."""
        with pytest.raises(ValueError, match="log_level must be one of"):
            SelfMonitoringConfig(log_level="invalid")

    def test_invalid_tenant(self):
        """Test invalid tenant raises error."""
        with pytest.raises(ValueError):
            SelfMonitoringConfig(tenant="-invalid-")

    def test_invalid_scrape_interval(self):
        """Test invalid scrape interval raises error."""
        with pytest.raises(ValueError, match="scrape_interval must be"):
            SelfMonitoringConfig(scrape_interval="30")

    def test_camelcase_input(self):
        """Test camelCase input is accepted."""
        config = SelfMonitoringConfig.model_validate({
            "logLevel": "debug",
            "scrapeInterval": "15s"
        })
        
        assert config.log_level == "debug"
        assert config.scrape_interval == "15s"
```

## Running Tests

```bash
cd operator
pytest tests/test_alloy_*.py tests/test_self_monitoring_*.py -v
```

## Validation Checklist

- [ ] Config generator tests pass
- [ ] Renderer tests pass
- [ ] Builder tests pass
- [ ] Model tests pass
- [ ] Edge cases covered
- [ ] Error cases tested

## Next Steps

After completing tests:
1. Ensure all tests pass
2. Proceed to: `07_documentation_prompt.md`

