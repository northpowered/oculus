"""
Unit tests for ImageManager.
"""

import pytest
from oculus_operator.image_manager import ImageManager
from oculus_operator.models import OculusSpec, ComponentConfig


@pytest.mark.unit
class TestImageManager:
    """Tests for ImageManager."""

    def test_get_image_mimir(self, sample_oculus_platform_spec):
        """Test getting Mimir image."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        image = ImageManager.get_image("mimir", spec)
        assert image.startswith("grafana/mimir:")
        assert "2.15.0" in image or spec.mimir.version in image

    def test_get_image_loki(self, sample_oculus_platform_spec):
        """Test getting Loki image."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        image = ImageManager.get_image("loki", spec)
        assert image.startswith("grafana/loki:")

    def test_get_image_tempo(self, sample_oculus_platform_spec):
        """Test getting Tempo image."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        image = ImageManager.get_image("tempo", spec)
        assert image.startswith("grafana/tempo:")

    def test_get_image_grafana(self, sample_oculus_platform_spec):
        """Test getting Grafana image."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        image = ImageManager.get_image("grafana", spec)
        assert image.startswith("grafana/grafana:")

    def test_get_image_consul(self, sample_oculus_platform_spec):
        """Test getting Consul image."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        image = ImageManager.get_image("consul", spec)
        assert image.startswith("consul:")

    def test_get_image_minio(self, sample_oculus_platform_spec):
        """Test getting MinIO image."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        spec.minio = ComponentConfig(enabled=True, version="RELEASE.2024-01-01")
        image = ImageManager.get_image("minio", spec)
        assert image.startswith("minio/minio:")

    def test_get_image_unknown_component(self, sample_oculus_platform_spec):
        """Test getting image for unknown component raises error."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        with pytest.raises(ValueError, match="Unknown component"):
            ImageManager.get_image("unknown", spec)

    def test_get_version_from_spec(self, sample_oculus_platform_spec):
        """Test getting version from spec."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        spec.mimir.version = "2.20.0"
        version = ImageManager.get_version("mimir", spec)
        assert version == "2.20.0"

    def test_get_version_default(self, sample_oculus_platform_spec):
        """Test getting default version when not specified in spec."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        spec.mimir.version = None
        version = ImageManager.get_version("mimir", spec)
        assert version == "2.15.0"  # Default version

    def test_get_all_images(self, sample_oculus_platform_spec):
        """Test getting all component images."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        images = ImageManager.get_all_images(spec)

        # Should include enabled components
        assert "mimir" in images
        assert "loki" in images
        assert "tempo" in images
        assert "grafana" in images
        assert "consul" in images  # Always included if any component uses it

        # Should not include disabled components
        spec.grafana.enabled = False
        images = ImageManager.get_all_images(spec)
        assert "grafana" not in images

    def test_get_all_images_with_minio(self, sample_oculus_platform_spec):
        """Test getting all images including MinIO."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        spec.minio = ComponentConfig(enabled=True)
        images = ImageManager.get_all_images(spec)

        assert "minio" in images
        assert "minio-mc" in images

    def test_get_all_images_minio_disabled(self, sample_oculus_platform_spec):
        """Test that MinIO images are not included when disabled."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        spec.minio = ComponentConfig(enabled=False)
        images = ImageManager.get_all_images(spec)

        assert "minio" not in images
        assert "minio-mc" not in images

