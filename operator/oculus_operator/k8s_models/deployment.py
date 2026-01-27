"""
Pydantic models for Kubernetes Deployments.
"""

from typing import Optional, List, Dict
from pydantic import BaseModel, Field, ConfigDict

from oculus_operator.k8s_models.base import ContainerSpec, VolumeSpec, PodSecurityContext


class PodTemplateSpec(BaseModel):
    """Pod template specification."""
    model_config = ConfigDict(populate_by_name=True)
    
    containers: List[ContainerSpec] = Field(..., description="Container specifications")
    init_containers: Optional[List[ContainerSpec]] = Field(
        None,
        alias="initContainers",
        description="Init container specifications"
    )
    service_account_name: Optional[str] = Field(
        None,
        alias="serviceAccountName",
        description="Service account name"
    )
    security_context: Optional[PodSecurityContext] = Field(
        None,
        alias="securityContext",
        description="Pod security context"
    )
    volumes: Optional[List[VolumeSpec]] = Field(None, description="Volumes")
    labels: Dict[str, str] = Field(
        default_factory=dict,
        description="Pod labels"
    )
    annotations: Optional[Dict[str, str]] = Field(
        None,
        description="Pod annotations"
    )
    node_selector: Optional[Dict[str, str]] = Field(
        None,
        alias="nodeSelector",
        description="NodeSelector for pod placement"
    )


class DeploymentSpec(BaseModel):
    """Deployment specification."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., description="Deployment name")
    namespace: str = Field(..., description="Namespace")
    replicas: int = Field(default=1, ge=0, description="Number of replicas")
    selector: Dict[str, str] = Field(..., description="Label selector")
    template: PodTemplateSpec = Field(..., description="Pod template")
    labels: Dict[str, str] = Field(
        default_factory=dict,
        description="Deployment labels"
    )
    annotations: Optional[Dict[str, str]] = Field(
        None,
        description="Deployment annotations"
    )

