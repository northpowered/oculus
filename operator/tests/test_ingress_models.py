"""Tests for Ingress configuration models"""

import pytest
from pydantic import ValidationError
from oculus_operator.models import (
    IngressConfig,
    IngressTLSConfig,
    GatewayConfig,
    GrafanaConfig,
)


class TestIngressTLSConfig:
    """Tests for IngressTLSConfig model"""

    def test_default_values(self):
        """Test default values"""
        tls = IngressTLSConfig()
        assert tls.enabled is True
        assert tls.secret_name is None

    def test_with_secret_name(self):
        """Test with secret name"""
        tls = IngressTLSConfig(enabled=True, secretName="my-tls-secret")
        assert tls.enabled is True
        assert tls.secret_name == "my-tls-secret"

    def test_disabled(self):
        """Test disabled TLS"""
        tls = IngressTLSConfig(enabled=False)
        assert tls.enabled is False

    def test_camel_case_alias(self):
        """Test camelCase alias for secret_name"""
        tls = IngressTLSConfig(secretName="test-secret")
        assert tls.secret_name == "test-secret"


class TestIngressConfig:
    """Tests for IngressConfig model"""

    def test_default_values_disabled(self):
        """Test default values when disabled"""
        config = IngressConfig(enabled=False)
        assert config.enabled is False
        assert config.class_name == "nginx"
        assert config.host is None
        assert config.path_prefix == ""
        assert config.path_type == "Prefix"
        assert config.annotations == {}
        assert config.labels == {}

    def test_enabled_requires_host(self):
        """Test that enabled ingress requires host"""
        with pytest.raises(
            ValidationError, match="host is required when ingress is enabled"
        ):
            IngressConfig(enabled=True, host=None)

    def test_valid_config(self):
        """Test valid configuration"""
        config = IngressConfig(
            enabled=True,
            host="gateway.example.com",
            className="nginx",
            pathPrefix="/api",
        )
        assert config.enabled is True
        assert config.host == "gateway.example.com"
        assert config.class_name == "nginx"
        assert config.path_prefix == "/api"
        assert config.path_type == "Prefix"
        assert config.annotations == {}
        assert config.labels == {}

    def test_path_prefix_validation_no_leading_slash(self):
        """Test path prefix must start with /"""
        with pytest.raises(ValidationError, match='pathPrefix must start with "/"'):
            IngressConfig(enabled=True, host="test.com", pathPrefix="api")

    def test_path_prefix_validation_trailing_slash(self):
        """Test path prefix must not end with /"""
        with pytest.raises(ValidationError, match='pathPrefix must not end with "/"'):
            IngressConfig(enabled=True, host="test.com", pathPrefix="/api/")

    def test_valid_path_prefix(self):
        """Test valid path prefixes"""
        config = IngressConfig(enabled=True, host="test.com", pathPrefix="/api")
        assert config.path_prefix == "/api"

        config = IngressConfig(enabled=True, host="test.com", pathPrefix="/api/v1")
        assert config.path_prefix == "/api/v1"

    def test_empty_path_prefix(self):
        """Test empty path prefix is valid"""
        config = IngressConfig(enabled=True, host="test.com", pathPrefix="")
        assert config.path_prefix == ""

    def test_with_tls(self):
        """Test with TLS configuration"""
        config = IngressConfig(
            enabled=True,
            host="test.com",
            tls=IngressTLSConfig(enabled=True, secretName="my-tls"),
        )
        assert config.tls is not None
        assert config.tls.enabled is True
        assert config.tls.secret_name == "my-tls"

    def test_with_annotations(self):
        """Test with custom annotations"""
        annotations = {
            "nginx.ingress.kubernetes.io/proxy-body-size": "100m",
            "cert-manager.io/cluster-issuer": "letsencrypt-prod",
        }
        config = IngressConfig(enabled=True, host="test.com", annotations=annotations)
        assert config.annotations == annotations

    def test_with_labels(self):
        """Test with custom labels"""
        labels = {"app.kubernetes.io/component": "ingress", "monitoring": "enabled"}
        config = IngressConfig(enabled=True, host="test.com", labels=labels)
        assert config.labels == labels

    def test_path_type_values(self):
        """Test pathType accepts valid values"""
        for path_type in ["Prefix", "Exact", "ImplementationSpecific"]:
            config = IngressConfig(enabled=True, host="test.com", pathType=path_type)
            assert config.path_type == path_type

    def test_invalid_path_type(self):
        """Test invalid pathType is rejected"""
        with pytest.raises(ValidationError):
            IngressConfig(enabled=True, host="test.com", pathType="Invalid")

    def test_full_configuration(self):
        """Test complete configuration"""
        config = IngressConfig(
            enabled=True,
            className="traefik",
            host="oculus.example.com",
            pathPrefix="/gateway",
            pathType="Prefix",
            tls=IngressTLSConfig(enabled=True, secretName="oculus-tls"),
            annotations={
                "traefik.ingress.kubernetes.io/router.entrypoints": "websecure"
            },
            labels={"app": "oculus"},
        )
        assert config.enabled is True
        assert config.class_name == "traefik"
        assert config.host == "oculus.example.com"
        assert config.path_prefix == "/gateway"
        assert config.path_type == "Prefix"
        assert config.tls.secret_name == "oculus-tls"
        assert len(config.annotations) == 1
        assert len(config.labels) == 1

    def test_camel_case_aliases(self):
        """Test all camelCase aliases work"""
        config = IngressConfig(
            enabled=True,
            className="nginx",
            host="test.com",
            pathPrefix="/api",
            pathType="Exact",
        )
        assert config.class_name == "nginx"
        assert config.path_prefix == "/api"
        assert config.path_type == "Exact"


