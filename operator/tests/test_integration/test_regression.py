"""Regression tests for configuration generation."""

import pytest
import yaml
from oculus_operator.models import OculusSpec
from oculus_operator.renderers import (
    MimirRenderer,
    LokiRenderer,
    TempoRenderer,
    GrafanaRenderer,
)


class TestBackwardCompatibility:
    """Tests to ensure backward compatibility with expected formats."""
    
    @pytest.fixture
    def standard_spec(self) -> OculusSpec:
        """Standard spec for regression testing."""
        return OculusSpec.model_validate({
            "namespace": "oculus",
            "multitenancy": {
                "enabled": True,
                "tenantHeader": "X-Scope-OrgID",
                "defaultTenant": "default",
                "authEnabled": True,
            },
            "storage": {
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
            }
        })
    
    def test_mimir_distributor_structure(self, standard_spec):
        """Test Mimir distributor maintains expected structure."""
        renderer = MimirRenderer("oculus", standard_spec)
        yaml_output = renderer.render("distributor")
        config = yaml.safe_load(yaml_output)
        
        # Expected top-level keys
        expected_keys = ["target", "server", "distributor", "common",
                         "limits", "multitenancy_enabled", "memberlist"]
        for key in expected_keys:
            assert key in config, f"Missing expected key: {key}"
        
        # Target should be correct
        assert config["target"] == "distributor"
        
        # Server config structure
        assert "http_listen_port" in config["server"]
        assert "grpc_listen_port" in config["server"]
        
        # Storage structure
        assert "storage" in config["common"]
        assert "s3" in config["common"]["storage"]
        assert config["common"]["storage"]["s3"]["bucket_name"] == "mimir-data"
    
    def test_loki_distributor_structure(self, standard_spec):
        """Test Loki distributor maintains expected structure."""
        renderer = LokiRenderer("oculus", standard_spec)
        yaml_output = renderer.render("distributor")
        config = yaml.safe_load(yaml_output)
        
        # Expected top-level keys
        expected_keys = ["target", "server", "distributor", "common",
                         "auth_enabled", "schema_config", "limits_config",
                         "memberlist"]
        for key in expected_keys:
            assert key in config, f"Missing expected key: {key}"
        
        # Target should be correct
        assert config["target"] == "distributor"
        
        # Storage structure
        assert "storage_config" in config["common"]
        assert config["common"]["storage_config"]["aws"]["bucketnames"] == "loki-data"
    
    def test_tempo_distributor_structure(self, standard_spec):
        """Test Tempo distributor maintains expected structure."""
        renderer = TempoRenderer("oculus", standard_spec)
        yaml_output = renderer.render("distributor")
        config = yaml.safe_load(yaml_output)
        
        # Expected top-level keys
        expected_keys = ["target", "server", "distributor", "storage",
                         "multitenancy_enabled", "memberlist"]
        for key in expected_keys:
            assert key in config, f"Missing expected key: {key}"
        
        # Target should be correct
        assert config["target"] == "distributor"
        
        # Storage structure
        assert "trace" in config["storage"]
        assert config["storage"]["trace"]["backend"] == "s3"
        assert config["storage"]["trace"]["s3"]["bucket"] == "tempo-data"
    
    def test_grafana_server_ini_format(self, standard_spec):
        """Test Grafana server maintains INI format."""
        renderer = GrafanaRenderer("oculus", standard_spec)
        ini_output = renderer.render("server")
        
        # Expected sections
        expected_sections = [
            "[paths]",
            "[server]",
            "[database]",
            "[security]",
            "[users]",
            "[auth.anonymous]",
        ]
        
        for section in expected_sections:
            assert section in ini_output, f"Missing INI section: {section}"
        
        # Key settings
        assert "http_port = 3000" in ini_output
        assert "type = sqlite3" in ini_output
        assert "allow_sign_up = false" in ini_output
    
    def test_environment_variable_preservation(self, standard_spec):
        """Test that environment variables are preserved in output."""
        # Use env var placeholders in spec
        spec = OculusSpec.model_validate({
            "storage": {
                "s3": {
                    "endpoint": "${S3_ENDPOINT}",
                    "region": "${S3_REGION:-us-east-1}",
                }
            }
        })
        
        renderer = MimirRenderer("oculus", spec)
        yaml_output = renderer.render("distributor")
        
        # Env vars should be preserved as-is
        assert "${S3_ENDPOINT}" in yaml_output
        assert "${S3_REGION:-us-east-1}" in yaml_output
    
    def test_port_consistency(self, standard_spec):
        """Test that standard ports are consistent across components."""
        namespace = "oculus"
        
        # Mimir should use port 8080
        mimir = MimirRenderer(namespace, standard_spec)
        mimir_config = yaml.safe_load(mimir.render("distributor"))
        assert mimir_config["server"]["http_listen_port"] == 8080
        
        # Loki should use port 3100
        loki = LokiRenderer(namespace, standard_spec)
        loki_config = yaml.safe_load(loki.render("distributor"))
        assert loki_config["server"]["http_listen_port"] == 3100
        
        # Tempo should use port 3200
        tempo = TempoRenderer(namespace, standard_spec)
        tempo_config = yaml.safe_load(tempo.render("distributor"))
        assert tempo_config["server"]["http_listen_port"] == 3200
    
    def test_ring_configuration_structure(self, standard_spec):
        """Test that ring configuration maintains expected structure."""
        renderer = MimirRenderer("oculus", standard_spec)
        yaml_output = renderer.render("ingester")
        config = yaml.safe_load(yaml_output)
        
        # Ring should have expected structure
        assert "ingester" in config
        assert "ring" in config["ingester"]
        assert "kvstore" in config["ingester"]["ring"]
        assert "store" in config["ingester"]["ring"]["kvstore"]
        assert config["ingester"]["ring"]["kvstore"]["store"] == "consul"
    
    def test_multitenancy_header_consistency(self, standard_spec):
        """Test that multitenancy header is consistent."""
        namespace = "oculus"
        
        # All renderers should respect the tenant header
        renderers = [
            MimirRenderer(namespace, standard_spec),
            LokiRenderer(namespace, standard_spec),
            TempoRenderer(namespace, standard_spec),
        ]
        
        for renderer in renderers:
            yaml_output = renderer.render("distributor")
            # Multitenancy should be enabled
            assert "multitenancy" in yaml_output or "auth" in yaml_output


