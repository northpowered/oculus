"""Mimir Compactor configuration."""

from typing import Literal
from pydantic import Field
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.mimir.common import (
    MimirServerConfig,
    MimirActivityTrackerConfig,
    MimirKVStoreConfig,
    MimirConsulConfig,
)
from oculus_operator.configs.mimir.storage import (
    MimirCommonConfig,
    MimirS3Config,
    MimirStorageConfig,
    MimirBlocksStorageConfig,
)
from oculus_operator.configs.mimir.limits import MimirLimitsConfig


class MimirCompactorShardingRingConfig(BaseConfig):
    """Compactor sharding ring configuration."""

    kvstore: MimirKVStoreConfig
    heartbeat_period: str = Field(default="15s")
    heartbeat_timeout: str = Field(default="1m")
    wait_stability_min_duration: str = Field(default="1m")


class MimirCompactorSettings(BaseConfig):
    """Compactor-specific settings."""

    sharding_ring: MimirCompactorShardingRingConfig
    data_dir: str = Field(default="/data/compactor")
    compaction_interval: str = Field(default="15m")
    cleanup_interval: str = Field(default="15m")
    tenant_cleanup_delay: str = Field(default="0s")


class MimirCompactorFullConfig(BaseConfig):
    """Complete Mimir Compactor configuration."""

    # Metadata
    namespace: str = Field(..., exclude=True)  # Used for computed fields, not serialized

    target: Literal["compactor"] = "compactor"

    server: MimirServerConfig = Field(default_factory=MimirServerConfig)
    activity_tracker: MimirActivityTrackerConfig = Field(
        default_factory=MimirActivityTrackerConfig
    )

    compactor: MimirCompactorSettings

    multitenancy_enabled: bool = Field(default=True)

    blocks_storage: MimirBlocksStorageConfig

    limits: MimirLimitsConfig

    common: MimirCommonConfig

    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        multitenancy_enabled: bool,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
    ) -> "MimirCompactorFullConfig":
        """Create config from OculusSpec parameters."""
        consul_host = f"consul.{namespace}.svc.cluster.local:8500"

        return cls(
            namespace=namespace,
            multitenancy_enabled=multitenancy_enabled,
            compactor=MimirCompactorSettings(
                sharding_ring=MimirCompactorShardingRingConfig(
                    kvstore=MimirKVStoreConfig(
                        store="consul",
                        consul=MimirConsulConfig(host=consul_host),
                    ),
                    heartbeat_period="15s",
                    heartbeat_timeout="1m",
                    wait_stability_min_duration="1m",
                ),
                data_dir="/data/compactor",
                compaction_interval="15m",
                cleanup_interval="15m",
                tenant_cleanup_delay="0s",
            ),
            blocks_storage=MimirBlocksStorageConfig(
                backend="s3",
                s3=MimirS3Config(
                    endpoint=s3_endpoint or "${S3_ENDPOINT}",
                    bucket_name=bucket_name or "${MIMIR_BUCKET_NAME:-mimir-data}",
                    region=s3_region or "${S3_REGION:-us-east-1}",
                ),
            ),
            limits=MimirLimitsConfig(
                compactor_blocks_retention_period="24h",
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

