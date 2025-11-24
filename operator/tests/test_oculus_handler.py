"""
Unit tests for OculusDeploymentManager.
"""

import pytest
from unittest.mock import patch, Mock

from oculus_operator.oculus_handler import OculusDeploymentManager
from oculus_operator.models import OculusSpec


@pytest.mark.unit
class TestOculusDeploymentManager:
    """Tests for OculusDeploymentManager."""

    @patch("oculus_operator.oculus_handler.config")
    @patch("oculus_operator.oculus_handler.client")
    def test_init(self, mock_client, mock_config):
        """Test manager initialization."""
        mock_config.load_incluster_config.side_effect = Exception()
        mock_config.load_kube_config.return_value = None

        manager = OculusDeploymentManager()

        assert manager.core_v1 is not None
        assert manager.apps_v1 is not None

    @patch("oculus_operator.oculus_handler.config")
    @patch("oculus_operator.oculus_handler.client")
    def test_deploy_namespace_exists(self, mock_client, mock_config, mock_namespace):
        """Test deploy_namespace when namespace already exists."""
        mock_config.load_incluster_config.side_effect = Exception()
        mock_config.load_kube_config.return_value = None

        manager = OculusDeploymentManager()
        manager.core_v1.read_namespace.return_value = mock_namespace

        result = manager.deploy_namespace("oculus")

        assert result is True
        manager.core_v1.read_namespace.assert_called_once_with(name="oculus")
        manager.core_v1.create_namespace.assert_not_called()

    @patch("oculus_operator.oculus_handler.config")
    @patch("oculus_operator.oculus_handler.client")
    def test_deploy_namespace_create(
        self, mock_client, mock_config, mock_k8s_api_exception_404
    ):
        """Test deploy_namespace when namespace doesn't exist."""
        mock_config.load_incluster_config.side_effect = Exception()
        mock_config.load_kube_config.return_value = None

        manager = OculusDeploymentManager()
        manager.core_v1.read_namespace.side_effect = mock_k8s_api_exception_404
        manager.core_v1.create_namespace.return_value = None

        result = manager.deploy_namespace("oculus")

        assert result is True
        manager.core_v1.create_namespace.assert_called_once()

    @patch("oculus_operator.oculus_handler.config")
    @patch("oculus_operator.oculus_handler.client")
    def test_deploy_secrets_success(
        self, mock_client, mock_config, sample_oculus_platform_spec, mock_k8s_api_exception_404
    ):
        """Test deploy_secrets creates secrets successfully."""
        mock_config.load_incluster_config.side_effect = Exception()
        mock_config.load_kube_config.return_value = None

        manager = OculusDeploymentManager()
        manager.core_v1.read_namespaced_secret.side_effect = mock_k8s_api_exception_404
        manager.core_v1.create_namespaced_secret.return_value = None

        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        result = manager.deploy_secrets("oculus", spec)

        assert result is True
        # Should create secrets for mimir, loki, tempo
        assert manager.core_v1.create_namespaced_secret.call_count == 3

    @patch("oculus_operator.oculus_handler.config")
    @patch("oculus_operator.oculus_handler.client")
    def test_get_component_status_ready(
        self, mock_client, mock_config, mock_statefulset
    ):
        """Test get_component_status returns Ready for StatefulSet."""
        mock_config.load_incluster_config.side_effect = Exception()
        mock_config.load_kube_config.return_value = None

        manager = OculusDeploymentManager()
        manager.apps_v1.read_namespaced_stateful_set.return_value = mock_statefulset

        status = manager.get_component_status("oculus", "mimir")

        assert status == "Ready"

    @patch("oculus_operator.oculus_handler.config")
    @patch("oculus_operator.oculus_handler.client")
    def test_get_component_status_not_deployed(
        self, mock_client, mock_config, mock_k8s_api_exception_404
    ):
        """Test get_component_status returns NotDeployed when component doesn't exist."""
        mock_config.load_incluster_config.side_effect = Exception()
        mock_config.load_kube_config.return_value = None

        manager = OculusDeploymentManager()
        manager.apps_v1.read_namespaced_stateful_set.side_effect = (
            mock_k8s_api_exception_404
        )

        status = manager.get_component_status("oculus", "mimir")

        assert status == "NotDeployed"

    @patch("oculus_operator.oculus_handler.config")
    @patch("oculus_operator.oculus_handler.client")
    def test_get_overall_status_ready(
        self, mock_client, mock_config, sample_oculus_platform_spec
    ):
        """Test get_overall_status returns Ready when all components are ready."""
        mock_config.load_incluster_config.side_effect = Exception()
        mock_config.load_kube_config.return_value = None

        manager = OculusDeploymentManager()
        manager.get_component_status = Mock(return_value="Ready")

        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        status = manager.get_overall_status("oculus", spec)

        assert status.phase == "Ready"
        assert "mimir" in status.components
        assert "loki" in status.components
        assert "tempo" in status.components
        assert "grafana" in status.components

    @patch("oculus_operator.oculus_handler.config")
    @patch("oculus_operator.oculus_handler.client")
    def test_get_overall_status_partially_ready(
        self, mock_client, mock_config, sample_oculus_platform_spec
    ):
        """Test get_overall_status returns PartiallyReady when some components are ready."""
        mock_config.load_incluster_config.side_effect = Exception()
        mock_config.load_kube_config.return_value = None

        manager = OculusDeploymentManager()

        def mock_status(_, component):
            if component == "mimir":
                return "Ready"
            return "NotReady"

        manager.get_component_status = Mock(side_effect=mock_status)

        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        status = manager.get_overall_status("oculus", spec)

        assert status.phase == "PartiallyReady"

