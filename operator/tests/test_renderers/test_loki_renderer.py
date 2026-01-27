"""Tests for Loki renderer."""

import pytest
import yaml
from oculus_operator.renderers.loki_renderer import LokiRenderer


class TestLokiRenderer:
    """Tests for LokiRenderer class."""
    
    def test_render_distributor(self, test_namespace, test_spec):
        """Test rendering Loki distributor configuration."""
        renderer = LokiRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("distributor")
        
        config = yaml.safe_load(yaml_output)
        
        assert config["target"] == "distributor"
        assert config["auth_enabled"] is True
        assert "distributor" in config
        assert "common" in config
        assert "server" in config
    
    def test_render_ingester(self, test_namespace, test_spec):
        """Test rendering Loki ingester configuration."""
        renderer = LokiRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("ingester")
        
        config = yaml.safe_load(yaml_output)
        
        assert config["target"] == "ingester"
        assert "ingester" in config
        assert "schema_config" in config
    
    def test_render_querier(self, test_namespace, test_spec):
        """Test rendering Loki querier configuration."""
        renderer = LokiRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("querier")
        
        config = yaml.safe_load(yaml_output)
        
        assert config["target"] == "querier"
        assert "querier" in config
    
    def test_render_query_frontend(self, test_namespace, test_spec):
        """Test rendering Loki query-frontend configuration."""
        renderer = LokiRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("query-frontend")
        
        config = yaml.safe_load(yaml_output)
        
        assert config["target"] == "query-frontend"
        assert "query_range" in config
        assert "frontend" in config
    
    def test_render_compactor(self, test_namespace, test_spec):
        """Test rendering Loki compactor configuration."""
        renderer = LokiRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("compactor")
        
        config = yaml.safe_load(yaml_output)
        
        assert config["target"] == "compactor"
        assert "compactor" in config
    
    def test_render_all_components(self, test_namespace, test_spec):
        """Test rendering all Loki components."""
        renderer = LokiRenderer(test_namespace, test_spec)
        
        components = [
            "distributor",
            "ingester",
            "querier",
            "query-frontend",
            "compactor",
        ]
        
        for component in components:
            yaml_output = renderer.render(component)
            config = yaml.safe_load(yaml_output)
            
            # All should have server config
            assert "server" in config
            assert config["server"]["http_listen_port"] == 3100
            
            # All should have storage config
            assert "common" in config or "storage_config" in config
    
    def test_invalid_component(self, test_namespace, test_spec):
        """Test that invalid component raises error."""
        renderer = LokiRenderer(test_namespace, test_spec)
        
        with pytest.raises(ValueError, match="Unknown Loki component"):
            renderer.render("invalid-component")
    
    def test_namespace_in_consul_host(self, test_namespace, test_spec):
        """Test that namespace is correctly used in Consul host."""
        renderer = LokiRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("distributor")
        
        # Verify namespace is used in consul host
        assert f"consul.{test_namespace}" in yaml_output
    
    def test_bucket_name_from_spec(self, test_namespace, test_spec):
        """Test that bucket name is taken from spec."""
        renderer = LokiRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("distributor")
        
        # Verify bucket name is from spec
        assert "loki-data" in yaml_output
    
    def test_auth_enabled_propagation(self, test_namespace, test_spec):
        """Test that auth_enabled propagates correctly."""
        renderer = LokiRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("distributor")
        
        config = yaml.safe_load(yaml_output)
        assert config["auth_enabled"] is True
    
    def test_schema_config_present(self, test_namespace, test_spec):
        """Test that schema_config is present in all components."""
        renderer = LokiRenderer(test_namespace, test_spec)
        
        components = ["distributor", "ingester", "querier"]
        
        for component in components:
            yaml_output = renderer.render(component)
            config = yaml.safe_load(yaml_output)
            
            assert "schema_config" in config
            assert "configs" in config["schema_config"]

