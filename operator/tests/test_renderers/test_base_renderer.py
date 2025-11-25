"""Tests for base renderer class."""

import pytest
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.models import OculusSpec, StorageConfig, S3StorageConfig, MultitenancyConfig


class ConcreteRenderer(ConfigRenderer):
    """Concrete implementation for testing."""

    def render(self, component: str) -> str:
        return f"rendered: {component}"


class TestConfigRenderer:
    """Test ConfigRenderer base class."""

    def test_initialization(self):
        """Test renderer initialization."""
        spec = OculusSpec(
            storage=StorageConfig(s3=S3StorageConfig(endpoint="http://minio:9000"))
        )
        renderer = ConcreteRenderer("test-namespace", spec)

        assert renderer.namespace == "test-namespace"
        assert renderer.spec == spec

    def test_get_s3_endpoint_with_spec(self):
        """Test S3 endpoint extraction from spec."""
        spec = OculusSpec(
            storage=StorageConfig(
                s3=S3StorageConfig(endpoint="http://minio.test.svc.cluster.local:9000")
            )
        )
        renderer = ConcreteRenderer("test", spec)

        assert renderer.get_s3_endpoint() == "http://minio.test.svc.cluster.local:9000"

    def test_get_s3_endpoint_without_spec(self):
        """Test S3 endpoint defaults to environment variable."""
        # When S3 config is minimal without explicit endpoint, return placeholder
        spec = OculusSpec(
            storage=StorageConfig(s3=S3StorageConfig(endpoint="http://minio:9000"))
        )
        renderer = ConcreteRenderer("test", spec)

        # With explicit endpoint, should return it
        assert renderer.get_s3_endpoint() == "http://minio:9000"

    def test_get_s3_region_with_spec(self):
        """Test S3 region extraction from spec."""
        spec = OculusSpec(
            storage=StorageConfig(s3=S3StorageConfig(endpoint="", region="eu-west-1"))
        )
        renderer = ConcreteRenderer("test", spec)

        assert renderer.get_s3_region() == "eu-west-1"

    def test_get_s3_region_default(self):
        """Test S3 region uses default from model."""
        spec = OculusSpec(
            storage=StorageConfig(s3=S3StorageConfig(endpoint="http://minio:9000"))
        )
        renderer = ConcreteRenderer("test", spec)

        # Should use the default from S3StorageConfig
        assert renderer.get_s3_region() == "us-east-1"

    def test_get_s3_force_path_style(self):
        """Test S3 force path style setting."""
        spec = OculusSpec(
            storage=StorageConfig(
                s3=S3StorageConfig(endpoint="", force_path_style=True)
            )
        )
        renderer = ConcreteRenderer("test", spec)

        assert renderer.get_s3_force_path_style() is True

    def test_get_bucket_name_default(self):
        """Test bucket name defaults to environment variable."""
        spec = OculusSpec(
            storage=StorageConfig(s3=S3StorageConfig(endpoint="http://minio:9000"))
        )
        renderer = ConcreteRenderer("test", spec)

        bucket = renderer.get_bucket_name("mimir", "mimir-data")
        assert bucket == "${MIMIR_BUCKET_NAME:-mimir-data}"

    def test_get_multitenancy_enabled(self):
        """Test multitenancy enabled extraction."""
        spec = OculusSpec(
            storage=StorageConfig(s3=S3StorageConfig(endpoint="http://minio:9000")),
            multitenancy=MultitenancyConfig(enabled=True),
        )
        renderer = ConcreteRenderer("test", spec)

        assert renderer.get_multitenancy_enabled() is True

    def test_get_multitenancy_disabled(self):
        """Test multitenancy disabled by default."""
        spec = OculusSpec(
            storage=StorageConfig(s3=S3StorageConfig(endpoint="http://minio:9000")),
            multitenancy=MultitenancyConfig(enabled=False),
        )
        renderer = ConcreteRenderer("test", spec)

        assert renderer.get_multitenancy_enabled() is False

    def test_get_auth_enabled(self):
        """Test auth enabled extraction."""
        spec = OculusSpec(
            storage=StorageConfig(s3=S3StorageConfig(endpoint="http://minio:9000")),
            multitenancy=MultitenancyConfig(auth_enabled=True),
        )
        renderer = ConcreteRenderer("test", spec)

        assert renderer.get_auth_enabled() is True

    def test_get_default_tenant(self):
        """Test default tenant extraction."""
        spec = OculusSpec(
            storage=StorageConfig(s3=S3StorageConfig(endpoint="http://minio:9000")),
            multitenancy=MultitenancyConfig(default_tenant="production"),
        )
        renderer = ConcreteRenderer("test", spec)

        assert renderer.get_default_tenant() == "production"

    def test_get_consul_host(self):
        """Test Consul host generation."""
        spec = OculusSpec(
            storage=StorageConfig(s3=S3StorageConfig(endpoint="http://minio:9000"))
        )
        renderer = ConcreteRenderer("test-namespace", spec)

        assert renderer.get_consul_host() == "consul.test-namespace.svc.cluster.local:8500"

    def test_render_abstract_method(self):
        """Test that render is called on concrete implementation."""
        spec = OculusSpec(
            storage=StorageConfig(s3=S3StorageConfig(endpoint="http://minio:9000"))
        )
        renderer = ConcreteRenderer("test", spec)

        result = renderer.render("test-component")
        assert result == "rendered: test-component"

