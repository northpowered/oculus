"""Common Loki configuration models."""

from typing import Optional
from pydantic import Field
from oculus_operator.configs.base import BaseConfig, LogLevel


class LokiServerConfig(BaseConfig):
    """Loki server configuration."""

    http_listen_port: int = Field(default=3100, ge=1, le=65535)
    grpc_listen_port: int = Field(default=9096, ge=1, le=65535)
    log_level: LogLevel = Field(default=LogLevel.INFO)


class LokiConsulConfig(BaseConfig):
    """Consul configuration for Loki."""

    host: str = Field(...)
    http_client_timeout: str = Field(default="20s")
    consistent_reads: bool = Field(default=True)


class LokiKVStoreConfig(BaseConfig):
    """KV store configuration for Loki rings."""

    store: str = Field(default="consul")
    prefix: str = Field(default="loki/")
    consul: Optional[LokiConsulConfig] = Field(default=None)


class LokiRingConfig(BaseConfig):
    """Ring configuration for Loki."""

    # instance_addr is omitted to let Loki auto-detect the pod IP
    kvstore: LokiKVStoreConfig


class LokiS3StorageConfig(BaseConfig):
    """S3 storage configuration within common section."""

    endpoint: str = Field(default="${S3_ENDPOINT}")
    bucketnames: str = Field(default="${LOKI_BUCKET_NAME:-loki-data}")
    region: str = Field(default="${S3_REGION:-us-east-1}")
    s3forcepathstyle: bool = Field(default=True)
    insecure: bool = Field(default=True)


class LokiCommonStorageConfig(BaseConfig):
    """Storage configuration within common section."""

    s3: LokiS3StorageConfig


class LokiCommonConfig(BaseConfig):
    """Common configuration section for Loki."""

    path_prefix: str = Field(default="/loki")
    storage: LokiCommonStorageConfig
    replication_factor: int = Field(default=3, ge=1)
    ring: LokiRingConfig
    # Compactor address for query filtering and deletes
    compactor_address: Optional[str] = Field(default=None)

