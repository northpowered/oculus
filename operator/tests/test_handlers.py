"""
Unit tests for Kopf handlers.
"""

import pytest
import kopf
from unittest.mock import MagicMock, patch
from oculus_operator.handlers import (
    validate_oculus_platform,
    validate_tenant,
    oculus_platform_handler,
    tenant_handler,
)


@pytest.mark.unit
@pytest.mark.webhook
class TestWebhookValidation:
    """Tests for webhook validation handlers."""

    def test_validate_oculus_platform_valid(self, sample_oculus_platform_spec):
        """Test validation of valid OculusPlatform spec."""
        # Should not raise any exception
        validate_oculus_platform(
            spec=sample_oculus_platform_spec,
            name="test-platform",
            namespace="default",
        )

    def test_validate_oculus_platform_missing_endpoint(self):
        """Test validation fails when endpoint is missing."""
        spec = {
            "namespace": "oculus",
            "storage": {
                "s3": {
                    "bucketName": "test-bucket",
                }
            },
        }

        with pytest.raises(kopf.AdmissionError) as exc_info:
            validate_oculus_platform(spec=spec, name="test", namespace="default")

        # Pydantic validation error message
        assert "endpoint" in str(exc_info.value) and "required" in str(exc_info.value)

    def test_validate_oculus_platform_missing_bucket_name(self):
        """Test validation passes when bucketName is missing (buckets are component-specific)."""
        spec = {
            "namespace": "oculus",
            "storage": {
                "s3": {
                    "endpoint": "s3.amazonaws.com",
                }
            },
        }

        # Should not raise an exception - bucketName is not required at the top level
        # Buckets are configured per-component
        validate_oculus_platform(spec=spec, name="test", namespace="default")

    def test_validate_oculus_platform_no_components_enabled(self):
        """Test validation fails when no components are enabled."""
        spec = {
            "namespace": "oculus",
            "storage": {
                "s3": {
                    "endpoint": "s3.amazonaws.com",
                    "bucketName": "test-bucket",
                }
            },
            "mimir": {"enabled": False},
            "loki": {"enabled": False},
            "tempo": {"enabled": False},
            "grafana": {"enabled": False},
        }

        with pytest.raises(kopf.AdmissionError) as exc_info:
            validate_oculus_platform(spec=spec, name="test", namespace="default")

        assert "At least one component" in str(exc_info.value)

    def test_validate_tenant_valid(self, sample_tenant_spec):
        """Test validation of valid Tenant spec."""
        # Should not raise any exception
        validate_tenant(
            spec=sample_tenant_spec,
            name="test-tenant",
            namespace="default",
        )

    def test_validate_tenant_missing_tenant_id(self):
        """Test validation fails when tenantId is missing."""
        spec = {
            "description": "Test tenant",
        }

        with pytest.raises(kopf.AdmissionError) as exc_info:
            validate_tenant(spec=spec, name="test", namespace="default")

        # Pydantic validation error message
        assert "tenantId" in str(exc_info.value) and "required" in str(exc_info.value)

    def test_validate_tenant_reserved_id(self):
        """Test validation fails for reserved tenant IDs."""
        reserved_ids = ["default", "system", "admin", "kube-system"]

        for reserved_id in reserved_ids:
            spec = {"tenantId": reserved_id}

            with pytest.raises(kopf.AdmissionError) as exc_info:
                validate_tenant(spec=spec, name="test", namespace="default")

            assert "reserved" in str(exc_info.value).lower()


@pytest.mark.unit
class TestOculusPlatformHandler:
    """Tests for OculusPlatform handler."""

    @patch("oculus_operator.handlers.oculus_manager")
    def test_oculus_platform_handler_success(
        self, mock_manager, sample_oculus_platform_spec
    ):
        """Test successful OculusPlatform creation."""
        # Mock manager methods
        mock_manager.deploy_namespace.return_value = True
        mock_manager.deploy_secrets.return_value = True
        mock_manager.get_overall_status.return_value = MagicMock(
            phase="Ready",
            components={"mimir": "Ready"},
            message="Platform ready",
            observed_generation=0,
        )

        from oculus_operator.models import OculusStatus
        mock_status = OculusStatus(
            phase="Ready",
            components={"mimir": "Ready"},
            message="Platform ready",
            observed_generation=1
        )
        mock_manager.get_overall_status.return_value = mock_status

        result = oculus_platform_handler(
            spec=sample_oculus_platform_spec,
            name="test-platform",
            namespace="default",
            body={"metadata": {"generation": 1}},
        )

        # Verify manager methods were called
        mock_manager.deploy_namespace.assert_called_once_with("oculus")
        mock_manager.deploy_secrets.assert_called_once()

        # Verify result is in camelCase format
        assert "phase" in result
        assert "components" in result
        assert "observedGeneration" in result

    @patch("oculus_operator.handlers.oculus_manager")
    def test_oculus_platform_handler_namespace_failure(
        self, mock_manager, sample_oculus_platform_spec
    ):
        """Test handler raises error when namespace creation fails."""
        mock_manager.deploy_namespace.return_value = False

        with pytest.raises(kopf.PermanentError) as exc_info:
            oculus_platform_handler(
                spec=sample_oculus_platform_spec,
                name="test-platform",
                namespace="default",
            )

        assert "Failed to create namespace" in str(exc_info.value)


@pytest.mark.unit
class TestTenantHandler:
    """Tests for Tenant handler."""

    @patch("oculus_operator.handlers.tenant_manager")
    def test_tenant_handler_success(self, mock_manager, sample_tenant_spec):
        """Test successful Tenant creation."""
        # Mock manager methods
        mock_manager.create_tenant_configmap.return_value = True
        mock_manager.get_tenant_status.return_value = MagicMock(
            phase="Active",
            created_at="2024-01-01T00:00:00Z",
            last_updated=None,
            message="Tenant active",
            observed_generation=0,
        )

        from oculus_operator.models import TenantStatus
        mock_status = TenantStatus(
            phase="Active",
            created_at="2024-01-01T00:00:00Z",
            last_updated="2024-01-01T00:00:00Z",
            message="Tenant active",
            observed_generation=1
        )
        mock_manager.get_tenant_status.return_value = mock_status

        result = tenant_handler(
            spec=sample_tenant_spec,
            name="test-tenant",
            namespace="default",
            body={"metadata": {"generation": 1}},
        )

        # Verify manager methods were called
        mock_manager.create_tenant_configmap.assert_called_once()
        mock_manager.get_tenant_status.assert_called_once_with("default", "test-tenant")

        # Verify result is in camelCase format
        assert "phase" in result
        assert "createdAt" in result
        assert "lastUpdated" in result
        assert "observedGeneration" in result

    @patch("oculus_operator.handlers.tenant_manager")
    def test_tenant_handler_configmap_failure(self, mock_manager, sample_tenant_spec):
        """Test handler raises error when ConfigMap creation fails."""
        mock_manager.create_tenant_configmap.return_value = False

        with pytest.raises(kopf.PermanentError) as exc_info:
            tenant_handler(
                spec=sample_tenant_spec,
                name="test-tenant",
                namespace="default",
            )

        assert "Failed to create tenant ConfigMap" in str(exc_info.value)

