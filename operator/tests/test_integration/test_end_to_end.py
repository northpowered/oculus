"""End-to-end tests for complete configuration flow."""

import pytest
import yaml
from oculus_operator.models import OculusSpec
from oculus_operator.serialization import from_crd_dict
from oculus_operator.renderers import (
    MimirRenderer,
    LokiRenderer,
    TempoRenderer,
    GrafanaRenderer,
)


class TestEndToEnd:
    """End-to-end integration tests."""
    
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
        
        # Tempo
        tempo_renderer = TempoRenderer(namespace, spec)
        for component in ["distributor", "ingester", "querier"]:
            configs[f"tempo-{component}"] = tempo_renderer.render(component)
        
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
        
        # Tempo should have multitenancy_enabled: true
        tempo = TempoRenderer(namespace, spec)
        config = yaml.safe_load(tempo.render("distributor"))
        assert config["multitenancy_enabled"] is True
    
    def test_per_component_bucket_configuration(self):
        """Test per-component bucket configuration."""
        spec = OculusSpec.model_validate({
            "storage": {
                "s3": {
                    "endpoint": "http://minio:9000",
                    "components": {
                        "mimir": {"bucket": "custom-mimir-bucket"},
                        "loki": {"bucket": "custom-loki-bucket"},
                        "tempo": {"bucket": "custom-tempo-bucket"},
                    }
                }
            }
        })
        
        namespace = "test"
        
        # Mimir should use custom bucket
        mimir = MimirRenderer(namespace, spec)
        mimir_yaml = mimir.render("distributor")
        assert "custom-mimir-bucket" in mimir_yaml
        
        # Loki should use custom bucket
        loki = LokiRenderer(namespace, spec)
        loki_yaml = loki.render("distributor")
        assert "custom-loki-bucket" in loki_yaml
        
        # Tempo should use custom bucket
        tempo = TempoRenderer(namespace, spec)
        tempo_yaml = tempo.render("distributor")
        assert "custom-tempo-bucket" in tempo_yaml
    
    def test_all_components_generate_valid_yaml(self):
        """Test that all components generate valid YAML."""
        spec = OculusSpec.model_validate({
            "storage": {"s3": {"endpoint": "http://minio:9000"}}
        })
        
        namespace = "test"
        
        test_cases = [
            (MimirRenderer, ["distributor", "ingester", "querier",
                             "query-frontend", "store-gateway", "compactor"]),
            (LokiRenderer, ["distributor", "ingester", "querier",
                            "query-frontend", "compactor"]),
            (TempoRenderer, ["distributor", "ingester", "querier",
                             "compactor", "metrics-generator"]),
        ]
        
        for renderer_class, components in test_cases:
            renderer = renderer_class(namespace, spec)
            for component in components:
                yaml_output = renderer.render(component)
                # Should parse without errors
                parsed = yaml.safe_load(yaml_output)
                assert parsed is not None
                assert "target" in parsed
                assert "server" in parsed
    
    def test_consul_host_uses_correct_namespace(self):
        """Test that Consul host references use the correct namespace."""
        spec = OculusSpec.model_validate({
            "storage": {"s3": {"endpoint": "http://minio:9000"}}
        })
        
        namespace = "custom-namespace"
        
        # All renderers should use the custom namespace in Consul host
        renderers = [
            MimirRenderer(namespace, spec),
            LokiRenderer(namespace, spec),
            TempoRenderer(namespace, spec),
        ]
        
        for renderer in renderers:
            yaml_output = renderer.render("distributor")
            expected_consul = f"consul.{namespace}.svc.cluster.local:8500"
            assert expected_consul in yaml_output
    
    def test_grafana_datasources_integration(self):
        """Test Grafana datasources reference correct services."""
        spec = OculusSpec.model_validate({
            "storage": {"s3": {"endpoint": "http://minio:9000"}},
            "mimir": {"enabled": True},
            "loki": {"enabled": True},
            "tempo": {"enabled": True},
        })
        
        namespace = "integration-test"
        renderer = GrafanaRenderer(namespace, spec)
        
        yaml_output = renderer.render("datasources")
        config = yaml.safe_load(yaml_output)
        
        datasources = {ds["name"]: ds for ds in config["datasources"]}
        
        # Mimir URL should use correct namespace
        assert namespace in datasources["Mimir"]["url"]
        assert "mimir-query-frontend" in datasources["Mimir"]["url"]
        
        # Loki URL should use correct namespace
        assert namespace in datasources["Loki"]["url"]
        assert "loki-query-frontend" in datasources["Loki"]["url"]
        
        # Tempo URL should use correct namespace
        assert namespace in datasources["Tempo"]["url"]
        assert "tempo-query-frontend" in datasources["Tempo"]["url"]

