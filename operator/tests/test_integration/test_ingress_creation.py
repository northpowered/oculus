"""Integration tests for Ingress and ResourceApplier."""

import pytest
from unittest.mock import MagicMock
from kubernetes import client
from oculus_operator.generators.ingress_generator import IngressGenerator
from oculus_operator.k8s_models.ingress import (
    IngressSpec,
    IngressRule,
    IngressPath,
    IngressServiceBackend,
)


class TestIngressGeneratorIntegration:
    """Test IngressGenerator integration."""
    
    @pytest.fixture
    def generator(self):
        """Create generator instance."""
        return IngressGenerator()
    
    def test_generates_valid_v1ingress(self, generator):
        """Verify generator creates valid V1Ingress objects."""
        spec = IngressSpec(
            name="test-ingress",
            namespace="default",
            ingress_class_name="nginx",
            rules=[
                IngressRule(
                    host="example.com",
                    paths=[
                        IngressPath(
                            path="/",
                            backend=IngressServiceBackend(name="svc", port_number=80),
                        ),
                    ],
                ),
            ],
        )
        ingress = generator.generate(spec)
        
        # Verify it's a V1Ingress
        assert isinstance(ingress, client.V1Ingress)
        
        # Verify it has required attributes
        assert hasattr(ingress, "api_version")
        assert hasattr(ingress, "kind")
        assert hasattr(ingress, "metadata")
        assert hasattr(ingress, "spec")
        
        # Verify values
        assert ingress.api_version == "networking.k8s.io/v1"
        assert ingress.kind == "Ingress"
    
    def test_ingress_serializable(self, generator):
        """Verify generated ingress can be serialized."""
        spec = IngressSpec(
            name="test-ingress",
            namespace="default",
            ingress_class_name="nginx",
            rules=[
                IngressRule(
                    host="example.com",
                    paths=[
                        IngressPath(
                            path="/",
                            backend=IngressServiceBackend(name="svc", port_number=80),
                        ),
                    ],
                ),
            ],
        )
        ingress = generator.generate(spec)
        
        # Should be able to convert to dict (for k8s API)
        ingress_dict = client.ApiClient().sanitize_for_serialization(ingress)
        
        assert isinstance(ingress_dict, dict)
        assert ingress_dict["apiVersion"] == "networking.k8s.io/v1"
        assert ingress_dict["kind"] == "Ingress"
        assert ingress_dict["metadata"]["name"] == "test-ingress"


class TestIngressResourceType:
    """Test Ingress resource type recognition."""
    
    def test_v1ingress_type_check(self):
        """Verify V1Ingress is recognized correctly."""
        generator = IngressGenerator()
        spec = IngressSpec(
            name="test",
            namespace="default",
            ingress_class_name="nginx",
            rules=[],
        )
        ingress = generator.generate(spec)
        
        # Should pass isinstance check
        assert isinstance(ingress, client.V1Ingress)
        
        # Should have correct type name
        assert type(ingress).__name__ == "V1Ingress"
    
    def test_ingress_spec_structure(self):
        """Verify Ingress spec structure is correct."""
        generator = IngressGenerator()
        spec = IngressSpec(
            name="test",
            namespace="default",
            ingress_class_name="nginx",
            rules=[
                IngressRule(
                    host="example.com",
                    paths=[
                        IngressPath(
                            path="/api",
                            path_type="Prefix",
                            backend=IngressServiceBackend(
                                name="api-service",
                                port_number=8080,
                            ),
                        ),
                    ],
                ),
            ],
        )
        ingress = generator.generate(spec)
        
        # Verify structure
        assert hasattr(ingress.spec, "ingress_class_name")
        assert hasattr(ingress.spec, "rules")
        assert len(ingress.spec.rules) == 1
        
        # Verify rule structure
        rule = ingress.spec.rules[0]
        assert hasattr(rule, "host")
        assert hasattr(rule, "http")
        assert hasattr(rule.http, "paths")
        
        # Verify path structure
        path = rule.http.paths[0]
        assert hasattr(path, "path")
        assert hasattr(path, "path_type")
        assert hasattr(path, "backend")
        
        # Verify backend structure
        backend = path.backend
        assert hasattr(backend, "service")
        assert hasattr(backend.service, "name")
        assert hasattr(backend.service, "port")

