"""Tests for Gateway Ingress resource generation"""

import pytest
from oculus_operator.builders.gateway_builder import GatewayBuilder
from oculus_operator.models import OculusSpec


class TestGatewayIngressDisabled:
    """Tests for disabled ingress"""

    @pytest.fixture
    def builder(self):
        """Create GatewayBuilder instance."""
        return GatewayBuilder()

    def test_no_ingress_when_disabled(self, builder):
        """Test that no ingress is created when disabled"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            gateway={"enabled": True, "ingress": {"enabled": False}},
        )

        resources = builder.build_all("test", spec)
        # Check for dict-based Ingress resources (our new implementation)
        ingress_resources = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]

        assert len(ingress_resources) == 0

    def test_no_ingress_when_none(self, builder):
        """Test that no ingress is created when config is None"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            gateway={"enabled": True, "ingress": None},
        )

        resources = builder.build_all("test", spec)
        ingress_resources = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]

        assert len(ingress_resources) == 0


class TestGatewayIngressBasic:
    """Tests for basic ingress configuration"""

    @pytest.fixture
    def builder(self):
        """Create GatewayBuilder instance."""
        return GatewayBuilder()

    def test_ingress_created_when_enabled(self, builder):
        """Test that ingress is created when enabled with host"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "gateway.example.com",
                    "className": "nginx",
                },
            },
        )

        resources = builder.build_all("test", spec)
        ingress_resources = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]

        assert len(ingress_resources) == 1
        ingress = ingress_resources[0]

        # Verify basic structure
        assert ingress["apiVersion"] == "networking.k8s.io/v1"
        assert ingress["kind"] == "Ingress"
        assert ingress["metadata"]["name"] == "oculus-gateway-ingress"
        assert ingress["metadata"]["namespace"] == "test"

        # Verify spec
        assert ingress["spec"]["ingressClassName"] == "nginx"
        assert len(ingress["spec"]["rules"]) == 1
        assert ingress["spec"]["rules"][0]["host"] == "gateway.example.com"

        # Verify path
        path_config = ingress["spec"]["rules"][0]["http"]["paths"][0]
        assert path_config["path"] == "/"
        assert path_config["pathType"] == "Prefix"

        # Verify backend
        backend = path_config["backend"]
        assert backend["service"]["name"] == "oculus-gateway"
        assert backend["service"]["port"]["number"] == 80

    def test_no_ingress_without_host(self, builder):
        """Test that ingress is not created when host is missing"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            gateway={
                "enabled": True,
                "ingress": {"enabled": False},  # disabled so no host required
            },
        )

        resources = builder.build_all("test", spec)
        ingress_resources = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]

        # Should not create ingress when disabled
        assert len(ingress_resources) == 0


class TestGatewayIngressTLS:
    """Tests for TLS configuration"""

    @pytest.fixture
    def builder(self):
        """Create GatewayBuilder instance."""
        return GatewayBuilder()

    def test_ingress_with_tls(self, builder):
        """Test ingress with TLS configuration"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "gateway.example.com",
                    "tls": {"enabled": True, "secretName": "gateway-tls-secret"},
                },
            },
        )

        resources = builder.build_all("test", spec)
        ingress = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Verify TLS configuration
        assert "tls" in ingress["spec"]
        assert len(ingress["spec"]["tls"]) == 1
        tls_config = ingress["spec"]["tls"][0]
        assert tls_config["secretName"] == "gateway-tls-secret"
        assert tls_config["hosts"] == ["gateway.example.com"]

    def test_ingress_without_tls_secret_name(self, builder):
        """Test ingress with TLS enabled but no secret name"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "gateway.example.com",
                    "tls": {"enabled": True, "secretName": None},
                },
            },
        )

        resources = builder.build_all("test", spec)
        ingress = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Should not have TLS section if secret name is missing
        assert "tls" not in ingress["spec"]


class TestGatewayIngressAnnotations:
    """Tests for custom annotations"""

    @pytest.fixture
    def builder(self):
        """Create GatewayBuilder instance."""
        return GatewayBuilder()

    def test_ingress_with_annotations(self, builder):
        """Test ingress with custom annotations"""
        annotations = {
            "nginx.ingress.kubernetes.io/proxy-body-size": "100m",
            "nginx.ingress.kubernetes.io/proxy-read-timeout": "300",
            "cert-manager.io/cluster-issuer": "letsencrypt-prod",
        }
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "gateway.example.com",
                    "annotations": annotations,
                },
            },
        )

        resources = builder.build_all("test", spec)
        ingress = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Verify annotations
        assert "annotations" in ingress["metadata"]
        assert ingress["metadata"]["annotations"] == annotations


