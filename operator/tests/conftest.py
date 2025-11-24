"""
Pytest fixtures and configuration for operator tests.
"""

import pytest
from typing import Dict, Any
from unittest.mock import MagicMock, Mock
from kubernetes.client.rest import ApiException


@pytest.fixture
def sample_oculus_platform_spec() -> Dict[str, Any]:
    """Sample OculusPlatform spec in Kubernetes format (camelCase)."""
    return {
        "namespace": "oculus",
        "multitenancy": {
            "enabled": True,
            "tenantHeader": "X-Scope-OrgID",
            "defaultTenant": "default",
            "authEnabled": True,
        },
        "storage": {
            "backend": "s3",
            "s3": {
                "endpoint": "s3.amazonaws.com",
                "region": "us-east-1",
                "accessKeyId": "test-key",
                "secretAccessKey": "test-secret",
                "forcePathStyle": False,
            },
        },
        "mimir": {
            "enabled": True,
            "replicas": 3,
        },
        "loki": {
            "enabled": True,
            "replicas": 3,
        },
        "tempo": {
            "enabled": True,
            "replicas": 3,
        },
        "grafana": {
            "enabled": True,
            "replicas": 2,
        },
    }


@pytest.fixture
def sample_tenant_spec() -> Dict[str, Any]:
    """Sample Tenant spec in Kubernetes format (camelCase)."""
    return {
        "tenantId": "test-tenant",
        "description": "Test tenant",
        "limits": {
            "ingestionRate": 50000,
            "maxSeries": 200000,
        },
        "labels": {
            "environment": "test",
        },
        "annotations": {
            "description": "Test tenant annotation",
        },
    }


@pytest.fixture
def sample_oculus_status() -> Dict[str, Any]:
    """Sample OculusPlatform status in Kubernetes format."""
    return {
        "phase": "Ready",
        "components": {
            "mimir": "Ready",
            "loki": "Ready",
            "tempo": "Ready",
            "grafana": "Ready",
        },
        "message": "Platform is ready",
        "observedGeneration": 1,
    }


@pytest.fixture
def sample_tenant_status() -> Dict[str, Any]:
    """Sample Tenant status in Kubernetes format."""
    return {
        "phase": "Active",
        "createdAt": "2024-01-01T00:00:00Z",
        "lastUpdated": "2024-01-01T00:00:00Z",
        "message": "Tenant is active",
        "observedGeneration": 1,
    }


@pytest.fixture
def mock_k8s_api_exception_404():
    """Mock ApiException for 404 Not Found."""
    exc = ApiException(status=404)
    exc.reason = "Not Found"
    exc.body = '{"kind": "Status", "reason": "NotFound"}'
    return exc


@pytest.fixture
def mock_k8s_api_exception_500():
    """Mock ApiException for 500 Internal Server Error."""
    exc = ApiException(status=500)
    exc.reason = "Internal Server Error"
    exc.body = '{"kind": "Status", "reason": "InternalError"}'
    return exc


@pytest.fixture
def mock_k8s_core_v1():
    """Mock Kubernetes CoreV1Api."""
    mock = MagicMock()
    return mock


@pytest.fixture
def mock_k8s_apps_v1():
    """Mock Kubernetes AppsV1Api."""
    mock = MagicMock()
    return mock


@pytest.fixture
def mock_k8s_custom_objects_api():
    """Mock Kubernetes CustomObjectsApi."""
    mock = MagicMock()
    return mock


@pytest.fixture
def mock_namespace():
    """Mock Kubernetes Namespace object."""
    namespace = MagicMock()
    namespace.metadata.name = "oculus"
    namespace.metadata.creation_timestamp = None
    return namespace


@pytest.fixture
def mock_deployment():
    """Mock Kubernetes Deployment object."""
    deployment = MagicMock()
    deployment.metadata.name = "grafana"
    deployment.spec.replicas = 2
    deployment.status.ready_replicas = 2
    return deployment


@pytest.fixture
def mock_statefulset():
    """Mock Kubernetes StatefulSet object."""
    statefulset = MagicMock()
    statefulset.metadata.name = "mimir"
    statefulset.spec.replicas = 3
    statefulset.status.ready_replicas = 3
    return statefulset


@pytest.fixture
def mock_configmap():
    """Mock Kubernetes ConfigMap object."""
    configmap = MagicMock()
    configmap.metadata.name = "tenant-test-tenant-config"
    configmap.metadata.creation_timestamp = Mock()
    configmap.metadata.creation_timestamp.isoformat.return_value = "2024-01-01T00:00:00Z"
    configmap.metadata.managed_fields = []
    configmap.data = {
        "tenant_id": "test-tenant",
        "description": "Test tenant",
    }
    return configmap

