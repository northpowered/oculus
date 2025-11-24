"""
Unit tests for serialization utilities.
"""

import pytest
from oculus_operator.serialization import from_crd_dict, to_crd_dict
from oculus_operator.models import OculusSpec, TenantSpec, OculusStatus, TenantStatus


@pytest.mark.unit
class TestSerialization:
    """Tests for CRD serialization utilities."""

    def test_from_crd_dict_oculus_spec(self, sample_oculus_platform_spec):
        """Test deserializing OculusPlatform spec from CRD format."""
        spec = from_crd_dict(OculusSpec, sample_oculus_platform_spec)

        # Verify camelCase fields are correctly mapped to snake_case
        assert spec.storage.s3.access_key_id == "test-key"
        assert spec.storage.s3.secret_access_key == "test-secret"
        assert spec.multitenancy.tenant_header == "X-Scope-OrgID"
        assert spec.multitenancy.default_tenant == "default"

    def test_to_crd_dict_oculus_spec(self, sample_oculus_platform_spec):
        """Test serializing OculusPlatform spec to CRD format."""
        spec = from_crd_dict(OculusSpec, sample_oculus_platform_spec)
        crd_dict = to_crd_dict(spec)

        # Verify snake_case fields are converted to camelCase
        assert "accessKeyId" in crd_dict["storage"]["s3"]
        assert "secretAccessKey" in crd_dict["storage"]["s3"]
        assert "tenantHeader" in crd_dict["multitenancy"]
        assert "defaultTenant" in crd_dict["multitenancy"]

    def test_from_crd_dict_tenant_spec(self, sample_tenant_spec):
        """Test deserializing Tenant spec from CRD format."""
        spec = from_crd_dict(TenantSpec, sample_tenant_spec)

        assert spec.tenant_id == "test-tenant"
        assert spec.description == "Test tenant"
        assert spec.limits["ingestionRate"] == 50000

    def test_to_crd_dict_tenant_spec(self, sample_tenant_spec):
        """Test serializing Tenant spec to CRD format."""
        spec = from_crd_dict(TenantSpec, sample_tenant_spec)
        crd_dict = to_crd_dict(spec)

        assert "tenantId" in crd_dict
        assert "tenant_id" not in crd_dict

    def test_round_trip_oculus_spec(self, sample_oculus_platform_spec):
        """Test round-trip serialization for OculusPlatform spec."""
        # Deserialize from CRD format
        spec = from_crd_dict(OculusSpec, sample_oculus_platform_spec)

        # Serialize back to CRD format
        crd_dict = to_crd_dict(spec)

        # Verify key fields are preserved
        assert crd_dict["storage"]["s3"]["endpoint"] == sample_oculus_platform_spec["storage"]["s3"]["endpoint"]
        assert crd_dict["namespace"] == sample_oculus_platform_spec["namespace"]

    def test_round_trip_tenant_spec(self, sample_tenant_spec):
        """Test round-trip serialization for Tenant spec."""
        # Deserialize from CRD format
        spec = from_crd_dict(TenantSpec, sample_tenant_spec)

        # Serialize back to CRD format
        crd_dict = to_crd_dict(spec)

        # Verify key fields are preserved
        assert crd_dict["tenantId"] == sample_tenant_spec["tenantId"]
        assert crd_dict["description"] == sample_tenant_spec["description"]

    def test_exclude_none(self):
        """Test that None values are excluded when exclude_none=True."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "s3.amazonaws.com"}},
        )
        # minio is None by default
        crd_dict = to_crd_dict(spec, exclude_none=True)
        assert "minio" not in crd_dict

        # Include None values
        crd_dict_with_none = to_crd_dict(spec, exclude_none=False)
        assert "minio" in crd_dict_with_none
        assert crd_dict_with_none["minio"] is None

    def test_status_serialization(self, sample_oculus_status, sample_tenant_status):
        """Test status serialization."""
        oculus_status = from_crd_dict(OculusStatus, sample_oculus_status)
        oculus_crd = to_crd_dict(oculus_status)
        assert "observedGeneration" in oculus_crd

        tenant_status = from_crd_dict(TenantStatus, sample_tenant_status)
        tenant_crd = to_crd_dict(tenant_status)
        assert "createdAt" in tenant_crd
        assert "lastUpdated" in tenant_crd
        assert "observedGeneration" in tenant_crd

