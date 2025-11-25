"""Mimir Store Gateway configuration."""

from typing import Literal
from pydantic import Field
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.mimir.common import (
    MimirServerConfig,
    MimirActivityTrackerConfig,
    MimirKVStoreConfig,
    MimirConsulConfig,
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


class MimirStoreGatewayShardingRingConfig(BaseConfig):
    """Store gateway sharding ring configuration."""

    kvstore: MimirKVStoreConfig
    wait_stability_min_duration: str = Field(default="1m")
    replication_factor: int = Field(default=1, ge=1)


class MimirStoreGatewaySettings(BaseConfig):
    """Store gateway-specific settings."""

    sharding_ring: MimirStoreGatewayShardingRingConfig


class MimirStoreGatewayFullConfig(BaseConfig):
    """Complete Mimir Store Gateway configuration."""

    # Metadata
    namespace: str = Field(..., exclude=True)  # Used for computed fields, not serialized

    target: Literal["store-gateway"] = "store-gateway"

    server: MimirServerConfig = Field(default_factory=MimirServerConfig)
    activity_tracker: MimirActivityTrackerConfig = Field(
        default_factory=MimirActivityTrackerConfig
    )

    store_gateway: MimirStoreGatewaySettings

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
    ) -> "MimirStoreGatewayFullConfig":
        """Create config from OculusSpec parameters."""
        consul_host = f"consul.{namespace}.svc.cluster.local:8500"

        return cls(
            namespace=namespace,
            multitenancy_enabled=multitenancy_enabled,
            store_gateway=MimirStoreGatewaySettings(
                sharding_ring=MimirStoreGatewayShardingRingConfig(
                    kvstore=MimirKVStoreConfig(
                        store="consul",
                        consul=MimirConsulConfig(host=consul_host),
                    ),
                    wait_stability_min_duration="1m",
                    replication_factor=1,
                ),
            ),
            memberlist=MimirMemberlistConfig(
                node_name="mimir-store-gateway",
                randomize_node_name=True,
                abort_if_cluster_join_fails=False,
                bind_addr=["0.0.0.0"],
                bind_port=7946,
                join_members=[f"mimir-store-gateway.{namespace}.svc.cluster.local:7946"],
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
                max_cache_freshness="10m",
            ),
        )

