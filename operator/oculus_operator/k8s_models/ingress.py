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

