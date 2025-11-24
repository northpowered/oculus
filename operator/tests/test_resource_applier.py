"""
Unit tests for ResourceApplier.
"""

import pytest
from unittest.mock import MagicMock
from kubernetes import client
from kubernetes.client.rest import ApiException

from oculus_operator.resource_applier import ResourceApplier


@pytest.mark.unit
class TestResourceApplier:
    """Tests for ResourceApplier."""

    @pytest.fixture
    def resource_applier(self, mock_k8s_core_v1, mock_k8s_apps_v1):
        """Create ResourceApplier instance with mocked APIs."""
        mock_rbac_v1 = MagicMock()
        mock_networking_v1 = MagicMock()
        return ResourceApplier(
            mock_k8s_core_v1,
            mock_k8s_apps_v1,
            mock_rbac_v1,
            mock_networking_v1,
        )

    def test_apply_deployment_create(self, resource_applier):
        """Test applying a new Deployment."""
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

        # Mock 404 for read (doesn't exist)
        resource_applier.apps_v1.read_namespaced_deployment.side_effect = (
            ApiException(status=404)
        )
        resource_applier.apps_v1.create_namespaced_deployment.return_value = deployment

        result = resource_applier.apply(deployment)

        assert result is True
        resource_applier.apps_v1.create_namespaced_deployment.assert_called_once()

    def test_apply_deployment_update(self, resource_applier):
        """Test updating an existing Deployment."""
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

        # Mock existing deployment
        existing = MagicMock()
        resource_applier.apps_v1.read_namespaced_deployment.return_value = existing
        resource_applier.apps_v1.patch_namespaced_deployment.return_value = deployment

        result = resource_applier.apply(deployment)

        assert result is True
        resource_applier.apps_v1.patch_namespaced_deployment.assert_called_once()

    def test_apply_service_create(self, resource_applier):
        """Test applying a new Service."""
        service = client.V1Service(
            metadata=client.V1ObjectMeta(name="test-service", namespace="test-ns"),
            spec=client.V1ServiceSpec(
                selector={"app": "test"},
                ports=[client.V1ServicePort(port=8080, target_port=8080)],
            ),
        )

        resource_applier.core_v1.read_namespaced_service.side_effect = (
            ApiException(status=404)
        )
        resource_applier.core_v1.create_namespaced_service.return_value = service

        result = resource_applier.apply(service)

        assert result is True
        resource_applier.core_v1.create_namespaced_service.assert_called_once()

    def test_apply_configmap_create(self, resource_applier):
        """Test applying a new ConfigMap."""
        configmap = client.V1ConfigMap(
            metadata=client.V1ObjectMeta(name="test-config", namespace="test-ns"),
            data={"key": "value"},
        )

        resource_applier.core_v1.read_namespaced_config_map.side_effect = (
            ApiException(status=404)
        )
        resource_applier.core_v1.create_namespaced_config_map.return_value = configmap

        result = resource_applier.apply(configmap)

        assert result is True
        resource_applier.core_v1.create_namespaced_config_map.assert_called_once()

    def test_apply_statefulset_create(self, resource_applier):
        """Test applying a new StatefulSet."""
        statefulset = client.V1StatefulSet(
            metadata=client.V1ObjectMeta(name="test-statefulset", namespace="test-ns"),
            spec=client.V1StatefulSetSpec(
                replicas=3,
                selector=client.V1LabelSelector(match_labels={"app": "test"}),
                template=client.V1PodTemplateSpec(
                    metadata=client.V1ObjectMeta(labels={"app": "test"}),
                    spec=client.V1PodSpec(containers=[]),
                ),
            ),
        )

        resource_applier.apps_v1.read_namespaced_stateful_set.side_effect = (
            ApiException(status=404)
        )
        resource_applier.apps_v1.create_namespaced_stateful_set.return_value = (
            statefulset
        )

        result = resource_applier.apply(statefulset)

        assert result is True
        resource_applier.apps_v1.create_namespaced_stateful_set.assert_called_once()

    def test_apply_serviceaccount_create(self, resource_applier):
        """Test applying a new ServiceAccount."""
        serviceaccount = client.V1ServiceAccount(
            metadata=client.V1ObjectMeta(name="test-sa", namespace="test-ns"),
        )

        resource_applier.core_v1.read_namespaced_service_account.side_effect = (
            ApiException(status=404)
        )
        resource_applier.core_v1.create_namespaced_service_account.return_value = (
            serviceaccount
        )

        result = resource_applier.apply(serviceaccount)

        assert result is True
        resource_applier.core_v1.create_namespaced_service_account.assert_called_once()

    def test_apply_role_create(self, resource_applier):
        """Test applying a new Role."""
        role = client.V1Role(
            metadata=client.V1ObjectMeta(name="test-role", namespace="test-ns"),
            rules=[],
        )

        resource_applier.rbac_v1.read_namespaced_role.side_effect = (
            ApiException(status=404)
        )
        resource_applier.rbac_v1.create_namespaced_role.return_value = role

        result = resource_applier.apply(role)

        assert result is True
        resource_applier.rbac_v1.create_namespaced_role.assert_called_once()

    def test_apply_rolebinding_create(self, resource_applier):
        """Test applying a new RoleBinding."""
        rolebinding = client.V1RoleBinding(
            metadata=client.V1ObjectMeta(name="test-rb", namespace="test-ns"),
            role_ref=client.V1RoleRef(api_group="rbac.authorization.k8s.io", kind="Role", name="test-role"),
            subjects=[],
        )

        resource_applier.rbac_v1.read_namespaced_role_binding.side_effect = (
            ApiException(status=404)
        )
        resource_applier.rbac_v1.create_namespaced_role_binding.return_value = (
            rolebinding
        )

        result = resource_applier.apply(rolebinding)

        assert result is True
        resource_applier.rbac_v1.create_namespaced_role_binding.assert_called_once()

    def test_apply_unsupported_resource(self, resource_applier):
        """Test applying an unsupported resource type."""
        unsupported = MagicMock()
        unsupported.__class__.__name__ = "UnsupportedResource"

        result = resource_applier.apply(unsupported)

        assert result is False

    def test_apply_all_success(self, resource_applier):
        """Test applying multiple resources."""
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

        service = client.V1Service(
            metadata=client.V1ObjectMeta(name="test-service", namespace="test-ns"),
            spec=client.V1ServiceSpec(
                selector={"app": "test"},
                ports=[client.V1ServicePort(port=8080, target_port=8080)],
            ),
        )

        # Mock successful applies
        resource_applier.apps_v1.read_namespaced_deployment.side_effect = (
            ApiException(status=404)
        )
        resource_applier.apps_v1.create_namespaced_deployment.return_value = deployment
        resource_applier.core_v1.read_namespaced_service.side_effect = (
            ApiException(status=404)
        )
        resource_applier.core_v1.create_namespaced_service.return_value = service

        results = resource_applier.apply_all([deployment, service])

        assert len(results) == 2
        assert results["test-ns/test-deployment"] is True
        assert results["test-ns/test-service"] is True

    def test_apply_all_partial_failure(self, resource_applier):
        """Test applying multiple resources with some failures."""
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

        service = client.V1Service(
            metadata=client.V1ObjectMeta(name="test-service", namespace="test-ns"),
            spec=client.V1ServiceSpec(
                selector={"app": "test"},
                ports=[client.V1ServicePort(port=8080, target_port=8080)],
            ),
        )

        # Mock one success, one failure
        resource_applier.apps_v1.read_namespaced_deployment.side_effect = (
            ApiException(status=404)
        )
        resource_applier.apps_v1.create_namespaced_deployment.return_value = deployment
        resource_applier.core_v1.read_namespaced_service.side_effect = Exception(
            "Error"
        )

        results = resource_applier.apply_all([deployment, service])

        assert len(results) == 2
        assert results["test-ns/test-deployment"] is True
        assert results["test-ns/test-service"] is False