class TestGatewayConfigWithIngress:
    """Tests for GatewayConfig with ingress"""

    def test_gateway_with_ingress(self):
        """Test Gateway configuration with ingress"""
        gateway = GatewayConfig(
            enabled=True,
            replicas=3,
            version="3.0",
            ingress=IngressConfig(
                enabled=True, host="gateway.example.com", pathPrefix="/api"
            ),
        )
        assert gateway.enabled is True
        assert gateway.replicas == 3
        assert gateway.ingress is not None
        assert gateway.ingress.enabled is True
        assert gateway.ingress.host == "gateway.example.com"
        assert gateway.ingress.path_prefix == "/api"

    def test_gateway_without_ingress(self):
        """Test Gateway configuration without ingress"""
        gateway = GatewayConfig(enabled=True, replicas=3, version="3.0")
        assert gateway.enabled is True
        assert gateway.ingress is None

    def test_gateway_with_disabled_ingress(self):
        """Test Gateway with disabled ingress"""
        gateway = GatewayConfig(
            enabled=True,
            replicas=3,
            version="3.0",
            ingress=IngressConfig(enabled=False),
        )
        assert gateway.ingress is not None
        assert gateway.ingress.enabled is False


class TestGrafanaConfigWithIngress:
    """Tests for GrafanaConfig with ingress"""

    def test_grafana_with_ingress(self):
        """Test Grafana configuration with ingress"""
        grafana = GrafanaConfig(
            enabled=True,
            replicas=2,
            version="10.2.0",
            ingress=IngressConfig(
                enabled=True, host="grafana.example.com", pathPrefix="/grafana"
            ),
        )
        assert grafana.enabled is True
        assert grafana.replicas == 2
        assert grafana.ingress is not None
        assert grafana.ingress.enabled is True
        assert grafana.ingress.host == "grafana.example.com"
        assert grafana.ingress.path_prefix == "/grafana"

    def test_grafana_without_ingress(self):
        """Test Grafana configuration without ingress"""
        grafana = GrafanaConfig(enabled=True, replicas=2, version="10.2.0")
        assert grafana.enabled is True
        assert grafana.ingress is None

    def test_grafana_subpath_deployment(self):
        """Test Grafana with subpath for ingress"""
        grafana = GrafanaConfig(
            enabled=True,
            replicas=2,
            ingress=IngressConfig(
                enabled=True,
                host="oculus.example.com",
                pathPrefix="/grafana",
                className="nginx",
                annotations={"nginx.ingress.kubernetes.io/rewrite-target": "/$2"},
            ),
        )
        assert grafana.ingress.path_prefix == "/grafana"
        assert grafana.ingress.class_name == "nginx"
        assert (
            "nginx.ingress.kubernetes.io/rewrite-target" in grafana.ingress.annotations
        )

    def test_grafana_inherits_from_component_config(self):
        """Test that GrafanaConfig inherits ComponentConfig fields"""
        grafana = GrafanaConfig(enabled=True, replicas=3, version="10.2.0")
        # Should have fields from ComponentConfig
        assert hasattr(grafana, "enabled")
        assert hasattr(grafana, "replicas")
        assert hasattr(grafana, "version")
        assert hasattr(grafana, "resources")
        assert hasattr(grafana, "hpa")
        # And new ingress field
        assert hasattr(grafana, "ingress")


class TestIngressConfigSerialization:
    """Tests for IngressConfig serialization"""

    def test_to_dict_with_aliases(self):
        """Test serialization to dict with camelCase aliases"""
        config = IngressConfig(
            enabled=True,
            className="nginx",
            host="test.com",
            pathPrefix="/api",
            pathType="Prefix",
        )
        data = config.model_dump(by_alias=True)

        # Check camelCase fields
        assert "className" in data
        assert "pathPrefix" in data
        assert "pathType" in data
        assert data["className"] == "nginx"
        assert data["pathPrefix"] == "/api"

    def test_from_dict_with_aliases(self):
        """Test deserialization from dict with camelCase"""
        data = {
            "enabled": True,
            "className": "traefik",
            "host": "test.com",
            "pathPrefix": "/grafana",
            "pathType": "Exact",
        }
        config = IngressConfig(**data)
        assert config.class_name == "traefik"
        assert config.path_prefix == "/grafana"
        assert config.path_type == "Exact"
