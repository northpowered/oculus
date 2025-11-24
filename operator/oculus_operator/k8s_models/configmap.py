"""
Pydantic models for Kubernetes ConfigMaps.
"""

from typing import Optional, Dict
from pydantic import BaseModel, Field, ConfigDict


class ConfigMapSpec(BaseModel):
    """ConfigMap specification."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., description="ConfigMap name")
    namespace: str = Field(..., description="Namespace")
    data: Dict[str, str] = Field(..., description="ConfigMap data")
    labels: Dict[str, str] = Field(
        default_factory=dict,
        description="ConfigMap labels"
    )
    annotations: Optional[Dict[str, str]] = Field(
        None,
        description="ConfigMap annotations"
    )

