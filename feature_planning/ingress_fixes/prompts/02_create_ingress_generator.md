# Prompt 02: Create Ingress Generator

## Objective

Create an `IngressGenerator` class in `generators/ingress_generator.py` that converts the `IngressSpec` Pydantic model to a `kubernetes.client.V1Ingress` object.

## Background

The generators module converts Pydantic models to Kubernetes client API objects. Each generator follows a consistent pattern. See `generators/service_generator.py` for reference.

## Reference: Existing Pattern

```python
# From generators/service_generator.py
from kubernetes import client
from oculus_operator.generators.base import BaseGenerator
from oculus_operator.k8s_models.service import ServiceSpec

class ServiceGenerator(BaseGenerator):
    """Generator for Kubernetes Service resources."""

    def generate(self, spec: ServiceSpec) -> client.V1Service:
        """Generate a V1Service from ServiceSpec."""
        # Build ports
        ports = [
            client.V1ServicePort(
                name=p.name,
                port=p.port,
                target_port=p.target_port,
                protocol=p.protocol,
            )
            for p in spec.ports
        ]
        
        # Build service
        return client.V1Service(
            api_version="v1",
            kind="Service",
            metadata=client.V1ObjectMeta(
                name=spec.name,
                namespace=spec.namespace,
                labels=spec.labels,
                annotations=spec.annotations,
            ),
            spec=client.V1ServiceSpec(
                selector=spec.selector,
                ports=ports,
                type=spec.type,
            ),
        )
```

## Implementation

### File: `operator/oculus_operator/generators/ingress_generator.py`

```python
"""Generator for Kubernetes Ingress resources."""

import logging
from typing import Optional
from kubernetes import client
from oculus_operator.generators.base import BaseGenerator
from oculus_operator.k8s_models.ingress import (
    IngressSpec,
    IngressRule,
    IngressPath,
    IngressServiceBackend,
    IngressTLS,
)

logger = logging.getLogger(__name__)


class IngressGenerator(BaseGenerator):
    """Generator for Kubernetes Ingress resources.
    
    Converts IngressSpec Pydantic models to kubernetes.client.V1Ingress objects.
    
    Example:
        generator = IngressGenerator()
        spec = IngressSpec(
            name="my-ingress",
            namespace="default",
            ingress_class_name="nginx",
            rules=[...],
        )
        v1_ingress = generator.generate(spec)
    """

    def generate(self, spec: IngressSpec) -> client.V1Ingress:
        """
        Generate a V1Ingress from IngressSpec.
        
        Args:
            spec: IngressSpec Pydantic model
            
        Returns:
            kubernetes.client.V1Ingress object
        """
        # Build rules
        rules = self._build_rules(spec.rules)
        
        # Build TLS configuration
        tls = self._build_tls(spec.tls) if spec.tls else None
        
        # Build metadata
        metadata = client.V1ObjectMeta(
            name=spec.name,
            namespace=spec.namespace,
            labels=spec.labels if spec.labels else None,
            annotations=spec.annotations if spec.annotations else None,
        )
        
        # Build ingress spec
        ingress_spec = client.V1IngressSpec(
            ingress_class_name=spec.ingress_class_name,
            rules=rules if rules else None,
            tls=tls,
        )
        
        # Build ingress
        ingress = client.V1Ingress(
            api_version="networking.k8s.io/v1",
            kind="Ingress",
            metadata=metadata,
            spec=ingress_spec,
        )
        
        logger.debug(
            f"Generated Ingress {spec.name} in namespace {spec.namespace} "
            f"with {len(spec.rules)} rules"
        )
        
        return ingress

    def _build_rules(
        self, rules: list[IngressRule]
    ) -> list[client.V1IngressRule]:
        """Build V1IngressRule list from IngressRule specs."""
        v1_rules = []
        
        for rule in rules:
            # Build paths for this rule
            paths = self._build_paths(rule.paths)
            
            # Build HTTP rule
            http = client.V1HTTPIngressRuleValue(paths=paths) if paths else None
            
            # Build rule
            v1_rule = client.V1IngressRule(
                host=rule.host,
                http=http,
            )
            v1_rules.append(v1_rule)
        
        return v1_rules

    def _build_paths(
        self, paths: list[IngressPath]
    ) -> list[client.V1HTTPIngressPath]:
        """Build V1HTTPIngressPath list from IngressPath specs."""
        v1_paths = []
        
        for path in paths:
            # Build backend
            backend = self._build_backend(path.backend)
            
            # Build path
            v1_path = client.V1HTTPIngressPath(
                path=path.path,
                path_type=path.path_type,
                backend=backend,
            )
            v1_paths.append(v1_path)
        
        return v1_paths

    def _build_backend(
        self, backend: IngressServiceBackend
    ) -> client.V1IngressBackend:
        """Build V1IngressBackend from IngressServiceBackend spec."""
        # Build service port
        if backend.port_number:
            service_port = client.V1ServiceBackendPort(
                number=backend.port_number
            )
        elif backend.port_name:
            service_port = client.V1ServiceBackendPort(
                name=backend.port_name
            )
        else:
            raise ValueError(
                f"Backend {backend.name} must have either port_number or port_name"
            )
        
        # Build service reference
        service = client.V1IngressServiceBackend(
            name=backend.name,
            port=service_port,
        )
        
        return client.V1IngressBackend(service=service)

    def _build_tls(
        self, tls_specs: list[IngressTLS]
    ) -> list[client.V1IngressTLS]:
        """Build V1IngressTLS list from IngressTLS specs."""
        v1_tls = []
        
        for tls in tls_specs:
            v1_tls_entry = client.V1IngressTLS(
                hosts=tls.hosts if tls.hosts else None,
                secret_name=tls.secret_name,
            )
            v1_tls.append(v1_tls_entry)
        
        return v1_tls
```

### Update `generators/__init__.py`

```python
# Add to imports
from oculus_operator.generators.ingress_generator import IngressGenerator

# Add to __all__
__all__ = [
    "BaseGenerator",
    "DeploymentGenerator",
    "StatefulSetGenerator",
    "ServiceGenerator",
    "ConfigMapGenerator",
    "JobGenerator",
    "ServiceAccountGenerator",
    "RoleGenerator",
    "RoleBindingGenerator",
    "IngressGenerator",  # ADD THIS
]
```

## Unit Tests

### File: `tests/test_generators/test_ingress_generator.py`

```python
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
```

## Success Criteria

- [ ] `IngressGenerator` class created
- [ ] `generate()` method returns `client.V1Ingress`
- [ ] TLS configuration handled correctly
- [ ] Annotations passed through
- [ ] Multiple rules/paths supported
- [ ] Port name and port number backends supported
- [ ] Exported in `generators/__init__.py`
- [ ] All unit tests passing

## References

- [Kubernetes Python Client - V1Ingress](https://github.com/kubernetes-client/python/blob/master/kubernetes/docs/V1Ingress.md)
- [Existing ServiceGenerator](../../../operator/oculus_operator/generators/service_generator.py)

