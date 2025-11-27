"""Loki Query Frontend configuration."""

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
from oculus_operator.configs.loki.storage import LokiStorageConfig, LokiTSDBShipperConfig
from oculus_operator.configs.loki.limits import LokiLimitsConfig


class LokiQueryRangeSettings(BaseConfig):
    """Query range settings."""

    # Query range cache and parallelization
    align_queries_with_step: bool = Field(default=True)


class LokiFrontendSettings(BaseConfig):
    """Frontend settings."""

    # Frontend worker configuration
    compress_responses: bool = Field(default=True)
    # Compactor address for query filtering and deletes
    # Uses gRPC port 9095 for compactor communication
    tail_proxy_url: Optional[str] = Field(default=None)


class LokiQueryFrontendFullConfig(BaseConfig):
    """Complete Loki Query Frontend configuration."""

    # Metadata (not serialized)
    namespace: str = Field(..., exclude=True)

    # Component target
    target: Literal["query-frontend"] = "query-frontend"

    # Top-level settings
    auth_enabled: bool = Field(default=True)

    server: LokiServerConfig = Field(default_factory=LokiServerConfig)

    query_range: LokiQueryRangeSettings = Field(default_factory=LokiQueryRangeSettings)
    frontend: LokiFrontendSettings = Field(default_factory=LokiFrontendSettings)

    common: LokiCommonConfig

    schema_config: LokiSchemaConfig = Field(default_factory=LokiSchemaConfig.default_schema)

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
        s3_force_path_style: bool = True,
    ) -> "LokiQueryFrontendFullConfig":
        """Create config from OculusSpec parameters."""
        consul_host = f"consul.{namespace}.svc.cluster.local:8500"

        return cls(
            namespace=namespace,
            auth_enabled=auth_enabled,
            common=LokiCommonConfig(
                path_prefix="/loki",
                storage=LokiCommonStorageConfig(
                    s3=LokiS3StorageConfig(
                        endpoint=s3_endpoint or "${S3_ENDPOINT}",
                        bucketnames=bucket_name or "${LOKI_BUCKET_NAME:-loki-data}",
                        region=s3_region or "${S3_REGION:-us-east-1}",
                        s3forcepathstyle=s3_force_path_style,
                    ),
                ),
                replication_factor=3,
                ring=LokiRingConfig(
                    instance_addr="127.0.0.1",
                    kvstore=LokiKVStoreConfig(
                        store="consul",
                        consul=LokiConsulConfig(host=consul_host),
                    ),
                ),
                compactor_address=f"http://loki-compactor.{namespace}.svc.cluster.local:3100",
            ),
            storage_config=LokiStorageConfig(
                tsdb_shipper=LokiTSDBShipperConfig(
                    shared_store="s3",
                ),
            ),
            limits_config=LokiLimitsConfig(
                max_query_length="721h",
                max_query_parallelism=32,
                max_query_series=500,
            ),
        )

