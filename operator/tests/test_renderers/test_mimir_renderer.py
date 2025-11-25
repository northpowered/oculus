"""Tests for Mimir renderer."""

import pytest
import yaml
from oculus_operator.renderers import MimirRenderer
from oculus_operator.models import OculusSpec, StorageConfig, S3StorageConfig, MultitenancyConfig


class TestMimirRenderer:
    """Test MimirRenderer class."""

    def create_spec(self, multitenancy_enabled: bool = False) -> OculusSpec:
        """Helper to create test spec."""
        return OculusSpec(
            storage=StorageConfig(
                s3=S3StorageConfig(
                    endpoint="http://minio.test.svc.cluster.local:9000",
                    region="us-east-1",
                )
            ),
            multitenancy=MultitenancyConfig(enabled=multitenancy_enabled),
        )

    def test_render_distributor(self):
        """Test rendering distributor configuration."""
        spec = self.create_spec()
        renderer = MimirRenderer("test-namespace", spec)

        result = renderer.render("distributor")

        assert isinstance(result, str)
        config = yaml.safe_load(result)
        assert config["target"] == "distributor"
        assert "common" in config  # Mimir uses "common" wrapper for storage
        assert "common" in config or "distributor" in config

    def test_render_ingester(self):
        """Test rendering ingester configuration."""
        spec = self.create_spec()
        renderer = MimirRenderer("test-namespace", spec)

        result = renderer.render("ingester")

        config = yaml.safe_load(result)
        assert config["target"] == "ingester"
        assert "ingester" in config

    def test_render_querier(self):
        """Test rendering querier configuration."""
        spec = self.create_spec()
        renderer = MimirRenderer("test-namespace", spec)

        result = renderer.render("querier")

        config = yaml.safe_load(result)
        assert config["target"] == "querier"
        assert "querier" in config

    def test_render_query_frontend(self):
        """Test rendering query-frontend configuration."""
        spec = self.create_spec()
        renderer = MimirRenderer("test-namespace", spec)

        result = renderer.render("query-frontend")

        config = yaml.safe_load(result)
        assert config["target"] == "query-frontend"
        assert "frontend" in config  # Mimir uses "frontend" not "query_frontend"

    def test_render_store_gateway(self):
        """Test rendering store-gateway configuration."""
        spec = self.create_spec()
        renderer = MimirRenderer("test-namespace", spec)

        result = renderer.render("store-gateway")

        config = yaml.safe_load(result)
        assert config["target"] == "store-gateway"
        assert "store_gateway" in config

    def test_render_compactor(self):
        """Test rendering compactor configuration."""
        spec = self.create_spec()
        renderer = MimirRenderer("test-namespace", spec)

        result = renderer.render("compactor")

        config = yaml.safe_load(result)
        assert config["target"] == "compactor"
        assert "compactor" in config

    def test_unknown_component(self):
        """Test that unknown component raises ValueError."""
        spec = self.create_spec()
        renderer = MimirRenderer("test-namespace", spec)

        with pytest.raises(ValueError, match="Unknown Mimir component"):
            renderer.render("invalid-component")

    def test_multitenancy_enabled(self):
        """Test configuration with multitenancy enabled."""
        spec = self.create_spec(multitenancy_enabled=True)
        renderer = MimirRenderer("test-namespace", spec)

        result = renderer.render("distributor")

        config = yaml.safe_load(result)
        assert config["multitenancy_enabled"] is True

    def test_multitenancy_disabled(self):
        """Test configuration with multitenancy disabled."""
        spec = self.create_spec(multitenancy_enabled=False)
        renderer = MimirRenderer("test-namespace", spec)

        result = renderer.render("distributor")

        config = yaml.safe_load(result)
        assert config["multitenancy_enabled"] is False

    def test_all_components_have_s3_config(self):
        """Test that all components include S3 storage configuration."""
        spec = self.create_spec()
        renderer = MimirRenderer("test-namespace", spec)

        components = [
            "distributor",
            "ingester",
            "querier",
            "query-frontend",
            "store-gateway",
            "compactor",
        ]

        for component in components:
            result = renderer.render(component)
            config = yaml.safe_load(result)
            assert "blocks_storage" in config or "common" in config

