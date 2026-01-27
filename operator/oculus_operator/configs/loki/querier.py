"""Loki Querier configuration."""

from typing import Literal, Optional
from pydantic import Field
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.loki.common import (
    LokiServerConfig,
    LokiCommonConfig,
    LokiCommonStorageConfig,
    LokiS3StorageConfig,
    LokiRingConfig,
    LokiKVStoreConfig,
    LokiConsulConfig,
)
from oculus_operator.configs.loki.schema import LokiSchemaConfig
from oculus_operator.configs.loki.storage import (
    LokiStorageConfig,
    LokiTSDBShipperConfig,
    LokiFilesystemConfig,
)
from oculus_operator.configs.loki.limits import LokiLimitsConfig


class LokiQuerierSettings(BaseConfig):
    """Querier-specific settings."""

    # Querier engine configuration
    engine: Optional[dict] = Field(default=None)


class LokiFrontendWorkerConfig(BaseConfig):
    """Frontend worker configuration for Loki querier.

    Configures how queriers connect to the query-frontend.
    """

    # Address of query-frontend (used when no query-scheduler)
    frontend_address: Optional[str] = Field(default=None)
    # Number of parallel workers per query-frontend
    parallelism: int = Field(default=10, ge=1)
    # Whether to use scheduler-ring for service discovery
    scheduler_worker_concurrency: Optional[int] = Field(default=None)


class LokiQuerierFullConfig(BaseConfig):
    """Complete Loki Querier configuration."""

    # Metadata (not serialized)
    namespace: str = Field(..., exclude=True)

    # Component target
    target: Literal["querier"] = "querier"

    # Top-level settings
    auth_enabled: bool = Field(default=True)

    server: LokiServerConfig = Field(default_factory=LokiServerConfig)

    querier: LokiQuerierSettings = Field(default_factory=LokiQuerierSettings)

    # Frontend worker configuration
    frontend_worker: Optional[LokiFrontendWorkerConfig] = Field(
        default=None
    )

    common: LokiCommonConfig

    schema_config: LokiSchemaConfig = Field(
        default_factory=LokiSchemaConfig.default_schema
    )

    storage_config: LokiStorageConfig

    limits_config: LokiLimitsConfig

    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        auth_enabled: bool,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
        replicas: int = 3,
        s3_force_path_style: bool = True,
    ) -> "LokiQuerierFullConfig":
        """Create config from OculusSpec parameters."""
        consul_host = f"consul.{namespace}.svc.cluster.local:8500"

        return cls(
            namespace=namespace,
            auth_enabled=auth_enabled,
            # Configure frontend worker to connect to query-frontend
            frontend_worker=LokiFrontendWorkerConfig(
                frontend_address=(
                    f"loki-query-frontend.{namespace}."
                    f"svc.cluster.local:9096"
                ),
                parallelism=10,
            ),
            common=LokiCommonConfig(
                path_prefix="/loki",
                storage=LokiCommonStorageConfig(
                    s3=LokiS3StorageConfig(
                        endpoint=(
                            s3_endpoint or "${S3_ENDPOINT}"
                        ),
                        bucketnames=(
                            bucket_name or "${LOKI_BUCKET_NAME:-loki-data}"
                        ),
                        region=s3_region or "${S3_REGION:-us-east-1}",
                        s3forcepathstyle=s3_force_path_style,
                    ),
                ),
                replication_factor=replicas,
                ring=LokiRingConfig(
                    kvstore=LokiKVStoreConfig(
                        store="consul",
                        consul=LokiConsulConfig(host=consul_host),
                    ),
                ),
                compactor_address=(
                    f"http://loki-compactor.{namespace}."
                    f"svc.cluster.local:3100"
                ),
            ),
            storage_config=LokiStorageConfig(
                tsdb_shipper=LokiTSDBShipperConfig(
                    cache_ttl="24h",
                    query_ready_num_days=7,
                ),
                filesystem=LokiFilesystemConfig(
                    directory="/loki/chunks"
                ),
            ),
            limits_config=LokiLimitsConfig(
                max_query_length="721h",
                max_query_parallelism=32,
                max_query_series=500,
            ),
        )