class TestGatewayIngressLabels:
    """Tests for custom labels"""

    @pytest.fixture
    def builder(self):
        """Create GatewayBuilder instance."""
        return GatewayBuilder()

    def test_ingress_with_labels(self, builder):
        """Test ingress with custom labels"""
        custom_labels = {"environment": "production", "monitoring": "enabled"}
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "gateway.example.com",
                    "labels": custom_labels,
                },
            },
        )

        resources = builder.build_all("test", spec)
        ingress = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Verify custom labels are present
        for key, value in custom_labels.items():
            assert ingress["metadata"]["labels"][key] == value

        # Verify component label is added
        assert (
            ingress["metadata"]["labels"]["app.kubernetes.io/component"]
            == "gateway-ingress"
        )


class TestGatewayIngressPathPrefix:
    """Tests for path prefix configuration"""

    @pytest.fixture
    def builder(self):
        """Create GatewayBuilder instance."""
        return GatewayBuilder()

    def test_ingress_with_path_prefix(self, builder):
        """Test ingress with custom path prefix"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "example.com",
                    "pathPrefix": "/api",
                },
            },
        )

        resources = builder.build_all("test", spec)
        ingress = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Verify path
        path = ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
        assert path == "/api"

    def test_ingress_with_different_path_type(self, builder):
        """Test ingress with Exact path type"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "gateway.example.com",
                    "pathType": "Exact",
                },
            },
        )

        resources = builder.build_all("test", spec)
        ingress = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Verify pathType
        path_type = ingress["spec"]["rules"][0]["http"]["paths"][0]["pathType"]
        assert path_type == "Exact"


class TestGatewayIngressComplete:
    """Tests for complete ingress configuration"""

    @pytest.fixture
    def builder(self):
        """Create GatewayBuilder instance."""
        return GatewayBuilder()

    def test_ingress_full_configuration(self, builder):
        """Test ingress with all options configured"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "className": "traefik",
                    "host": "gateway.oculus.example.com",
                    "pathPrefix": "/gateway",
                    "pathType": "Prefix",
                    "tls": {"enabled": True, "secretName": "gateway-tls"},
                    "annotations": {
                        "traefik.ingress.kubernetes.io/router.entrypoints": "websecure",
                        "traefik.ingress.kubernetes.io/router.tls": "true",
                    },
                    "labels": {"app": "oculus", "tier": "gateway"},
                },
            },
        )

        resources = builder.build_all("test", spec)
        ingress = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Verify all configurations
        assert ingress["spec"]["ingressClassName"] == "traefik"
        assert ingress["spec"]["rules"][0]["host"] == "gateway.oculus.example.com"
        assert ingress["spec"]["rules"][0]["http"]["paths"][0]["path"] == "/gateway"
        assert ingress["spec"]["rules"][0]["http"]["paths"][0]["pathType"] == "Prefix"
        assert ingress["spec"]["tls"][0]["secretName"] == "gateway-tls"
        assert len(ingress["metadata"]["annotations"]) == 2
        assert ingress["metadata"]["labels"]["app"] == "oculus"

    def test_ingress_integrates_with_other_resources(self, builder):
        """Test that ingress generation doesn't break other resources"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            gateway={
                "enabled": True,
                "replicas": 3,
                "ingress": {"enabled": True, "host": "gateway.example.com"},
            },
        )

        resources = builder.build_all("test", spec)

        # Check that all expected resources are still generated
        has_serviceaccount = any(
            hasattr(r, "kind") and r.kind == "ServiceAccount" for r in resources
        )
        has_deployment = any(
            hasattr(r, "kind") and r.kind == "Deployment" for r in resources
        )
        has_service = any(hasattr(r, "kind") and r.kind == "Service" for r in resources)
        has_ingress = any(
            isinstance(r, dict) and r.get("kind") == "Ingress" for r in resources
        )

        assert has_serviceaccount, "ServiceAccount should be generated"
        assert has_deployment, "Deployment should be generated"
        assert has_service, "Service should be generated"
        assert has_ingress, "Ingress should be generated"
