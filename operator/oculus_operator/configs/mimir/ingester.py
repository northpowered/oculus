"""Mimir Ingester configuration."""

from typing import Literal
from pydantic import Field
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.mimir.common import (
    MimirServerConfig,
    MimirActivityTrackerConfig,
    MimirRingConfig,
    MimirKVStoreConfig,
    MimirConsulConfig,
    MimirMemberlistConfig,
)
from oculus_operator.configs.mimir.storage import (
    MimirCommonConfig,
    MimirS3Config,
    MimirStorageConfig,
    MimirBlocksStorageConfig,
    MimirTSDBConfig,
    MimirBucketStoreConfig,
)
from oculus_operator.configs.mimir.limits import MimirLimitsConfig


class MimirIngesterSettings(BaseConfig):
    """Ingester-specific settings."""

    ring: MimirRingConfig


class MimirIngesterFullConfig(BaseConfig):
    """Complete Mimir Ingester configuration."""

    # Metadata
    namespace: str = Field(..., exclude=True)  # Used for computed fields, not serialized

    target: Literal["ingester"] = "ingester"

    server: MimirServerConfig = Field(default_factory=MimirServerConfig)
    activity_tracker: MimirActivityTrackerConfig = Field(
        default_factory=MimirActivityTrackerConfig
    )

    ingester: MimirIngesterSettings

    memberlist: MimirMemberlistConfig

    multitenancy_enabled: bool = Field(default=True)

    blocks_storage: MimirBlocksStorageConfig
    common: MimirCommonConfig
    limits: MimirLimitsConfig = Field(default_factory=MimirLimitsConfig)

    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        multitenancy_enabled: bool,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
        replicas: int = 3,
    ) -> "MimirIngesterFullConfig":
        """Create config from OculusSpec parameters."""
        consul_host = f"consul.{namespace}.svc.cluster.local:8500"

        return cls(
            namespace=namespace,
            multitenancy_enabled=multitenancy_enabled,
            ingester=MimirIngesterSettings(
                ring=MimirRingConfig(
                    kvstore=MimirKVStoreConfig(
                        store="consul",
                        consul=MimirConsulConfig(host=consul_host),
                    ),
                    heartbeat_period="15s",
                    heartbeat_timeout="1m",
                    replication_factor=replicas,
                    num_tokens=512,
                    final_sleep="0s",
                ),
            ),
            memberlist=MimirMemberlistConfig(
                node_name="mimir-ingester",
                randomize_node_name=True,
                abort_if_cluster_join_fails=False,
                bind_addr=["0.0.0.0"],
                bind_port=7946,
                join_members=[f"mimir-ingester.{namespace}.svc.cluster.local:7946"],
            ),
            blocks_storage=MimirBlocksStorageConfig(
                backend="s3",
                tsdb=MimirTSDBConfig(dir="/data"),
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
        )

