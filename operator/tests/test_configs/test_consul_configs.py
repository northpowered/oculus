"""Tests for Consul configuration models."""

import pytest
import json
from pydantic import ValidationError
from oculus_operator.configs.consul import (
    ConsulServerConfig,
    ConsulPortsConfig,
    ConsulACLConfig,
    ConsulUIConfig,
    ConsulConnectConfig,
    ConsulTelemetryConfig,
    ConsulPerformanceConfig,
)


class TestConsulServerConfig:
    """Tests for Consul server configuration."""

    def test_from_oculus_spec_defaults(self):
        """Test config generation with defaults."""
        config = ConsulServerConfig.from_oculus_spec(
            namespace="oculus",
            replicas=3,
        )

        assert config.datacenter == "oculus"
        assert config.bootstrap_expect == 3
        assert len(config.retry_join) == 3
        assert "consul-0.consul-headless.oculus" in config.retry_join[0]
        assert "consul-1.consul-headless.oculus" in config.retry_join[1]
        assert "consul-2.consul-headless.oculus" in config.retry_join[2]

    def test_to_json(self):
        """Test JSON serialization."""
        config = ConsulServerConfig.from_oculus_spec(
            namespace="oculus",
            replicas=3,
        )

        json_output = config.to_json()
        parsed = json.loads(json_output)

        # Check core settings
        assert parsed["datacenter"] == "oculus"
        assert parsed["server"] is True
        assert parsed["bootstrap_expect"] == 3
        assert parsed["data_dir"] == "/consul/data"
        assert parsed["log_level"] == "INFO"

        # Check networking
        assert parsed["client_addr"] == "0.0.0.0"
        assert parsed["bind_addr"] == "0.0.0.0"

        # Check ports
        assert "ports" in parsed
        assert parsed["ports"]["http"] == 8500
        assert parsed["ports"]["grpc"] == 8502
        assert parsed["ports"]["dns"] == 8600

        # Check UI
        assert "ui_config" in parsed
        assert parsed["ui_config"]["enabled"] is True

        # Check retry_join
        assert len(parsed["retry_join"]) == 3

        # Namespace should not be serialized
        assert "namespace" not in parsed

    def test_retry_join_uses_namespace(self):
        """Test retry_join includes correct namespace."""
        config = ConsulServerConfig.from_oculus_spec(
            namespace="custom-namespace",
            replicas=3,
        )

        for member in config.retry_join:
            assert "custom-namespace" in member
            assert ".svc.cluster.local" in member

    def test_retry_join_includes_all_replicas(self):
        """Test retry_join has entry for each replica."""
        config = ConsulServerConfig.from_oculus_spec(
            namespace="oculus",
            replicas=5,
        )

        assert len(config.retry_join) == 5
        for i in range(5):
            expected = (
                f"consul-{i}.consul-headless.oculus.svc.cluster.local"
            )
            assert expected in config.retry_join

    def test_odd_replicas_no_warning(self):
        """Test odd replicas don't trigger warning."""
        import warnings
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            config = ConsulServerConfig.from_oculus_spec(
                namespace="oculus",
                replicas=3,
            )
            # No warning for odd number
            quorum_warnings = [
                warning for warning in w
                if "even" in str(warning.message).lower()
            ]
            assert len(quorum_warnings) == 0

    def test_even_replicas_warning(self):
        """Test even replicas trigger quorum warning."""
        import warnings
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            config = ConsulServerConfig.from_oculus_spec(
                namespace="oculus",
                replicas=4,  # Even number
            )
            # Should warn about even bootstrap_expect
            quorum_warnings = [
                warning for warning in w
                if "even" in str(warning.message).lower()
            ]
            assert len(quorum_warnings) > 0

    def test_acl_enabled(self):
        """Test ACL configuration."""
        config = ConsulServerConfig.from_oculus_spec(
            namespace="oculus",
            replicas=3,
            acl_enabled=True,
        )

        assert config.acl.enabled is True

        json_output = config.to_json()
        parsed = json.loads(json_output)
        assert parsed["acl"]["enabled"] is True

    def test_telemetry_enabled(self):
        """Test telemetry configuration."""
        config = ConsulServerConfig.from_oculus_spec(
            namespace="oculus",
            replicas=3,
            enable_telemetry=True,
        )

        assert config.telemetry is not None
        assert config.telemetry.prometheus_retention_time == "60s"
        assert config.telemetry.disable_hostname is True

    def test_telemetry_disabled(self):
        """Test telemetry can be disabled."""
        config = ConsulServerConfig.from_oculus_spec(
            namespace="oculus",
            replicas=3,
            enable_telemetry=False,
        )

        assert config.telemetry is None

    def test_custom_datacenter(self):
        """Test custom datacenter name."""
        config = ConsulServerConfig.from_oculus_spec(
            namespace="oculus",
            replicas=3,
            datacenter="prod-dc1",
        )

        assert config.datacenter == "prod-dc1"

    def test_single_replica(self):
        """Test single replica configuration."""
        config = ConsulServerConfig.from_oculus_spec(
            namespace="oculus",
            replicas=1,
        )

        assert config.bootstrap_expect == 1
        assert len(config.retry_join) == 1

    def test_max_replicas(self):
        """Test maximum replicas (9)."""
        config = ConsulServerConfig.from_oculus_spec(
            namespace="oculus",
            replicas=9,
        )

        assert config.bootstrap_expect == 9
        assert len(config.retry_join) == 9


