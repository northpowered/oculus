"""Shared fixtures for config tests."""

import pytest
from oculus_operator.models import OculusSpec


@pytest.fixture
def minimal_s3_config() -> dict:
    """Minimal valid S3 configuration."""
    return {
        "endpoint": "http://minio:9000",
        "region": "us-east-1",
    }


@pytest.fixture
def full_s3_config() -> dict:
    """Full S3 configuration with all options."""
    return {
        "endpoint": "http://minio:9000",
        "region": "us-east-1",
        "bucketName": "oculus-data",
        "forcePathStyle": True,
        "accessKeyId": "minioadmin",
        "secretAccessKey": "minioadmin",
        "components": {
            "mimir": {"bucket": "mimir-data"},
            "loki": {"bucket": "loki-data"},
            "tempo": {"bucket": "tempo-data"},
        }
    }


@pytest.fixture
def minimal_oculus_spec(minimal_s3_config) -> dict:
    """Minimal valid OculusSpec as dict."""
    return {
        "storage": {
            "backend": "s3",
            "s3": minimal_s3_config,
        }
    }


@pytest.fixture
def full_oculus_spec(full_s3_config) -> dict:
    """Full OculusSpec with all options as dict."""
    return {
        "namespace": "oculus",
        "useDynamicGeneration": True,
        "multitenancy": {
            "enabled": True,
            "tenantHeader": "X-Scope-OrgID",
            "defaultTenant": "default",
            "authEnabled": True,
        },
        "storage": {
            "backend": "s3",
            "s3": full_s3_config,
        },
        "mimir": {
            "enabled": True,
            "replicas": 3,
            "version": "2.15.0",
        },
        "loki": {
            "enabled": True,
            "replicas": 3,
            "version": "2.9.0",
        },
        "tempo": {
            "enabled": True,
            "replicas": 3,
            "version": "2.3.0",
        },
        "grafana": {
            "enabled": True,
            "replicas": 2,
            "version": "10.2.0",
            "ingress": {
                "enabled": True,
                "host": "grafana.example.com",
            }
        },
        "gateway": {
            "enabled": True,
            "replicas": 3,
        }
    }


@pytest.fixture
def oculus_spec_model(full_oculus_spec) -> OculusSpec:
    """Parsed OculusSpec model."""
    return OculusSpec.model_validate(full_oculus_spec)

