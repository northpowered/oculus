"""Tests for Traefik renderer."""

import pytest
import yaml
from oculus_operator.renderers.traefik_renderer import TraefikRenderer
from oculus_operator.models import OculusSpec


class TestTraefikRenderer:
    """Tests for TraefikRenderer class."""

    @pytest.fixture
    def minimal_spec(self) -> OculusSpec:
        """Minimal test spec."""
        return OculusSpec.model_validate({
            "storage": {"s3": {"endpoint": "http://minio:9000"}}
        })

    @pytest.fixture
    def full_spec(self) -> OculusSpec:
        """Full test spec with gateway config."""
        return OculusSpec.model_validate({
            "storage": {"s3": {"endpoint": "http://minio:9000"}},
            "multitenancy": {
                "enabled": True,
                "tenantHeader": "X-Scope-OrgID",
                "defaultTenant": "production",
            },
            "mimir": {"enabled": True},
            "loki": {"enabled": True},
            "tempo": {"enabled": True},
            "gateway": {
                "enabled": True,
                "routing": {
                    "enableMetrics": True,
                    "enableAccessLog": True,
                    "enableCompression": True,
                },
                "healthCheck": {
                    "enabled": True,
                    "path": "/ready",
                    "interval": "10s",
                },
            }
        })

    def test_render_static(self, minimal_spec):
        """Test rendering static configuration."""
        renderer = TraefikRenderer("test", minimal_spec)
        yaml_output = renderer.render("static")

        config = yaml.safe_load(yaml_output)

        # Check entrypoints
        assert "entryPoints" in config
        assert "web" in config["entryPoints"]
        assert "websecure" in config["entryPoints"]
        assert "metrics" in config["entryPoints"]

        # Check providers
        assert "providers" in config
        assert config["providers"]["file"]["directory"] == (
            "/etc/traefik/dynamic"
        )

    def test_render_dynamic(self, minimal_spec):
        """Test rendering dynamic configuration."""
        renderer = TraefikRenderer("test", minimal_spec)
        yaml_output = renderer.render("dynamic")

        config = yaml.safe_load(yaml_output)

        # Check HTTP config
        assert "http" in config
        assert "routers" in config["http"]
        assert "services" in config["http"]
        assert "middlewares" in config["http"]

    def test_render_static_with_mtls(self):
        """Test rendering static config with mTLS enabled."""
        spec = OculusSpec.model_validate({
            "storage": {"s3": {"endpoint": "http://minio:9000"}},
            "gateway": {
                "mtls": {
                    "enabled": True,
                    "clientAuth": "RequireAndVerifyClientCert",
                }
            }
        })

        renderer = TraefikRenderer("test", spec)
        yaml_output = renderer.render("static")

        config = yaml.safe_load(yaml_output)

        # Check TLS configuration
        assert "tls" in config
        assert "options" in config["tls"]
        assert "default" in config["tls"]["options"]

    def test_render_dynamic_all_components(self, full_spec):
        """Test dynamic config includes all enabled components."""
        renderer = TraefikRenderer("production", full_spec)
        yaml_output = renderer.render("dynamic")

        config = yaml.safe_load(yaml_output)

        # Check all components have routes
        routers = config["http"]["routers"]
        assert "metrics-write" in routers
        assert "metrics-query" in routers
        assert "logs-write" in routers
        assert "logs-query" in routers
        assert "traces-write" in routers
        assert "traces-query" in routers

    def test_render_dynamic_namespace(self, full_spec):
        """Test namespace is correctly used in service URLs."""
        renderer = TraefikRenderer("custom-ns", full_spec)
        yaml_output = renderer.render("dynamic")

        config = yaml.safe_load(yaml_output)

        # Check service URLs include namespace
        services = config["http"]["services"]
        mimir_url = services["mimir-distributor"]["loadBalancer"][
            "servers"][0]["url"]
        assert "custom-ns" in mimir_url

    def test_render_dynamic_tenant_header(self, full_spec):
        """Test tenant header middleware is configured."""
        renderer = TraefikRenderer("test", full_spec)
        yaml_output = renderer.render("dynamic")

        config = yaml.safe_load(yaml_output)

        # Check tenant header middleware
        middlewares = config["http"]["middlewares"]
        assert "tenant-header" in middlewares
        tenant_mw = middlewares["tenant-header"]
        headers = tenant_mw["headers"]["customRequestHeaders"]
        assert headers["X-Scope-OrgID"] == "production"

    def test_invalid_component(self, minimal_spec):
        """Test that invalid component raises error."""
        renderer = TraefikRenderer("test", minimal_spec)

        with pytest.raises(ValueError, match="Unknown Traefik component"):
            renderer.render("invalid")

    def test_render_static_metrics_disabled(self):
        """Test static config with metrics disabled."""
        spec = OculusSpec.model_validate({
            "storage": {"s3": {"endpoint": "http://minio:9000"}},
            "gateway": {
                "routing": {"enableMetrics": False}
            }
        })

        renderer = TraefikRenderer("test", spec)
        yaml_output = renderer.render("static")

        config = yaml.safe_load(yaml_output)

        # Metrics should not be present
        assert config.get("metrics") is None

    def test_render_dynamic_health_checks(self, full_spec):
        """Test health check configuration in services."""
        renderer = TraefikRenderer("test", full_spec)
        yaml_output = renderer.render("dynamic")

        config = yaml.safe_load(yaml_output)

        # Check health check in service
        service = config["http"]["services"]["mimir-distributor"]
        assert "healthCheck" in service["loadBalancer"]
        hc = service["loadBalancer"]["healthCheck"]
        assert hc["path"] == "/ready"
        assert hc["interval"] == "10s"

    def test_both_configs_valid_yaml(self, full_spec):
        """Test that both static and dynamic configs are valid YAML."""
        renderer = TraefikRenderer("test", full_spec)

        static_yaml = renderer.render("static")
        dynamic_yaml = renderer.render("dynamic")

        # Both should parse without errors
        static_config = yaml.safe_load(static_yaml)
        dynamic_config = yaml.safe_load(dynamic_yaml)

        assert static_config is not None
        assert dynamic_config is not None
        assert isinstance(static_config, dict)
        assert isinstance(dynamic_config, dict)

