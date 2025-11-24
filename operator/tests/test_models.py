"""
Unit tests for Pydantic models.
"""

import pytest
from pydantic import ValidationError

from oculus_operator.models import (
    S3StorageConfig,
    ComponentConfig,
    OculusSpec,
    OculusStatus,
    TenantSpec,
    TenantStatus,
)


@pytest.mark.unit
class TestS3StorageConfig:
    """Tests for S3StorageConfig model."""

    def test_valid_config(self):
        """Test valid S3 storage configuration."""
        config = S3StorageConfig(
            endpoint="s3.amazonaws.com",
        )
        assert config.endpoint == "s3.amazonaws.com"
        assert config.region == "us-east-1"  # default
        assert config.force_path_style is False  # default

    def test_valid_config_with_aliases(self):
        """Test that camelCase aliases work."""
        config = S3StorageConfig(
            endpoint="s3.amazonaws.com",
            accessKeyId="key",
            secretAccessKey="secret",
            forcePathStyle=True,
        )
        assert config.access_key_id == "key"
        assert config.secret_access_key == "secret"
        assert config.force_path_style is True

    def test_missing_required_fields(self):
        """Test that missing required fields raise ValidationError."""
        with pytest.raises(ValidationError):
            # Missing endpoint (required field)
            S3StorageConfig()


@pytest.mark.unit
class TestOculusSpec:
    """Tests for OculusSpec model."""

    def test_valid_spec(self, sample_oculus_platform_spec):
        """Test valid OculusPlatform spec."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        assert spec.namespace == "oculus"
        assert spec.storage.s3.endpoint == "s3.amazonaws.com"
        # Buckets are now component-specific, not at the top level
        assert spec.mimir.enabled is True
        assert spec.mimir.replicas == 3

    def test_default_values(self):
        """Test that default values are applied correctly."""
        spec = OculusSpec(
            storage={
                "s3": {
                    "endpoint": "s3.amazonaws.com",
                }
            }
        )
        assert spec.namespace == "oculus"  # default
        assert spec.multitenancy.enabled is True  # default
        assert spec.mimir.replicas == 3  # default
        assert spec.grafana.replicas == 2  # default

    def test_namespace_validation(self):
        """Test namespace validation."""
        # Valid namespace
        spec = OculusSpec(
            namespace="valid-namespace",
            storage={"s3": {"endpoint": "s3.amazonaws.com"}},
        )
        assert spec.namespace == "valid-namespace"

        # Invalid namespace (too long)
        with pytest.raises(ValidationError):
            OculusSpec(
                namespace="a" * 64,  # 64 characters, max is 63
                storage={"s3": {"endpoint": "s3.amazonaws.com"}},
            )

    def test_camelcase_serialization(self, sample_oculus_platform_spec):
        """Test serialization to camelCase."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        crd_dict = spec.to_crd_dict()

        # Check that keys are in camelCase
        assert "accessKeyId" in crd_dict["storage"]["s3"]
        assert "secretAccessKey" in crd_dict["storage"]["s3"]
        assert "forcePathStyle" in crd_dict["storage"]["s3"]
        assert "tenantHeader" in crd_dict["multitenancy"]
        assert "defaultTenant" in crd_dict["multitenancy"]
        assert "authEnabled" in crd_dict["multitenancy"]


@pytest.mark.unit
class TestTenantSpec:
    """Tests for TenantSpec model."""

    def test_valid_spec(self, sample_tenant_spec):
        """Test valid Tenant spec."""
        spec = TenantSpec.model_validate(sample_tenant_spec)
        assert spec.tenant_id == "test-tenant"
        assert spec.description == "Test tenant"
        assert spec.limits["ingestionRate"] == 50000

    def test_tenant_id_validation(self):
        """Test tenant ID validation."""
        # Valid tenant ID
        spec = TenantSpec(tenantId="valid-tenant-123")
        assert spec.tenant_id == "valid-tenant-123"

        # Invalid tenant ID (too long)
        with pytest.raises(ValidationError):
            TenantSpec(tenantId="a" * 64)

        # Invalid tenant ID (invalid characters)
        with pytest.raises(ValidationError):
            TenantSpec(tenantId="invalid@tenant")

    def test_camelcase_serialization(self, sample_tenant_spec):
        """Test serialization to camelCase."""
        spec = TenantSpec.model_validate(sample_tenant_spec)
        crd_dict = spec.to_crd_dict()

        # Check that keys are in camelCase
        assert "tenantId" in crd_dict
        assert "tenant_id" not in crd_dict


@pytest.mark.unit
class TestOculusStatus:
    """Tests for OculusStatus model."""

    def test_valid_status(self, sample_oculus_status):
        """Test valid OculusPlatform status."""
        status = OculusStatus.model_validate(sample_oculus_status)
        assert status.phase == "Ready"
        assert status.components["mimir"] == "Ready"
        assert status.observed_generation == 1

    def test_camelcase_serialization(self, sample_oculus_status):
        """Test serialization to camelCase."""
        status = OculusStatus.model_validate(sample_oculus_status)
        crd_dict = status.to_crd_dict()

        assert "observedGeneration" in crd_dict
        assert "observed_generation" not in crd_dict


@pytest.mark.unit
class TestTenantStatus:
    """Tests for TenantStatus model."""

    def test_valid_status(self, sample_tenant_status):
        """Test valid Tenant status."""
        status = TenantStatus.model_validate(sample_tenant_status)
        assert status.phase == "Active"
        assert status.created_at == "2024-01-01T00:00:00Z"
        assert status.observed_generation == 1

    def test_camelcase_serialization(self, sample_tenant_status):
        """Test serialization to camelCase."""
        status = TenantStatus.model_validate(sample_tenant_status)
        crd_dict = status.to_crd_dict()

        assert "createdAt" in crd_dict
        assert "lastUpdated" in crd_dict
        assert "observedGeneration" in crd_dict
        assert "created_at" not in crd_dict
        assert "last_updated" not in crd_dict
        assert "observed_generation" not in crd_dict


@pytest.mark.unit
class TestComponentConfig:
    """Tests for ComponentConfig model."""

    def test_valid_config(self):
        """Test valid component configuration."""
        config = ComponentConfig(enabled=True, replicas=5)
        assert config.enabled is True
        assert config.replicas == 5

    def test_replica_validation(self):
        """Test replica count validation."""
        # Valid replicas
        config = ComponentConfig(replicas=1)
        assert config.replicas == 1

        config = ComponentConfig(replicas=10)
        assert config.replicas == 10

        # Invalid replicas (too low)
        with pytest.raises(ValidationError):
            ComponentConfig(replicas=0)

        # Invalid replicas (too high)
        with pytest.raises(ValidationError):
            ComponentConfig(replicas=11)

