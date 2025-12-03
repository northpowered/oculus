"""Tests for SelfMonitoringConfig model."""

import pytest
from oculus_operator.models import (
    SelfMonitoringConfig,
    SelfMonitoringMetricsConfig,
    SelfMonitoringLogsConfig,
    OculusSpec,
)


class TestSelfMonitoringConfig:
    """Test cases for SelfMonitoringConfig."""

    def test_defaults(self):
        """Test default values."""
        config = SelfMonitoringConfig()
        
        assert config.enabled is True
        assert config.version == "1.4.0"
        assert config.replicas == 1
        assert config.tenant == "default"
        assert config.log_level == "info"
        assert config.scrape_interval == "30s"
        assert config.metrics.enabled is True
        assert config.logs.enabled is True

    def test_invalid_log_level(self):
        """Test invalid log level raises error."""
        with pytest.raises(ValueError, match="log_level must be one of"):
            SelfMonitoringConfig(log_level="invalid")

    def test_valid_log_levels(self):
        """Test all valid log levels."""
        for level in ["debug", "info", "warn", "error"]:
            config = SelfMonitoringConfig(log_level=level)
            assert config.log_level == level

    def test_invalid_tenant(self):
        """Test invalid tenant raises error."""
        with pytest.raises(ValueError):
            SelfMonitoringConfig(tenant="-invalid-")

    def test_invalid_tenant_start_hyphen(self):
        """Test tenant starting with hyphen raises error."""
        with pytest.raises(ValueError, match="cannot start or end with a hyphen"):
            SelfMonitoringConfig(tenant="-test")

    def test_invalid_tenant_end_hyphen(self):
        """Test tenant ending with hyphen raises error."""
        with pytest.raises(ValueError, match="cannot start or end with a hyphen"):
            SelfMonitoringConfig(tenant="test-")

    def test_valid_tenant_formats(self):
        """Test valid tenant formats."""
        valid_tenants = ["default", "prod", "test-123", "my-tenant"]
        for tenant in valid_tenants:
            config = SelfMonitoringConfig(tenant=tenant)
            assert config.tenant == tenant

    def test_invalid_scrape_interval(self):
        """Test invalid scrape interval raises error."""
        with pytest.raises(ValueError, match="scrape_interval must be"):
            SelfMonitoringConfig(scrape_interval="30")

    def test_valid_scrape_intervals(self):
        """Test valid scrape interval formats."""
        valid_intervals = ["30s", "1m", "5m", "1h", "100ms"]
        for interval in valid_intervals:
            config = SelfMonitoringConfig(scrape_interval=interval)
            assert config.scrape_interval == interval

    def test_camelcase_input(self):
        """Test camelCase input is accepted."""
        config = SelfMonitoringConfig.model_validate({
            "logLevel": "debug",
            "scrapeInterval": "15s"
        })
        
        assert config.log_level == "debug"
        assert config.scrape_interval == "15s"

    def test_replicas_min_max(self):
        """Test replicas min/max validation."""
        # Valid replicas
        for replicas in [1, 2, 3]:
            config = SelfMonitoringConfig(replicas=replicas)
            assert config.replicas == replicas
        
        # Invalid replicas
        with pytest.raises(ValueError):
            SelfMonitoringConfig(replicas=0)
        
        with pytest.raises(ValueError):
            SelfMonitoringConfig(replicas=4)

    def test_custom_resources(self):
        """Test custom resource configuration."""
        config = SelfMonitoringConfig(
            resources={
                "requests": {"cpu": "200m", "memory": "512Mi"},
                "limits": {"cpu": "1", "memory": "1Gi"}
            }
        )
        
        assert config.resources.requests.cpu == "200m"
        assert config.resources.limits.memory == "1Gi"

    def test_metrics_config(self):
        """Test metrics configuration."""
        config = SelfMonitoringConfig(metrics={"enabled": False})
        assert config.metrics.enabled is False

    def test_logs_config(self):
        """Test logs configuration."""
        config = SelfMonitoringConfig(logs={"enabled": False})
        assert config.logs.enabled is False


class TestSelfMonitoringMetricsConfig:
    """Test cases for SelfMonitoringMetricsConfig."""

    def test_defaults(self):
        """Test default values."""
        config = SelfMonitoringMetricsConfig()
        assert config.enabled is True

    def test_disabled(self):
        """Test disabled state."""
        config = SelfMonitoringMetricsConfig(enabled=False)
        assert config.enabled is False


class TestSelfMonitoringLogsConfig:
    """Test cases for SelfMonitoringLogsConfig."""

    def test_defaults(self):
        """Test default values."""
        config = SelfMonitoringLogsConfig()
        assert config.enabled is True

    def test_disabled(self):
        """Test disabled state."""
        config = SelfMonitoringLogsConfig(enabled=False)
        assert config.enabled is False


class TestOculusSpecIntegration:
    """Test SelfMonitoringConfig integration with OculusSpec."""

    def test_oculus_spec_with_self_monitoring(self):
        """Test OculusSpec includes self monitoring."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            self_monitoring=SelfMonitoringConfig(enabled=True)
        )
        
        assert spec.self_monitoring is not None
        assert spec.self_monitoring.enabled is True

    def test_oculus_spec_defaults_enabled(self):
        """Test self-monitoring defaults to enabled in OculusSpec."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}}
        )
        
        assert spec.self_monitoring is not None
        assert spec.self_monitoring.enabled is True

    def test_oculus_spec_camelcase(self):
        """Test OculusSpec accepts camelCase self-monitoring config."""
        spec = OculusSpec.model_validate({
            "namespace": "test",
            "storage": {"s3": {"endpoint": "http://test:9000"}},
            "selfMonitoring": {
                "enabled": True,
                "tenant": "prod",
                "logLevel": "debug",
                "scrapeInterval": "15s"
            }
        })
        
        assert spec.self_monitoring.tenant == "prod"
        assert spec.self_monitoring.log_level == "debug"
        assert spec.self_monitoring.scrape_interval == "15s"

    def test_to_crd_dict(self):
        """Test serialization to CRD format."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            self_monitoring=SelfMonitoringConfig(
                tenant="my-tenant",
                log_level="debug"
            )
        )
        
        crd_dict = spec.to_crd_dict()
        assert "selfMonitoring" in crd_dict
        assert crd_dict["selfMonitoring"]["tenant"] == "my-tenant"
        assert crd_dict["selfMonitoring"]["logLevel"] == "debug"

    def test_disabled_serialization(self):
        """Test disabled self-monitoring in CRD format."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            self_monitoring=SelfMonitoringConfig(enabled=False)
        )
        
        crd_dict = spec.to_crd_dict()
        assert crd_dict["selfMonitoring"]["enabled"] is False

