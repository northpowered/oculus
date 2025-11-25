"""Tests for Tempo renderer."""

import pytest
import yaml
from oculus_operator.renderers.tempo_renderer import TempoRenderer


class TestTempoRenderer:
    """Tests for TempoRenderer class."""
    
    def test_render_distributor(self, test_namespace, test_spec):
        """Test rendering Tempo distributor configuration."""
        renderer = TempoRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("distributor")
        
        config = yaml.safe_load(yaml_output)
        
        assert config["target"] == "distributor"
        assert "distributor" in config
        assert "server" in config
        assert "storage" in config
    
    def test_render_ingester(self, test_namespace, test_spec):
        """Test rendering Tempo ingester configuration."""
        renderer = TempoRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("ingester")
        
        config = yaml.safe_load(yaml_output)
        
        assert config["target"] == "ingester"
        assert "ingester" in config
    
    def test_render_querier(self, test_namespace, test_spec):
        """Test rendering Tempo querier configuration."""
        renderer = TempoRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("querier")
        
        config = yaml.safe_load(yaml_output)
        
        assert config["target"] == "querier"
        assert "querier" in config
    
    def test_render_compactor(self, test_namespace, test_spec):
        """Test rendering Tempo compactor configuration."""
        renderer = TempoRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("compactor")
        
        config = yaml.safe_load(yaml_output)
        
        assert config["target"] == "compactor"
        assert "compactor" in config
    
    def test_render_all_components(self, test_namespace, test_spec):
        """Test rendering all Tempo components."""
        renderer = TempoRenderer(test_namespace, test_spec)
        
        components = [
            "distributor",
            "ingester",
            "querier",
            "compactor",
        ]
        
        for component in components:
            yaml_output = renderer.render(component)
            config = yaml.safe_load(yaml_output)
            
            # All should have server config
            assert "server" in config
            assert config["server"]["http_listen_port"] == 3200
            
            # All should have storage config
            assert "storage" in config
    
    def test_invalid_component(self, test_namespace, test_spec):
        """Test that invalid component raises error."""
        renderer = TempoRenderer(test_namespace, test_spec)
        
        with pytest.raises(ValueError, match="Unknown Tempo component"):
            renderer.render("invalid-component")
    
    def test_namespace_in_consul_host(self, test_namespace, test_spec):
        """Test that namespace is correctly used in memberlist configuration."""
        renderer = TempoRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("distributor")
        
        # Verify namespace is used in memberlist join members
        assert f".{test_namespace}.svc.cluster.local" in yaml_output
    
    def test_bucket_name_from_spec(self, test_namespace, test_spec):
        """Test that bucket name is taken from spec."""
        renderer = TempoRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("distributor")
        
        # Verify bucket name is from spec
        assert "tempo-data" in yaml_output
    
    def test_multitenancy_enabled(self, test_namespace, test_spec):
        """Test that multitenancy is enabled correctly."""
        renderer = TempoRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("distributor")
        
        config = yaml.safe_load(yaml_output)
        assert config["multitenancy_enabled"] is True
    
    def test_storage_backend_s3(self, test_namespace, test_spec):
        """Test that S3 storage backend is configured."""
        renderer = TempoRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("distributor")
        
        config = yaml.safe_load(yaml_output)
        assert "storage" in config
        assert "trace" in config["storage"]
        assert config["storage"]["trace"]["backend"] == "s3"
        assert "s3" in config["storage"]["trace"]
    
    def test_metrics_generator_component(self, test_namespace, test_spec):
        """Test rendering metrics-generator component."""
        renderer = TempoRenderer(test_namespace, test_spec)
        yaml_output = renderer.render("metrics-generator")
        
        config = yaml.safe_load(yaml_output)
        
        assert config["target"] == "metrics-generator"
        assert "metrics_generator" in config
        # Should have remote write to Mimir
        assert "storage" in config["metrics_generator"]["processor"]
        assert "remote_write" in config["metrics_generator"]["processor"]["storage"]

