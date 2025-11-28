"""Tests for Ingress models."""

import pytest
from pydantic import ValidationError
from oculus_operator.k8s_models.ingress import (
    IngressSpec,
    IngressRule,
    IngressPath,
    IngressServiceBackend,
    IngressTLS,
)


class TestIngressServiceBackend:
    """Test IngressServiceBackend model."""
    
    def test_with_port_number(self):
        """Test backend with port number."""
        backend = IngressServiceBackend(name="my-svc", port_number=8080)
        assert backend.name == "my-svc"
        assert backend.port_number == 8080
        assert backend.port_name is None
    
    def test_with_port_name(self):
        """Test backend with port name."""
        backend = IngressServiceBackend(name="my-svc", port_name="http")
        assert backend.name == "my-svc"
        assert backend.port_name == "http"
        assert backend.port_number is None
    
    def test_name_required(self):
        """Test that name is required."""
        with pytest.raises(ValidationError):
            IngressServiceBackend(port_number=80)


class TestIngressPath:
    """Test IngressPath model."""
    
    def test_default_path_type(self):
        """Test default path type is Prefix."""
        path = IngressPath(
            path="/",
            backend=IngressServiceBackend(name="svc", port_number=80),
        )
        assert path.path_type == "Prefix"
    
    @pytest.mark.parametrize("path_type", ["Exact", "Prefix", "ImplementationSpecific"])
    def test_path_types(self, path_type):
        """Test different path types."""
        path = IngressPath(
            path="/api",
            path_type=path_type,
            backend=IngressServiceBackend(name="svc", port_number=80),
        )
        assert path.path_type == path_type


class TestIngressRule:
    """Test IngressRule model."""
    
    def test_with_host(self):
        """Test rule with host."""
        rule = IngressRule(
            host="example.com",
            paths=[
                IngressPath(
                    path="/",
                    backend=IngressServiceBackend(name="svc", port_number=80),
                )
            ],
        )
        assert rule.host == "example.com"
        assert len(rule.paths) == 1
    
    def test_without_host(self):
        """Test rule without host (catch-all)."""
        rule = IngressRule(
            paths=[
                IngressPath(
                    path="/",
                    backend=IngressServiceBackend(name="svc", port_number=80),
                )
            ],
        )
        assert rule.host is None


class TestIngressTLS:
    """Test IngressTLS model."""
    
    def test_with_secret(self):
        """Test TLS with secret."""
        tls = IngressTLS(
            hosts=["secure.example.com"],
            secret_name="tls-secret",
        )
        assert "secure.example.com" in tls.hosts
        assert tls.secret_name == "tls-secret"
    
    def test_multiple_hosts(self):
        """Test TLS with multiple hosts."""
        tls = IngressTLS(
            hosts=["a.example.com", "b.example.com"],
            secret_name="wildcard-tls",
        )
        assert len(tls.hosts) == 2


class TestIngressSpec:
    """Test IngressSpec model."""
    
    def test_minimal_spec(self):
        """Test minimal ingress specification."""
        spec = IngressSpec(
            name="my-ingress",
            namespace="default",
            ingress_class_name="nginx",
            rules=[],
        )
        assert spec.name == "my-ingress"
        assert spec.ingress_class_name == "nginx"
        assert spec.annotations is None
        assert spec.tls is None
    
    def test_basic_ingress(self):
        """Test basic ingress creation."""
        ingress = IngressSpec(
            name="test-ingress",
            namespace="default",
            ingress_class_name="nginx",
            rules=[
                IngressRule(
                    host="example.com",
                    paths=[
                        IngressPath(
                            path="/",
                            path_type="Prefix",
                            backend=IngressServiceBackend(
                                name="my-service",
                                port_number=80,
                            ),
                        ),
                    ],
                ),
            ],
        )
        
        assert ingress.name == "test-ingress"
        assert ingress.namespace == "default"
        assert ingress.ingress_class_name == "nginx"
        assert len(ingress.rules) == 1
        assert ingress.rules[0].host == "example.com"
    
    def test_full_spec(self):
        """Test full ingress specification."""
        spec = IngressSpec(
            name="full-ingress",
            namespace="prod",
            labels={"app": "my-app", "env": "prod"},
            annotations={"nginx.ingress.kubernetes.io/rewrite-target": "/"},
            ingress_class_name="nginx",
            rules=[
                IngressRule(
                    host="app.example.com",
                    paths=[
                        IngressPath(
                            path="/",
                            backend=IngressServiceBackend(name="app", port_number=8080),
                        )
                    ],
                )
            ],
            tls=[
                IngressTLS(hosts=["app.example.com"], secret_name="app-tls")
            ],
        )
        assert spec.labels["app"] == "my-app"
        assert "nginx.ingress.kubernetes.io/rewrite-target" in spec.annotations
        assert len(spec.rules) == 1
        assert len(spec.tls) == 1
    
    def test_ingress_with_tls(self):
        """Test ingress with TLS configuration."""
        ingress = IngressSpec(
            name="tls-ingress",
            namespace="default",
            ingress_class_name="nginx",
            rules=[
                IngressRule(
                    host="secure.example.com",
                    paths=[
                        IngressPath(
                            path="/",
                            path_type="Prefix",
                            backend=IngressServiceBackend(
                                name="my-service",
                                port_number=443,
                            ),
                        ),
                    ],
                ),
            ],
            tls=[
                IngressTLS(
                    hosts=["secure.example.com"],
                    secret_name="tls-secret",
                ),
            ],
        )
        
        assert ingress.tls is not None
        assert len(ingress.tls) == 1
        assert ingress.tls[0].secret_name == "tls-secret"
    
    def test_ingress_with_annotations(self):
        """Test ingress with annotations."""
        ingress = IngressSpec(
            name="annotated-ingress",
            namespace="default",
            ingress_class_name="nginx",
            annotations={
                "nginx.ingress.kubernetes.io/rewrite-target": "/$2",
                "nginx.ingress.kubernetes.io/ssl-redirect": "false",
            },
            rules=[],
        )
        
        assert ingress.annotations is not None
        assert "nginx.ingress.kubernetes.io/rewrite-target" in ingress.annotations
    
    def test_backend_with_port_name(self):
        """Test backend with port name instead of number."""
        backend = IngressServiceBackend(
            name="my-service",
            port_name="http",
        )
        assert backend.port_name == "http"
        assert backend.port_number is None


