"""Mimir Querier configuration."""

from typing import Literal
from pydantic import Field
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.mimir.common import (
    MimirServerConfig,
    MimirActivityTrackerConfig,
    MimirMemberlistConfig,
    MimirIngesterRingConfig,
    MimirKVStoreConfig,
    MimirConsulConfig,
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


class MimirIngesterRefConfig(BaseConfig):
    """Ingester reference config for Querier to find ingesters."""

    ring: MimirIngesterRingConfig


class MimirFrontendWorkerConfig(BaseConfig):
    """Frontend worker configuration for Mimir 3.0.
    
    In Mimir 3.0, queriers connect to the query-scheduler
    (not directly to query-frontend).
    """

    # Address of the query-scheduler
    scheduler_address: str = Field(...)


class MimirQuerierFullConfig(BaseConfig):
    """Complete Mimir Querier configuration."""

    # Metadata
    # Used for computed fields, not serialized
    namespace: str = Field(..., exclude=True)

    target: Literal["querier"] = "querier"

    server: MimirServerConfig = Field(default_factory=MimirServerConfig)
    activity_tracker: MimirActivityTrackerConfig = Field(
        default_factory=MimirActivityTrackerConfig
    )

    querier: MimirQuerierSettings = Field(
        default_factory=MimirQuerierSettings
    )

    # Mimir 3.0: Frontend worker to connect to query-scheduler
    frontend_worker: MimirFrontendWorkerConfig

    # Ingester ring config - querier uses this to find ingesters for recent data
    ingester: MimirIngesterRefConfig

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
        replicas: int = 3,
    ) -> "MimirQuerierFullConfig":
        """Create config from OculusSpec parameters."""
        consul_host = f"consul.{namespace}.svc.cluster.local:8500"

        return cls(
            namespace=namespace,
            multitenancy_enabled=multitenancy_enabled,
            querier=MimirQuerierSettings(
                max_concurrent=16,
                timeout="2m",
            ),
            frontend_worker=MimirFrontendWorkerConfig(
                scheduler_address=(
                    f"mimir-query-scheduler.{namespace}."
                    f"svc.cluster.local:9095"
                ),
            ),
            # Ingester ring config - querier uses this to find ingesters
            ingester=MimirIngesterRefConfig(
                ring=MimirIngesterRingConfig(
                    kvstore=MimirKVStoreConfig(
                        store="consul",
                        consul=MimirConsulConfig(host=consul_host),
                    ),
                    replication_factor=replicas,
                ),
            ),
            memberlist=MimirMemberlistConfig(
                node_name="mimir-querier",
                randomize_node_name=True,
                abort_if_cluster_join_fails=False,
                bind_addr=["0.0.0.0"],
                bind_port=7946,
                join_members=[
                    f"mimir-querier.{namespace}.svc.cluster.local:7946"
                ],
            ),
            blocks_storage=MimirBlocksStorageConfig(
                backend="s3",
                bucket_store=MimirBucketStoreConfig(
                    sync_dir="/data/tsdb-sync"
                ),
                s3=MimirS3Config(
                    endpoint=s3_endpoint or "${S3_ENDPOINT}",
                    bucket_name=(
                        bucket_name or "${MIMIR_BUCKET_NAME:-mimir-data}"
                    ),
                    region=s3_region or "${S3_REGION:-us-east-1}",
                ),
            ),
            common=MimirCommonConfig(
                storage=MimirStorageConfig(
                    backend="s3",
                    s3=MimirS3Config(
                        endpoint=s3_endpoint or "${S3_ENDPOINT}",
                        bucket_name=(
                            bucket_name or "${MIMIR_BUCKET_NAME:-mimir-data}"
                        ),
                        region=s3_region or "${S3_REGION:-us-east-1}",
                    ),
                ),
            ),
            limits=MimirLimitsConfig(
                max_query_parallelism=16,
                max_cache_freshness="10m",
            ),
        )
