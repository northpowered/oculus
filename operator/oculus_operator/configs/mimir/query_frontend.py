"""Mimir Query Frontend configuration."""

from typing import Literal, Optional
from pydantic import Field
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.mimir.common import (
    MimirServerConfig,
    MimirActivityTrackerConfig,
)
from oculus_operator.configs.mimir.storage import (
    MimirCommonConfig,
    MimirS3Config,
    MimirStorageConfig,
)


class MimirFrontendSettings(BaseConfig):
    """Frontend-specific settings."""

    # Address where queriers can connect to this frontend via gRPC
    address: Optional[str] = Field(default=None)
    query_stats_enabled: bool = Field(default=True)
    # Mimir 3.0: Scheduler address for connecting to query-scheduler
    scheduler_address: Optional[str] = Field(default=None)



class MimirQueryFrontendFullConfig(BaseConfig):
    """Complete Mimir Query Frontend configuration."""

    # Metadata
    namespace: str = Field(..., exclude=True)  # Used for computed fields, not serialized

    target: Literal["query-frontend"] = "query-frontend"

    server: MimirServerConfig = Field(default_factory=MimirServerConfig)
    activity_tracker: MimirActivityTrackerConfig = Field(
        default_factory=MimirActivityTrackerConfig
    )

    frontend: MimirFrontendSettings = Field(default_factory=MimirFrontendSettings)

    multitenancy_enabled: bool = Field(default=True)

    common: MimirCommonConfig

    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        multitenancy_enabled: bool,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
    ) -> "MimirQueryFrontendFullConfig":
        """Create config from OculusSpec parameters."""
        return cls(
            namespace=namespace,
            multitenancy_enabled=multitenancy_enabled,
            frontend=MimirFrontendSettings(
                # In Mimir 3.0 with query-scheduler, address should not include port
                # or be omitted entirely for auto-detection
                query_stats_enabled=True,
                scheduler_address=(
                    f"mimir-query-scheduler.{namespace}."
                    f"svc.cluster.local:9095"
                ),
            ),
            common=MimirCommonConfig(
                storage=MimirStorageConfig(
                    backend="s3",
                    s3=MimirS3Config(
                        endpoint=s3_endpoint or "${S3_ENDPOINT}",
                        bucket_name=bucket_name or "${MIMIR_BUCKET_NAME:-mimir-data}",
                        region=s3_region or "${S3_REGION:-us-east-1}",
                    ),
                ),
            ),
        )

