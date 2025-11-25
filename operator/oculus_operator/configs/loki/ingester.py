"""Loki Ingester configuration."""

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


class LokiIngesterSettings(BaseConfig):
    """Ingester-specific settings."""

    # Ingester lifecycle management
    lifecycler: Optional[dict] = Field(default=None)


class LokiIngesterFullConfig(BaseConfig):
    """Complete Loki Ingester configuration."""

    # Metadata (not serialized)
    namespace: str = Field(..., exclude=True)

    # Component target
    target: Literal["ingester"] = "ingester"

    # Top-level settings
    auth_enabled: bool = Field(default=True)

    server: LokiServerConfig = Field(default_factory=LokiServerConfig)

    ingester: LokiIngesterSettings = Field(default_factory=LokiIngesterSettings)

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
    ) -> "LokiIngesterFullConfig":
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
            ),
            storage_config=LokiStorageConfig(
                tsdb_shipper=LokiTSDBShipperConfig(
                    cache_ttl="24h",
                    query_ready_num_days=7,
                ),
                filesystem=LokiFilesystemConfig(directory="/loki/chunks"),
            ),
            limits_config=LokiLimitsConfig(
                max_streams_per_user=10000,
                max_line_size="256KB",
            ),
        )