class TestConsulPortsConfig:
    """Tests for Consul ports configuration."""

    def test_default_ports(self):
        """Test default port values."""
        ports = ConsulPortsConfig()

        assert ports.http == 8500
        assert ports.grpc == 8502
        assert ports.dns == 8600
        assert ports.server == 8300
        assert ports.serf_lan == 8301
        assert ports.serf_wan == 8302

    def test_custom_ports(self):
        """Test custom port values."""
        ports = ConsulPortsConfig(
            http=9500,
            grpc=9502,
            dns=9600,
            server=9300,
            serf_lan=9301,
            serf_wan=9302,
        )

        assert ports.http == 9500
        assert ports.grpc == 9502
        assert ports.dns == 9600

    def test_duplicate_ports_fail(self):
        """Test that duplicate ports are rejected."""
        with pytest.raises(ValidationError, match="unique"):
            ConsulPortsConfig(
                http=8500,
                grpc=8500,  # Duplicate!
            )

    def test_all_ports_same_fails(self):
        """Test that all same ports are rejected."""
        with pytest.raises(ValidationError, match="unique"):
            ConsulPortsConfig(
                http=8500,
                grpc=8500,
                dns=8500,
                server=8500,
                serf_lan=8500,
                serf_wan=8500,
            )

    def test_port_range_validation_too_low(self):
        """Test port validation for too low values."""
        with pytest.raises(ValidationError):
            ConsulPortsConfig(http=0)

    def test_port_range_validation_too_high(self):
        """Test port validation for too high values."""
        with pytest.raises(ValidationError):
            ConsulPortsConfig(http=65536)

    def test_port_range_validation_valid_edges(self):
        """Test edge cases for port range."""
        ports = ConsulPortsConfig(
            http=1,
            grpc=2,
            dns=3,
            server=4,
            serf_lan=5,
            serf_wan=65535,
        )
        assert ports.http == 1
        assert ports.serf_wan == 65535


class TestConsulACLConfig:
    """Tests for Consul ACL configuration."""

    def test_acl_disabled_default(self):
        """Test ACL is disabled by default."""
        acl = ConsulACLConfig()
        assert acl.enabled is False
        assert acl.default_policy == "allow"

    def test_acl_enabled_with_allow_warns(self):
        """Test warning when ACL enabled with allow policy."""
        import warnings
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            acl = ConsulACLConfig(enabled=True, default_policy="allow")
            security_warnings = [
                warning for warning in w
                if "security" in str(warning.message).lower()
            ]
            assert len(security_warnings) > 0

    def test_acl_enabled_with_deny_no_warning(self):
        """Test no warning when ACL enabled with deny policy."""
        import warnings
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            acl = ConsulACLConfig(enabled=True, default_policy="deny")
            security_warnings = [
                warning for warning in w
                if "security" in str(warning.message).lower()
            ]
            assert len(security_warnings) == 0

    def test_token_persistence(self):
        """Test token persistence configuration."""
        acl = ConsulACLConfig(
            enabled=True,
            enable_token_persistence=True,
        )
        assert acl.enable_token_persistence is True


