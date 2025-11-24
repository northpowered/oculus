"""
Unit tests for ResourceUpdater.
"""

import pytest
from unittest.mock import MagicMock
from kubernetes.client.rest import ApiException

from oculus_operator.resource_updater import ResourceUpdater
from oculus_operator.models import OculusSpec, ResourceConfig, ResourceRequests, ResourceLimits


@pytest.mark.unit
class TestResourceUpdater:
    """Tests for ResourceUpdater."""

    @pytest.fixture
    def updater(self, mock_k8s_core_v1, mock_k8s_apps_v1):
        """Create ResourceUpdater instance."""
        return ResourceUpdater(mock_k8s_core_v1, mock_k8s_apps_v1)

    @pytest.fixture
    def sample_spec(self, sample_oculus_platform_spec):
        """Create OculusSpec with resource configuration."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        spec.mimir.resources = ResourceConfig(
            requests=ResourceRequests(cpu="500m", memory="1Gi"),
            limits=ResourceLimits(cpu="2", memory="4Gi"),
        )
        return spec

    def test_update_deployment_images(self, updater, sample_spec):
        """Test updating deployment images."""
        deployment = MagicMock()
        container = MagicMock()
        deployment.spec.template.spec.containers = [container]
        updater.apps_v1.read_namespaced_deployment.return_value = deployment
        updater.apps_v1.patch_namespaced_deployment.return_value = deployment

        result = updater.update_deployment_images("test-ns", sample_spec)

        assert result is True
        assert updater.apps_v1.patch_namespaced_deployment.call_count > 0

    def test_update_deployment_images_with_resources(self, updater, sample_spec):
        """Test updating deployment images with resource configuration."""
        deployment = MagicMock()
        container = MagicMock()
        deployment.spec.template.spec.containers = [container]
        updater.apps_v1.read_namespaced_deployment.return_value = deployment
        updater.apps_v1.patch_namespaced_deployment.return_value = deployment

        result = updater.update_deployment_images("test-ns", sample_spec)

        assert result is True
        # Verify resources were set
        assert container.resources is not None

    def test_update_deployment_images_not_found(self, updater, sample_spec):
        """Test updating deployment images when deployment doesn't exist."""
        updater.apps_v1.read_namespaced_deployment.side_effect = ApiException(status=404)

        result = updater.update_deployment_images("test-ns", sample_spec)

        assert result is True  # Should not fail, just skip missing deployments

    def test_update_statefulset_images(self, updater, sample_spec):
        """Test updating statefulset images."""
        statefulset = MagicMock()
        container = MagicMock()
        statefulset.spec.template.spec.containers = [container]
        updater.apps_v1.read_namespaced_stateful_set.return_value = statefulset
        updater.apps_v1.patch_namespaced_stateful_set.return_value = statefulset

        result = updater.update_statefulset_images("test-ns", sample_spec)

        assert result is True
        assert updater.apps_v1.patch_namespaced_stateful_set.call_count > 0

    def test_update_statefulset_images_with_resources(self, updater, sample_spec):
        """Test updating statefulset images with resource configuration."""
        statefulset = MagicMock()
        container = MagicMock()
        statefulset.spec.template.spec.containers = [container]
        updater.apps_v1.read_namespaced_stateful_set.return_value = statefulset
        updater.apps_v1.patch_namespaced_stateful_set.return_value = statefulset

        result = updater.update_statefulset_images("test-ns", sample_spec)

        assert result is True
        # Verify resources were set
        assert container.resources is not None

    def test_update_statefulset_images_not_found(self, updater, sample_spec):
        """Test updating statefulset images when statefulset doesn't exist."""
        updater.apps_v1.read_namespaced_stateful_set.side_effect = ApiException(status=404)

        result = updater.update_statefulset_images("test-ns", sample_spec)

        assert result is True  # Should not fail, just skip missing statefulsets

    def test_build_resource_requirements(self, updater):
        """Test building Kubernetes ResourceRequirements from config."""
        resource_config = ResourceConfig(
            requests=ResourceRequests(cpu="500m", memory="1Gi"),
            limits=ResourceLimits(cpu="2", memory="4Gi"),
        )

        requirements = updater._build_resource_requirements(resource_config)

        assert requirements.requests["cpu"] == "500m"
        assert requirements.requests["memory"] == "1Gi"
        assert requirements.limits["cpu"] == "2"
        assert requirements.limits["memory"] == "4Gi"

    def test_build_resource_requirements_partial(self, updater):
        """Test building ResourceRequirements with partial config."""
        resource_config = ResourceConfig(
            requests=ResourceRequests(cpu="500m"),
            limits=ResourceLimits(memory="4Gi"),
        )

        requirements = updater._build_resource_requirements(resource_config)

        assert requirements.requests["cpu"] == "500m"
        assert "memory" not in requirements.requests
        assert requirements.limits["memory"] == "4Gi"
        assert "cpu" not in requirements.limits

    def test_update_all_resources(self, updater, sample_spec):
        """Test updating all resources."""
        # Mock both methods
        updater.update_deployment_images = MagicMock(return_value=True)
        updater.update_statefulset_images = MagicMock(return_value=True)

        result = updater.update_all_resources("test-ns", sample_spec)

        assert result is True
        updater.update_deployment_images.assert_called_once_with("test-ns", sample_spec)
        updater.update_statefulset_images.assert_called_once_with("test-ns", sample_spec)

