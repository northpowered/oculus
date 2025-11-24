"""
Unit tests for HPAManager.
"""

import pytest
from unittest.mock import MagicMock
from kubernetes.client.rest import ApiException

from oculus_operator.hpa_manager import HPAManager
from oculus_operator.models import OculusSpec, HPASpec


@pytest.mark.unit
class TestHPAManager:
    """Tests for HPAManager."""

    @pytest.fixture
    def hpa_manager(self):
        """Create HPAManager instance."""
        mock_autoscaling_v1 = MagicMock()
        return HPAManager(mock_autoscaling_v1)

    @pytest.fixture
    def sample_spec_with_hpa(self, sample_oculus_platform_spec):
        """Create OculusSpec with HPA enabled."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        spec.mimir.hpa = HPASpec(
            enabled=True,
            min_replicas=2,
            max_replicas=10,
            target_cpu_utilization=70,
            target_memory_utilization=80,
        )
        return spec

    def test_deploy_hpas_enabled(self, hpa_manager, sample_spec_with_hpa):
        """Test deploying HPAs when enabled."""
        hpa_manager.autoscaling_v1.read_namespaced_horizontal_pod_autoscaler.side_effect = (
            ApiException(status=404)
        )
        hpa_manager.autoscaling_v1.create_namespaced_horizontal_pod_autoscaler.return_value = (
            None
        )

        result = hpa_manager.deploy_hpas("test-ns", sample_spec_with_hpa)

        assert result is True
        # Should create HPAs for mimir microservices
        assert (
            hpa_manager.autoscaling_v1.create_namespaced_horizontal_pod_autoscaler.call_count
            > 0
        )

    def test_deploy_hpas_disabled(self, hpa_manager, sample_oculus_platform_spec):
        """Test that HPAs are not deployed when disabled."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        spec.mimir.hpa = HPASpec(enabled=False)

        result = hpa_manager.deploy_hpas("test-ns", spec)

        assert result is True
        # Should not create any HPAs
        hpa_manager.autoscaling_v1.create_namespaced_horizontal_pod_autoscaler.assert_not_called()

    def test_deploy_hpas_component_disabled(self, hpa_manager, sample_oculus_platform_spec):
        """Test that HPAs are not deployed for disabled components."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        spec.mimir.enabled = False

        result = hpa_manager.deploy_hpas("test-ns", spec)

        assert result is True
        # Should not create HPAs for disabled components
        hpa_manager.autoscaling_v1.create_namespaced_horizontal_pod_autoscaler.assert_not_called()

    def test_deploy_hpa_update_existing(self, hpa_manager, sample_spec_with_hpa):
        """Test updating an existing HPA."""
        existing_hpa = MagicMock()
        hpa_manager.autoscaling_v1.read_namespaced_horizontal_pod_autoscaler.return_value = (
            existing_hpa
        )
        hpa_manager.autoscaling_v1.patch_namespaced_horizontal_pod_autoscaler.return_value = (
            None
        )

        result = hpa_manager._deploy_hpa(
            "test-ns",
            "mimir-distributor",
            sample_spec_with_hpa.mimir.hpa,
        )

        assert result is True
        hpa_manager.autoscaling_v1.patch_namespaced_horizontal_pod_autoscaler.assert_called_once()

    def test_deploy_hpa_create_new(self, hpa_manager, sample_spec_with_hpa):
        """Test creating a new HPA."""
        hpa_manager.autoscaling_v1.read_namespaced_horizontal_pod_autoscaler.side_effect = (
            ApiException(status=404)
        )
        hpa_manager.autoscaling_v1.create_namespaced_horizontal_pod_autoscaler.return_value = (
            None
        )

        result = hpa_manager._deploy_hpa(
            "test-ns",
            "mimir-distributor",
            sample_spec_with_hpa.mimir.hpa,
        )

        assert result is True
        hpa_manager.autoscaling_v1.create_namespaced_horizontal_pod_autoscaler.assert_called_once()

    def test_deploy_hpa_deployment_not_found(self, hpa_manager, sample_spec_with_hpa):
        """Test HPA creation when deployment doesn't exist."""
        # First call for HPA read returns 404, second for deployment check
        hpa_manager.autoscaling_v1.read_namespaced_horizontal_pod_autoscaler.side_effect = [
            ApiException(status=404),
            ApiException(status=404),
        ]

        result = hpa_manager._deploy_hpa(
            "test-ns",
            "mimir-distributor",
            sample_spec_with_hpa.mimir.hpa,
        )

        # Should return True (gracefully handle missing deployment)
        assert result is True

    def test_delete_hpa_success(self, hpa_manager):
        """Test deleting an HPA."""
        hpa_manager.autoscaling_v1.delete_namespaced_horizontal_pod_autoscaler.return_value = (
            None
        )

        hpa_manager._delete_hpa("test-ns", "test-hpa")

        hpa_manager.autoscaling_v1.delete_namespaced_horizontal_pod_autoscaler.assert_called_once_with(
            name="test-hpa", namespace="test-ns"
        )

    def test_delete_hpa_not_found(self, hpa_manager):
        """Test deleting an HPA that doesn't exist."""
        hpa_manager.autoscaling_v1.delete_namespaced_horizontal_pod_autoscaler.side_effect = (
            ApiException(status=404)
        )

        # Should not raise exception
        hpa_manager._delete_hpa("test-ns", "test-hpa")

        hpa_manager.autoscaling_v1.delete_namespaced_horizontal_pod_autoscaler.assert_called_once()

