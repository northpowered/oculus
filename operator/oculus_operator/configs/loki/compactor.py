"""Loki Compactor configuration."""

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


class LokiCompactorSettings(BaseConfig):
    """Compactor-specific settings."""

    working_directory: str = Field(default="/loki/compactor")
    shared_store: str = Field(default="s3")
    compaction_interval: str = Field(default="10m")
    retention_enabled: bool = Field(default=True)
    retention_delete_delay: str = Field(default="2h")
    retention_delete_worker_count: int = Field(default=150, ge=1)


class LokiCompactorFullConfig(BaseConfig):
    """Complete Loki Compactor configuration."""

    # Metadata (not serialized)
    namespace: str = Field(..., exclude=True)

    # Component target
    target: Literal["compactor"] = "compactor"

    # Top-level settings
    auth_enabled: bool = Field(default=True)

    server: LokiServerConfig = Field(default_factory=LokiServerConfig)

    common: LokiCommonConfig

    schema_config: LokiSchemaConfig = Field(default_factory=LokiSchemaConfig.default_schema)

    storage_config: LokiStorageConfig

    compactor: LokiCompactorSettings = Field(default_factory=LokiCompactorSettings)

    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        auth_enabled: bool,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
        s3_force_path_style: bool = True,
    ) -> "LokiCompactorFullConfig":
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
                ),
                filesystem=LokiFilesystemConfig(directory="/loki/chunks"),
            ),
        )