class TestOutputConsistency:
    """Tests for consistent output across multiple runs."""
    
    def test_deterministic_output(self):
        """Test that output is deterministic for same input."""
        spec = OculusSpec.model_validate({
            "storage": {"s3": {"endpoint": "http://minio:9000"}}
        })
        
        renderer1 = MimirRenderer("test", spec)
        renderer2 = MimirRenderer("test", spec)
        
        output1 = renderer1.render("distributor")
        output2 = renderer2.render("distributor")
        
        # Should produce identical output
        assert output1 == output2
    
    def test_yaml_is_valid_across_components(self):
        """Test that all component outputs are valid YAML."""
        spec = OculusSpec.model_validate({
            "storage": {"s3": {"endpoint": "http://minio:9000"}}
        })
        
        components = {
            MimirRenderer: ["distributor", "ingester", "querier",
                            "query-frontend", "store-gateway", "compactor"],
            LokiRenderer: ["distributor", "ingester", "querier",
                           "query-frontend", "compactor"],
            TempoRenderer: ["distributor", "ingester", "querier", "compactor"],
        }
        
        for renderer_class, component_list in components.items():
            renderer = renderer_class("test", spec)
            for component in component_list:
                yaml_output = renderer.render(component)
                # Should parse without error
                parsed = yaml.safe_load(yaml_output)
                assert isinstance(parsed, dict)
                assert "target" in parsed

