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

    def test_render_with_custom_log_level(self):
        """Test rendering with custom log level."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            self_monitoring=SelfMonitoringConfig(
                enabled=True,
                log_level="debug"
            )
        )
        renderer = AlloyRenderer("test", spec)
        config = renderer.render("config")
        
        assert 'level  = "debug"' in config

    def test_render_with_custom_scrape_interval(self):
        """Test rendering with custom scrape interval."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            self_monitoring=SelfMonitoringConfig(
                enabled=True,
                scrape_interval="1m"
            )
        )
        renderer = AlloyRenderer("test", spec)
        config = renderer.render("config")
        
        assert 'scrape_interval = "1m"' in config

    def test_render_metrics_disabled(self):
        """Test rendering with metrics disabled."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            self_monitoring=SelfMonitoringConfig(
                enabled=True,
                metrics={"enabled": False}
            )
        )
        renderer = AlloyRenderer("test", spec)
        config = renderer.render("config")
        
        assert "prometheus.scrape" not in config
        assert "loki.source.kubernetes" in config

    def test_render_logs_disabled(self):
        """Test rendering with logs disabled."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            self_monitoring=SelfMonitoringConfig(
                enabled=True,
                logs={"enabled": False}
            )
        )
        renderer = AlloyRenderer("test", spec)
        config = renderer.render("config")
        
        assert "prometheus.scrape" in config
        assert "loki.source.kubernetes" not in config

    def test_render_invalid_component_raises_error(self):
        """Test rendering invalid component raises error."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            self_monitoring=SelfMonitoringConfig(enabled=True)
        )
        renderer = AlloyRenderer("test", spec)
        
        with pytest.raises(ValueError, match="Unknown Alloy component"):
            renderer.render("invalid")

    def test_render_with_namespace(self):
        """Test namespace is properly used in config."""
        spec = OculusSpec(
            namespace="production",
            storage={"s3": {"endpoint": "http://test:9000"}},
            self_monitoring=SelfMonitoringConfig(enabled=True)
        )
        renderer = AlloyRenderer("production", spec)
        config = renderer.render("config")
        
        assert "production" in config
        assert "oculus-gateway.production.svc.cluster.local" in config

