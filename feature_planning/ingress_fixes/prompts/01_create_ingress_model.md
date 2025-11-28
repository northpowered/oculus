# Prompt 01: Create Ingress Pydantic Model

## Objective

Create a Pydantic model for Kubernetes Ingress resources in `k8s_models/ingress.py` that follows the existing patterns in the codebase.

## Background

The codebase uses Pydantic models in `k8s_models/` to define specifications that are then converted to Kubernetes client objects by generators. We need to add an Ingress model.

## Reference: Existing Pattern

Look at `k8s_models/service.py` for the pattern:

```python
from pydantic import BaseModel, Field
from typing import Dict, List, Optional

class ServicePort(BaseModel):
    """Service port specification."""
    name: str
    port: int
    target_port: int
    protocol: str = "TCP"

class ServiceSpec(BaseModel):
    """Service specification."""
    name: str
    namespace: str
    labels: Dict[str, str] = Field(default_factory=dict)
    selector: Dict[str, str]
    ports: List[ServicePort]
    type: str = "ClusterIP"
    annotations: Optional[Dict[str, str]] = None
```

## Implementation

### File: `operator/oculus_operator/k8s_models/ingress.py`

```python
"""Kubernetes Ingress resource models."""

from pydantic import BaseModel, Field
from typing import Dict, List, Optional


class IngressServiceBackend(BaseModel):
    """Backend service reference for Ingress."""
    
    name: str = Field(..., description="Service name")
    port_number: Optional[int] = Field(None, description="Service port number")
    port_name: Optional[str] = Field(None, description="Service port name")


class IngressPath(BaseModel):
    """Ingress path specification."""
    
    path: str = Field(..., description="URL path to match")
    path_type: str = Field(
        default="Prefix",
        description="Path type: Exact, Prefix, or ImplementationSpecific"
    )
    backend: IngressServiceBackend = Field(..., description="Backend service")


class IngressRule(BaseModel):
    """Ingress rule specification."""
    
    host: Optional[str] = Field(None, description="Host name (optional)")
    paths: List[IngressPath] = Field(default_factory=list, description="Paths for this host")


class IngressTLS(BaseModel):
    """Ingress TLS specification."""
    
    hosts: List[str] = Field(default_factory=list, description="TLS hosts")
    secret_name: Optional[str] = Field(None, description="TLS secret name")


class IngressSpec(BaseModel):
    """Complete Ingress resource specification.
    
    This model represents a Kubernetes Ingress resource and is converted
    to a V1Ingress object by the IngressGenerator.
    
    Example:
        ingress = IngressSpec(
            name="grafana-ingress",
            namespace="oculus-01",
            labels={"app": "grafana"},
            ingress_class_name="traefik",
            rules=[
                IngressRule(
                    host="oculus.localhost",
                    paths=[
                        IngressPath(
                            path="/grafana",
                            path_type="Prefix",
                            backend=IngressServiceBackend(
                                name="grafana",
                                port_number=3000,
                            ),
                        ),
                    ],
                ),
            ],
        )
    """
    
    name: str = Field(..., description="Ingress resource name")
    namespace: str = Field(..., description="Kubernetes namespace")
    labels: Dict[str, str] = Field(default_factory=dict, description="Resource labels")
    annotations: Optional[Dict[str, str]] = Field(
        None, description="Ingress annotations (e.g., for rewrite rules)"
    )
    ingress_class_name: str = Field(..., description="IngressClass name (e.g., 'nginx', 'traefik')")
    rules: List[IngressRule] = Field(default_factory=list, description="Ingress rules")
    tls: Optional[List[IngressTLS]] = Field(None, description="TLS configuration")
```

### Update `k8s_models/__init__.py`

```python
# Add to existing imports
from oculus_operator.k8s_models.ingress import (
    IngressSpec,
    IngressRule,
    IngressPath,
    IngressServiceBackend,
    IngressTLS,
)

# Add to __all__
__all__ = [
    # ... existing exports ...
    "IngressSpec",
    "IngressRule",
    "IngressPath",
    "IngressServiceBackend",
    "IngressTLS",
]
```

## Validation

### Create Unit Tests

```python
# tests/test_k8s_models/test_ingress.py

import pytest
from oculus_operator.k8s_models.ingress import (
    IngressSpec,
    IngressRule,
    IngressPath,
    IngressServiceBackend,
    IngressTLS,
)


class TestIngressSpec:
    """Test IngressSpec model."""
    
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
    
    def test_path_types(self):
        """Test different path types."""
        for path_type in ["Exact", "Prefix", "ImplementationSpecific"]:
            path = IngressPath(
                path="/test",
                path_type=path_type,
                backend=IngressServiceBackend(name="svc", port_number=80),
            )
            assert path.path_type == path_type
    
    def test_backend_with_port_name(self):
        """Test backend with port name instead of number."""
        backend = IngressServiceBackend(
            name="my-service",
            port_name="http",
        )
        assert backend.port_name == "http"
        assert backend.port_number is None
```

## Success Criteria

- [ ] `IngressSpec` model created with all fields
- [ ] All sub-models created (IngressRule, IngressPath, etc.)
- [ ] Models exported in `__init__.py`
- [ ] Unit tests passing
- [ ] Type hints complete

## References

- [Kubernetes Ingress API Reference](https://kubernetes.io/docs/reference/kubernetes-api/service-resources/ingress-v1/)
- [Existing ServiceSpec model](../../../operator/oculus_operator/k8s_models/service.py)

