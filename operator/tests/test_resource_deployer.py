"""
Unit tests for ResourceDeployer.
"""

import pytest
from unittest.mock import MagicMock
from kubernetes.client.rest import ApiException

from oculus_operator.resource_deployer import ResourceDeployer


@pytest.mark.unit
class TestResourceDeployer:
    """Tests for ResourceDeployer."""

    @pytest.fixture
    def deployer(self, mock_k8s_core_v1, mock_k8s_apps_v1):
        """Create ResourceDeployer instance."""
        return ResourceDeployer(mock_k8s_core_v1, mock_k8s_apps_v1)

    def test_deploy_configmap_create(self, deployer):
        """Test creating a new ConfigMap."""
        deployer.core_v1.read_namespaced_config_map.side_effect = (
            ApiException(status=404)
        )
        deployer.core_v1.create_namespaced_config_map.return_value = None

        result = deployer.deploy_configmap(
            namespace="test-ns",
            name="test-config",
            data={"key": "value"},
            labels={"app": "test"},
        )

        assert result is True
        deployer.core_v1.create_namespaced_config_map.assert_called_once()

    def test_deploy_configmap_update(self, deployer):
        """Test updating an existing ConfigMap."""
        existing = MagicMock()
        existing.data = {"old": "data"}
        deployer.core_v1.read_namespaced_config_map.return_value = existing
        deployer.core_v1.patch_namespaced_config_map.return_value = None

        result = deployer.deploy_configmap(
            namespace="test-ns",
            name="test-config",
            data={"key": "value"},
        )

        assert result is True
        deployer.core_v1.patch_namespaced_config_map.assert_called_once()
        assert existing.data == {"key": "value"}

    def test_deploy_service_create(self, deployer):
        """Test creating a new Service."""
        deployer.core_v1.read_namespaced_service.side_effect = ApiException(status=404)
        deployer.core_v1.create_namespaced_service.return_value = None

        result = deployer.deploy_service(
            namespace="test-ns",
            name="test-service",
            selector={"app": "test"},
            ports=[],
        )

        assert result is True
        deployer.core_v1.create_namespaced_service.assert_called_once()

    def test_deploy_service_update(self, deployer):
        """Test updating an existing Service."""
        existing = MagicMock()
        deployer.core_v1.read_namespaced_service.return_value = existing
        deployer.core_v1.patch_namespaced_service.return_value = None

        result = deployer.deploy_service(
            namespace="test-ns",
            name="test-service",
            selector={"app": "test"},
            ports=[],
        )

        assert result is True
        deployer.core_v1.patch_namespaced_service.assert_called_once()

    def test_deploy_deployment_create(self, deployer):
        """Test creating a new Deployment."""
        from kubernetes import client
        
        deployer.apps_v1.read_namespaced_deployment.side_effect = (
            ApiException(status=404)
        )
        deployer.apps_v1.create_namespaced_deployment.return_value = None

        # Create a proper V1Deployment object
        deployment = client.V1Deployment(
            metadata=client.V1ObjectMeta(name="test-deployment", namespace="test-ns"),
            spec=client.V1DeploymentSpec(
                replicas=3,
                selector=client.V1LabelSelector(match_labels={"app": "test"}),
                template=client.V1PodTemplateSpec(
                    metadata=client.V1ObjectMeta(labels={"app": "test"}),
                    spec=client.V1PodSpec(containers=[]),
                ),
            ),
        )
        
        # Convert to dict for the method
        spec = {
            "metadata": {"name": "test-deployment", "namespace": "test-ns"},
            "spec": {
                "replicas": 3,
                "selector": {"matchLabels": {"app": "test"}},
                "template": {
                    "metadata": {"labels": {"app": "test"}},
                    "spec": {"containers": []},
                },
            },
        }

        result = deployer.deploy_deployment("test-ns", "test-deployment", spec)

        assert result is True
        deployer.apps_v1.create_namespaced_deployment.assert_called_once()

    def test_deploy_statefulset_create(self, deployer):
        """Test creating a new StatefulSet."""
        
        deployer.apps_v1.read_namespaced_stateful_set.side_effect = (
            ApiException(status=404)
        )
        deployer.apps_v1.create_namespaced_stateful_set.return_value = None

        spec = {
            "metadata": {"name": "test-statefulset", "namespace": "test-ns"},
            "spec": {
                "replicas": 3,
                "selector": {"matchLabels": {"app": "test"}},
                "template": {
                    "metadata": {"labels": {"app": "test"}},
                    "spec": {"containers": []},
                },
                "serviceName": "test-service",
            },
        }

        result = deployer.deploy_statefulset("test-ns", "test-statefulset", spec)

        assert result is True
        deployer.apps_v1.create_namespaced_stateful_set.assert_called_once()

