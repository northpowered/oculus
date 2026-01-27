"""Tests for Consul renderer."""

import pytest
import json
from oculus_operator.renderers.consul_renderer import ConsulRenderer
from oculus_operator.models import OculusSpec


class TestConsulRenderer:
    """Tests for ConsulRenderer class."""

    @pytest.fixture
    def minimal_spec(self) -> OculusSpec:
        """Minimal test spec."""
        return OculusSpec.model_validate({
            "storage": {"s3": {"endpoint": "http://minio:9000"}}
        })

    @pytest.fixture
    def spec_with_consul(self) -> OculusSpec:
        """Spec with Consul configuration."""
        return OculusSpec.model_validate({
            "storage": {"s3": {"endpoint": "http://minio:9000"}},
            "consul": {
                "enabled": True,
                "replicas": 5,
            }
        })

    def test_render_server_minimal(self, minimal_spec):
        """Test rendering server config with minimal spec."""
        renderer = ConsulRenderer("test-ns", minimal_spec)
        json_output = renderer.render("server")

        config = json.loads(json_output)

        # Check basic settings
        assert config["datacenter"] == "oculus"
        assert config["server"] is True
        assert config["data_dir"] == "/consul/data"
        assert config["log_level"] == "INFO"

        # Check default replicas (3)
        assert config["bootstrap_expect"] == 3
        assert len(config["retry_join"]) == 3

    def test_render_server_with_custom_replicas(self, spec_with_consul):
        """Test rendering with custom replicas."""
        renderer = ConsulRenderer("production", spec_with_consul)
        json_output = renderer.render("server")

        config = json.loads(json_output)

        # Check custom replicas
        assert config["bootstrap_expect"] == 5
        assert len(config["retry_join"]) == 5

    def test_render_server_namespace_in_retry_join(self, minimal_spec):
        """Test namespace is correctly included in retry_join."""
        renderer = ConsulRenderer("custom-namespace", minimal_spec)
        json_output = renderer.render("server")

        config = json.loads(json_output)

        # Check all retry_join entries include namespace
        for member in config["retry_join"]:
            assert "custom-namespace" in member
            assert ".svc.cluster.local" in member

    def test_render_server_ports_configuration(self, minimal_spec):
        """Test ports are correctly configured."""
        renderer = ConsulRenderer("test", minimal_spec)
        json_output = renderer.render("server")

        config = json.loads(json_output)

        # Check default ports
        assert config["ports"]["http"] == 8500
        assert config["ports"]["grpc"] == 8502
        assert config["ports"]["dns"] == 8600
        assert config["ports"]["server"] == 8300
        assert config["ports"]["serf_lan"] == 8301
        assert config["ports"]["serf_wan"] == 8302

    def test_render_server_ui_enabled(self, minimal_spec):
        """Test UI is enabled by default."""
        renderer = ConsulRenderer("test", minimal_spec)
        json_output = renderer.render("server")

        config = json.loads(json_output)

        assert "ui_config" in config
        assert config["ui_config"]["enabled"] is True

    def test_render_server_connect_enabled(self, minimal_spec):
        """Test Connect is enabled by default."""
        renderer = ConsulRenderer("test", minimal_spec)
        json_output = renderer.render("server")

        config = json.loads(json_output)

        assert "connect" in config
        assert config["connect"]["enabled"] is True

    def test_render_server_telemetry(self, minimal_spec):
        """Test telemetry configuration."""
        renderer = ConsulRenderer("test", minimal_spec)
        json_output = renderer.render("server")

        config = json.loads(json_output)

        assert "telemetry" in config
        assert config["telemetry"]["prometheus_retention_time"] == "60s"
        assert config["telemetry"]["disable_hostname"] is True

    def test_render_server_acl_disabled(self, minimal_spec):
        """Test ACL is disabled by default."""
        renderer = ConsulRenderer("test", minimal_spec)
        json_output = renderer.render("server")

        config = json.loads(json_output)

        assert "acl" in config
        assert config["acl"]["enabled"] is False

    def test_render_server_networking(self, minimal_spec):
        """Test networking configuration."""
        renderer = ConsulRenderer("test", minimal_spec)
        json_output = renderer.render("server")

        config = json.loads(json_output)

        assert config["client_addr"] == "0.0.0.0"
        assert config["bind_addr"] == "0.0.0.0"

    def test_invalid_component(self, minimal_spec):
        """Test that invalid component raises error."""
        renderer = ConsulRenderer("test", minimal_spec)

        with pytest.raises(ValueError, match="Unknown Consul component"):
            renderer.render("invalid")

    def test_json_is_valid(self, minimal_spec):
        """Test that rendered output is valid JSON."""
        renderer = ConsulRenderer("test", minimal_spec)
        json_output = renderer.render("server")

        # Should parse without errors
        config = json.loads(json_output)
        assert config is not None
        assert isinstance(config, dict)

    def test_render_different_namespaces(self, minimal_spec):
        """Test rendering with different namespaces."""
        namespaces = ["dev", "staging", "production", "test-123"]

        for ns in namespaces:
            renderer = ConsulRenderer(ns, minimal_spec)
            json_output = renderer.render("server")
            config = json.loads(json_output)

            # Each retry_join entry should include the namespace
            for member in config["retry_join"]:
                assert ns in member

    def test_render_output_structure(self, minimal_spec):
        """Test output has all expected top-level keys."""
        renderer = ConsulRenderer("test", minimal_spec)
        json_output = renderer.render("server")
        config = json.loads(json_output)

        # Required top-level keys
        required_keys = [
            "datacenter", "data_dir", "log_level", "server",
            "client_addr", "bind_addr", "bootstrap_expect",
            "retry_join", "ui_config", "connect", "ports",
            "acl", "telemetry"
        ]

        for key in required_keys:
            assert key in config, f"Missing required key: {key}"

