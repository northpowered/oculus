"""Loki storage configuration models."""

from typing import Optional
from pydantic import Field
from oculus_operator.configs.base import BaseConfig


class LokiS3Config(BaseConfig):
    """S3 configuration for Loki storage_config (alternative representation)."""

    endpoint: str = Field(default="${S3_ENDPOINT}")
    bucketnames: str = Field(default="${LOKI_BUCKET_NAME:-loki-data}")
    region: str = Field(default="${S3_REGION:-us-east-1}")
    s3forcepathstyle: bool = Field(default=True)
    insecure: bool = Field(default=True)


class LokiTSDBShipperConfig(BaseConfig):
    """TSDB shipper configuration."""

    active_index_directory: str = Field(default="/loki/tsdb-index")
    cache_location: str = Field(default="/loki/tsdb-cache")
    cache_ttl: Optional[str] = Field(default=None)
    query_ready_num_days: Optional[int] = Field(default=None)
    shared_store: Optional[str] = Field(default=None)


class LokiFilesystemConfig(BaseConfig):
    """Filesystem storage configuration."""

    directory: str = Field(default="/loki/chunks")


class LokiStorageConfig(BaseConfig):
    """Storage configuration for Loki."""

    tsdb_shipper: LokiTSDBShipperConfig = Field(default_factory=LokiTSDBShipperConfig)
    filesystem: Optional[LokiFilesystemConfig] = Field(default=None)

