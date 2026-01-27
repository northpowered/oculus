"""
Pydantic models for Kubernetes StatefulSets.
"""

from typing import Optional, List, Dict
from pydantic import BaseModel, Field, ConfigDict

from oculus_operator.k8s_models.deployment import PodTemplateSpec


class StorageResourceRequirements(BaseModel):
    """Storage resource requirements."""
    model_config = ConfigDict(populate_by_name=True)
    
    requests: Dict[str, str] = Field(
        ...,
        description="Storage requests (e.g., {'storage': '10Gi'})"
    )


class VolumeClaimTemplate(BaseModel):
    """Persistent volume claim template."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., description="Volume claim name")
    storage_class: Optional[str] = Field(
        None,
        alias="storageClassName",
        description="Storage class name"
    )
    access_modes: List[str] = Field(
        ...,
        alias="accessModes",
        description="Access modes (ReadWriteOnce, ReadOnlyMany, ReadWriteMany)"
    )
    resources: StorageResourceRequirements = Field(..., description="Storage resource requirements")


class StatefulSetSpec(BaseModel):
    """StatefulSet specification."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., description="StatefulSet name")
    namespace: str = Field(..., description="Namespace")
    replicas: int = Field(default=1, ge=0, description="Number of replicas")
    service_name: str = Field(..., alias="serviceName", description="Headless service name")
    pod_management_policy: Optional[str] = Field(
        None,
        alias="podManagementPolicy",
        description="Pod management policy (OrderedReady or Parallel)"
    )
    selector: Dict[str, str] = Field(..., description="Label selector")
    template: PodTemplateSpec = Field(..., description="Pod template")
    labels: Dict[str, str] = Field(
        default_factory=dict,
        description="StatefulSet labels"
    )
    annotations: Optional[Dict[str, str]] = Field(
        None,
        description="StatefulSet annotations"
    )
    volume_claim_templates: Optional[List[VolumeClaimTemplate]] = Field(
        None,
        alias="volumeClaimTemplates",
        description="Volume claim templates"
    )

