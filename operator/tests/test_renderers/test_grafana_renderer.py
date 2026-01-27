"""Tests for Grafana renderer."""

import pytest
import yaml
from oculus_operator.renderers.grafana_renderer import GrafanaRenderer


class TestGrafanaRenderer:
    """Tests for GrafanaRenderer class."""
    
    def test_render_server(self, test_namespace, test_spec):
        """Test rendering Grafana server configuration (INI format)."""
        renderer = GrafanaRenderer(test_namespace, test_spec)
        ini_output = renderer.render("server")
        
        # Should be INI format
        assert "[server]" in ini_output
        assert "[paths]" in ini_output
        assert "[database]" in ini_output
        assert "[security]" in ini_output
        assert "[users]" in ini_output
        
        # Verify some key settings
        assert "http_port = 3000" in ini_output
        assert "type = sqlite3" in ini_output
    
    def test_render_datasources(self, test_namespace, test_spec):
        """Test rendering Grafana datasources configuration (YAML format)."""
        renderer = GrafanaRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("datasources")
        
        config = yaml.safe_load(yaml_output)
        
        # Should have datasources list
        assert "apiVersion" in config
        assert "datasources" in config
        assert len(config["datasources"]) >= 3  # Mimir, Loki, Tempo
        
        # Check datasource names
        datasource_names = [ds["name"] for ds in config["datasources"]]
        assert "Mimir" in datasource_names
        assert "Loki" in datasource_names
        assert "Tempo" in datasource_names
    
    def test_datasources_have_correct_types(self, test_namespace, test_spec):
        """Test that datasources have correct types."""
        renderer = GrafanaRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("datasources")
        
        config = yaml.safe_load(yaml_output)
        datasources = {ds["name"]: ds for ds in config["datasources"]}
        
        assert datasources["Mimir"]["type"] == "prometheus"
        assert datasources["Loki"]["type"] == "loki"
        assert datasources["Tempo"]["type"] == "tempo"
    
    def test_datasources_use_namespace(self, test_namespace, test_spec):
        """Test that datasources use correct namespace for URLs."""
        renderer = GrafanaRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("datasources")
        
        config = yaml.safe_load(yaml_output)
        
        for ds in config["datasources"]:
            # All datasource URLs should include the test namespace
            assert test_namespace in ds["url"]
            assert ".svc.cluster.local" in ds["url"]
    
    def test_datasources_with_multitenancy(self, test_namespace, test_spec):
        """Test that datasources include tenant headers when enabled."""
        renderer = GrafanaRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("datasources")
        
        config = yaml.safe_load(yaml_output)
        datasources = {ds["name"]: ds for ds in config["datasources"]}
        
        # Check Mimir has X-Scope-OrgID header
        mimir_headers = datasources["Mimir"].get("jsonData", {}).get(
            "httpHeaderName1", ""
        )
        assert "X-Scope-OrgID" in str(mimir_headers)
        
        # Check Loki has X-Scope-OrgID header
        loki_headers = datasources["Loki"].get("jsonData", {}).get(
            "httpHeaderName1", ""
        )
        assert "X-Scope-OrgID" in str(loki_headers)
    
    def test_datasources_correlations(self, test_namespace, test_spec):
        """Test that datasource correlations are set up."""
        renderer = GrafanaRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("datasources")
        
        config = yaml.safe_load(yaml_output)
        datasources = {ds["name"]: ds for ds in config["datasources"]}
        
        # Tempo should have correlations to logs and metrics
        tempo_correlations = datasources["Tempo"].get("jsonData", {}).get(
            "tracesToLogsV2", {}
        )
        assert tempo_correlations.get("datasourceUid") == "loki"
    
    def test_invalid_component(self, test_namespace, test_spec):
        """Test that invalid component raises error."""
        renderer = GrafanaRenderer(test_namespace, test_spec)
        
        with pytest.raises(ValueError, match="Unknown Grafana component"):
            renderer.render("invalid-component")
    
    def test_server_with_ingress_subpath(self, test_namespace):
        """Test server config with ingress subpath."""
        from oculus_operator.models import OculusSpec
        
        spec = OculusSpec.model_validate({
            "storage": {"s3": {"endpoint": "http://minio:9000"}},
            "grafana": {
                "ingress": {
                    "enabled": True,
                    "host": "example.com",
                    "pathPrefix": "/grafana"
                }
            }
        })
        
        renderer = GrafanaRenderer(test_namespace, spec)
        ini_output = renderer.render("server")
        
        # Should have subpath configuration
        assert "root_url" in ini_output
        assert "/grafana" in ini_output
    
    def test_render_all_components(self, test_namespace, test_spec):
        """Test rendering all Grafana components."""
        renderer = GrafanaRenderer(test_namespace, test_spec)
        
        components = ["server", "datasources"]
        
        for component in components:
            output = renderer.render(component)
            assert len(output) > 0
            
            if component == "server":
                assert "[server]" in output
            else:
                # Should be valid YAML
                config = yaml.safe_load(output)
                assert config is not None

