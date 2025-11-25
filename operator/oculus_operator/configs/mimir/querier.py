"""Mimir Querier configuration."""

from typing import Literal
from pydantic import Field
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.mimir.common import (
    MimirServerConfig,
    MimirActivityTrackerConfig,
    MimirMemberlistConfig,
)
from oculus_operator.configs.mimir.storage import (
    MimirCommonConfig,
    MimirS3Config,
    MimirStorageConfig,
    MimirBlocksStorageConfig,
    MimirBucketStoreConfig,
)
from oculus_operator.configs.mimir.limits import MimirLimitsConfig


class MimirQuerierSettings(BaseConfig):
    """Querier-specific settings."""

    max_concurrent: int = Field(default=16, ge=1)
    timeout: str = Field(default="2m")


class MimirGRPCClientConfig(BaseConfig):
    """gRPC client configuration."""

    max_send_msg_size: int = Field(default=104857600, ge=0)


class MimirFrontendWorkerConfig(BaseConfig):
    """Frontend worker configuration."""

    frontend_address: str = Field(...)
    parallelism: int = Field(default=4, ge=1)
    grpc_client_config: MimirGRPCClientConfig = Field(
        default_factory=lambda: MimirGRPCClientConfig(max_send_msg_size=104857600)
    )


class MimirQuerierFullConfig(BaseConfig):
    """Complete Mimir Querier configuration."""

    # Metadata
    namespace: str = Field(..., exclude=True)  # Used for computed fields, not serialized

    target: Literal["querier"] = "querier"

    server: MimirServerConfig = Field(default_factory=MimirServerConfig)
    activity_tracker: MimirActivityTrackerConfig = Field(
        default_factory=MimirActivityTrackerConfig
    )

    querier: MimirQuerierSettings = Field(default_factory=MimirQuerierSettings)

    frontend_worker: MimirFrontendWorkerConfig

    memberlist: MimirMemberlistConfig

    multitenancy_enabled: bool = Field(default=True)

    blocks_storage: MimirBlocksStorageConfig
    common: MimirCommonConfig
    limits: MimirLimitsConfig

    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        multitenancy_enabled: bool,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
    ) -> "MimirQuerierFullConfig":
        """Create config from OculusSpec parameters."""
        return cls(
            namespace=namespace,
            multitenancy_enabled=multitenancy_enabled,
            frontend_worker=MimirFrontendWorkerConfig(
                frontend_address=f"mimir-query-frontend.{namespace}.svc.cluster.local:9095",
                parallelism=4,
            ),
            memberlist=MimirMemberlistConfig(
                node_name="mimir-querier",
                randomize_node_name=True,
                abort_if_cluster_join_fails=False,
                bind_addr=["0.0.0.0"],
                bind_port=7946,
                join_members=[f"mimir-querier.{namespace}.svc.cluster.local:7946"],
            ),
            blocks_storage=MimirBlocksStorageConfig(
                backend="s3",
                bucket_store=MimirBucketStoreConfig(sync_dir="/data/tsdb-sync"),
                s3=MimirS3Config(
                    endpoint=s3_endpoint or "${S3_ENDPOINT}",
                    bucket_name=bucket_name or "${MIMIR_BUCKET_NAME:-mimir-data}",
                    region=s3_region or "${S3_REGION:-us-east-1}",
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
            limits=MimirLimitsConfig(
                max_query_parallelism=16,
                max_cache_freshness="10m",
            ),
        )

