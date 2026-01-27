"""Mimir Query Scheduler configuration."""

from typing import Literal
from pydantic import Field
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.mimir.common import (
    MimirServerConfig,
    MimirActivityTrackerConfig,
)


class MimirQuerySchedulerFullConfig(BaseConfig):
    """Complete Mimir Query Scheduler configuration.
    
    The query-scheduler is a stateless component that maintains a queue
    of queries to be executed by queriers. It's mandatory in Mimir 3.0+.
    """

    # Metadata (not serialized)
    namespace: str = Field(..., exclude=True)

    # Component target
    target: Literal["query-scheduler"] = "query-scheduler"

    # Server configuration
    server: MimirServerConfig = Field(default_factory=MimirServerConfig)

    # Activity tracker for monitoring
    activity_tracker: MimirActivityTrackerConfig = Field(
        default_factory=MimirActivityTrackerConfig
    )

    # Multitenancy
    multitenancy_enabled: bool = Field(default=True)

    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        multitenancy_enabled: bool = True,
    ) -> "MimirQuerySchedulerFullConfig":
        """Create config from OculusSpec parameters.
        
        The query-scheduler is a simple stateless component that only
        needs basic server configuration. It doesn't need storage
        or other complex settings.
        
        Args:
            namespace: Kubernetes namespace
            multitenancy_enabled: Enable multi-tenant support
        """
        return cls(
            namespace=namespace,
            multitenancy_enabled=multitenancy_enabled,
        )

