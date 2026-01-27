"""Tests for IngressGenerator."""

import pytest
from kubernetes import client
from oculus_operator.generators.ingress_generator import IngressGenerator
from oculus_operator.k8s_models.ingress import (
    IngressSpec,
    IngressRule,
    IngressPath,
    IngressServiceBackend,
    IngressTLS,
)


class TestIngressGenerator:
    """Test IngressGenerator."""
    
    @pytest.fixture
    def generator(self):
        """Create generator instance."""
        return IngressGenerator()
    
    def test_basic_ingress(self, generator):
        """Test basic ingress generation."""
        spec = IngressSpec(
            name="test-ingress",
            namespace="default",
            ingress_class_name="nginx",
            labels={"app": "test"},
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
        
        ingress = generator.generate(spec)
        
        assert isinstance(ingress, client.V1Ingress)
        assert ingress.api_version == "networking.k8s.io/v1"
        assert ingress.kind == "Ingress"
        assert ingress.metadata.name == "test-ingress"
        assert ingress.metadata.namespace == "default"
        assert ingress.spec.ingress_class_name == "nginx"
        assert len(ingress.spec.rules) == 1
        assert ingress.spec.rules[0].host == "example.com"
    
    def test_ingress_with_tls(self, generator):
        """Test ingress with TLS."""
        spec = IngressSpec(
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
        
        ingress = generator.generate(spec)
        
        assert ingress.spec.tls is not None
        assert len(ingress.spec.tls) == 1
        assert ingress.spec.tls[0].secret_name == "tls-secret"
        assert "secure.example.com" in ingress.spec.tls[0].hosts
    
    def test_ingress_with_annotations(self, generator):
        """Test ingress with annotations."""
        spec = IngressSpec(
            name="annotated-ingress",
            namespace="default",
            ingress_class_name="nginx",
            annotations={
                "nginx.ingress.kubernetes.io/rewrite-target": "/$2",
            },
            rules=[
                IngressRule(
                    host="example.com",
                    paths=[
                        IngressPath(
                            path="/app(/|$)(.*)",
                            path_type="ImplementationSpecific",
                            backend=IngressServiceBackend(
                                name="app",
                                port_number=8080,
                            ),
                        ),
                    ],
                ),
            ],
        )
        
        ingress = generator.generate(spec)
        
        assert ingress.metadata.annotations is not None
        assert "nginx.ingress.kubernetes.io/rewrite-target" in ingress.metadata.annotations
    
    def test_backend_with_port_name(self, generator):
        """Test backend using port name."""
        spec = IngressSpec(
            name="port-name-ingress",
            namespace="default",
            ingress_class_name="traefik",
            rules=[
                IngressRule(
                    host="example.com",
                    paths=[
                        IngressPath(
                            path="/",
                            path_type="Prefix",
                            backend=IngressServiceBackend(
                                name="my-service",
                                port_name="http",
                            ),
                        ),
                    ],
                ),
            ],
        )
        
        ingress = generator.generate(spec)
        
        backend = ingress.spec.rules[0].http.paths[0].backend
        assert backend.service.port.name == "http"
        assert backend.service.port.number is None
    
    def test_multiple_rules(self, generator):
        """Test ingress with multiple hosts/rules."""
        spec = IngressSpec(
            name="multi-host-ingress",
            namespace="default",
            ingress_class_name="nginx",
            rules=[
                IngressRule(
                    host="api.example.com",
                    paths=[
                        IngressPath(
                            path="/",
                            path_type="Prefix",
                            backend=IngressServiceBackend(
                                name="api-service",
                                port_number=8080,
                            ),
                        ),
                    ],
                ),
                IngressRule(
                    host="web.example.com",
                    paths=[
                        IngressPath(
                            path="/",
                            path_type="Prefix",
                            backend=IngressServiceBackend(
                                name="web-service",
                                port_number=80,
                            ),
                        ),
                    ],
                ),
            ],
        )
        
        ingress = generator.generate(spec)
        
        assert len(ingress.spec.rules) == 2
        assert ingress.spec.rules[0].host == "api.example.com"
        assert ingress.spec.rules[1].host == "web.example.com"
    
    def test_backend_without_port_raises_error(self, generator):
        """Test that backend without port number or name raises error."""
        spec = IngressSpec(
            name="invalid-ingress",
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
                            ),
                        ),
                    ],
                ),
            ],
        )
        
        with pytest.raises(ValueError, match="must have either port_number or port_name"):
            generator.generate(spec)

