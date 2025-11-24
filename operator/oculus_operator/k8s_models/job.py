"""
Pydantic models for Kubernetes Jobs.
"""

from typing import Optional, Dict
from pydantic import BaseModel, Field, ConfigDict

from oculus_operator.k8s_models.deployment import PodTemplateSpec


class JobSpec(BaseModel):
    """Job specification."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., description="Job name")
    namespace: str = Field(..., description="Namespace")
    template: PodTemplateSpec = Field(..., description="Pod template")
    labels: Dict[str, str] = Field(
        default_factory=dict,
        description="Job labels"
    )
    annotations: Optional[Dict[str, str]] = Field(
        None,
        description="Job annotations"
    )
    backoff_limit: int = Field(
        default=4,
        alias="backoffLimit",
        description="Number of retries before marking job as failed"
    )
    ttl_seconds_after_finished: Optional[int] = Field(
        None,
        alias="ttlSecondsAfterFinished",
        description="TTL for cleaning up finished jobs (seconds)"
    )
    active_deadline_seconds: Optional[int] = Field(
        None,
        alias="activeDeadlineSeconds",
        description="Maximum duration the job can run (seconds)"
    )

