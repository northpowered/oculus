"""Shared fixtures for renderer tests."""

import pytest
from oculus_operator.models import OculusSpec


@pytest.fixture
def test_namespace() -> str:
    """Test namespace for renderers."""
    return "oculus-test"


@pytest.fixture
def test_spec() -> OculusSpec:
    """Full test OculusSpec for renderers."""
    return OculusSpec.model_validate({
        "namespace": "oculus-test",
        "multitenancy": {
            "enabled": True,
            "tenantHeader": "X-Scope-OrgID",
            "defaultTenant": "default",
            "authEnabled": True,
        },
        "storage": {
            "backend": "s3",
            "s3": {
                "endpoint": "http://minio:9000",
                "region": "us-east-1",
                "forcePathStyle": True,
                "components": {
                    "mimir": {"bucket": "mimir-data"},
                    "loki": {"bucket": "loki-data"},
                    "tempo": {"bucket": "tempo-data"},
                }
            }
        },
        "mimir": {"enabled": True, "replicas": 3, "version": "2.15.0"},
        "loki": {"enabled": True, "replicas": 3, "version": "2.9.0"},
        "tempo": {"enabled": True, "replicas": 3, "version": "2.3.0"},
        "grafana": {
            "enabled": True,
            "replicas": 2,
            "version": "10.2.0",
            "ingress": {
                "enabled": True,
                "host": "grafana.example.com",
            }
        }
    })


@pytest.fixture
def minimal_test_spec() -> OculusSpec:
    """Minimal test OculusSpec for renderers."""
    return OculusSpec.model_validate({
        "storage": {
            "s3": {
                "endpoint": "http://minio:9000",
            }
        }
    })