class TestConsulUIConfig:
    """Tests for Consul UI configuration."""

    def test_ui_enabled_default(self):
        """Test UI is enabled by default."""
        ui = ConsulUIConfig()
        assert ui.enabled is True

    def test_ui_disabled(self):
        """Test UI can be disabled."""
        ui = ConsulUIConfig(enabled=False)
        assert ui.enabled is False

    def test_content_path(self):
        """Test content path configuration."""
        ui = ConsulUIConfig(content_path="/ui")
        assert ui.content_path == "/ui"


class TestConsulConnectConfig:
    """Tests for Consul Connect configuration."""

    def test_connect_enabled_default(self):
        """Test Connect is enabled by default."""
        connect = ConsulConnectConfig()
        assert connect.enabled is True

    def test_connect_disabled(self):
        """Test Connect can be disabled."""
        connect = ConsulConnectConfig(enabled=False)
        assert connect.enabled is False


class TestConsulTelemetryConfig:
    """Tests for Consul telemetry configuration."""

    def test_telemetry_defaults(self):
        """Test telemetry default values."""
        telemetry = ConsulTelemetryConfig()
        assert telemetry.prometheus_retention_time == "60s"
        assert telemetry.disable_hostname is True

    def test_custom_retention(self):
        """Test custom retention time."""
        telemetry = ConsulTelemetryConfig(
            prometheus_retention_time="120s"
        )
        assert telemetry.prometheus_retention_time == "120s"


class TestConsulPerformanceConfig:
    """Tests for Consul performance configuration."""

    def test_performance_defaults(self):
        """Test performance default values."""
        perf = ConsulPerformanceConfig()
        assert perf.raft_multiplier == 1

    def test_custom_raft_multiplier(self):
        """Test custom raft multiplier."""
        perf = ConsulPerformanceConfig(raft_multiplier=5)
        assert perf.raft_multiplier == 5

    def test_raft_multiplier_range_validation(self):
        """Test raft multiplier range validation."""
        # Valid range
        perf = ConsulPerformanceConfig(raft_multiplier=10)
        assert perf.raft_multiplier == 10

        # Too low
        with pytest.raises(ValidationError):
            ConsulPerformanceConfig(raft_multiplier=0)

        # Too high
        with pytest.raises(ValidationError):
            ConsulPerformanceConfig(raft_multiplier=11)


class TestIntegration:
    """Integration tests for complete Consul configurations."""

    def test_complete_config_generation(self):
        """Test generating complete Consul configuration."""
        config = ConsulServerConfig.from_oculus_spec(
            namespace="production",
            replicas=5,
            datacenter="prod-dc1",
            acl_enabled=True,
            enable_telemetry=True,
        )

        # Verify all components
        assert config.datacenter == "prod-dc1"
        assert config.bootstrap_expect == 5
        assert len(config.retry_join) == 5
        assert config.acl.enabled is True
        assert config.telemetry is not None
        assert config.ui_config.enabled is True
        assert config.connect.enabled is True

        # Verify JSON output
        json_output = config.to_json()
        parsed = json.loads(json_output)
        assert parsed is not None
        assert "datacenter" in parsed
        assert "bootstrap_expect" in parsed
        assert "retry_join" in parsed

    def test_minimal_config(self):
        """Test minimal Consul configuration."""
        config = ConsulServerConfig.from_oculus_spec(
            namespace="dev",
            replicas=1,
            enable_telemetry=False,
        )

        assert config.bootstrap_expect == 1
        assert len(config.retry_join) == 1
        assert config.telemetry is None

        # Should still serialize to valid JSON
        json_output = config.to_json()
        parsed = json.loads(json_output)
        assert parsed is not None

