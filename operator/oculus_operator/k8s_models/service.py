"""
Pydantic models for Kubernetes Services.
"""

from typing import Optional, List, Dict, Union
from pydantic import BaseModel, Field, ConfigDict


class ServicePort(BaseModel):
    """Service port specification."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: Optional[str] = Field(None, description="Port name")
    port: int = Field(..., description="Service port")
    target_port: Union[int, str] = Field(
        ...,
        alias="targetPort",
        description="Target port (number or name)"
    )
    protocol: str = Field(default="TCP", description="Protocol (TCP, UDP, SCTP)")


class ServiceSpec(BaseModel):
    """Service specification."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., description="Service name")
    namespace: str = Field(..., description="Namespace")
    selector: Dict[str, str] = Field(..., description="Label selector")
    ports: List[ServicePort] = Field(..., description="Service ports")
    type: str = Field(default="ClusterIP", description="Service type (ClusterIP, NodePort, LoadBalancer)")
    cluster_ip: Optional[str] = Field(
        None,
        alias="clusterIP",
        description="Cluster IP (None for headless service)"
    )
    labels: Dict[str, str] = Field(
        default_factory=dict,
        description="Service labels"
    )
    annotations: Optional[Dict[str, str]] = Field(
        None,
        description="Service annotations"
    )

