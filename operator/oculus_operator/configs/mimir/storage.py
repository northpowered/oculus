"""Mimir storage configuration models."""

from typing import Optional
from pydantic import Field
from oculus_operator.configs.base import BaseConfig


class MimirS3Config(BaseConfig):
    """S3 storage configuration for Mimir."""

    endpoint: str = Field(default="${S3_ENDPOINT}")
    bucket_name: str = Field(default="${MIMIR_BUCKET_NAME:-mimir-data}")
    region: str = Field(default="${S3_REGION:-us-east-1}")
    insecure: bool = Field(default=True)
    # Access credentials should come from environment variables
    # access_key_id and secret_access_key are NOT included in config file


class MimirStorageConfig(BaseConfig):
    """Common storage configuration."""

    backend: str = Field(default="s3")
    s3: MimirS3Config


class MimirCommonConfig(BaseConfig):
    """Common configuration section."""

    storage: MimirStorageConfig


class MimirTSDBConfig(BaseConfig):
    """TSDB configuration for ingesters."""

    dir: str = Field(default="/data", alias="dir")


class MimirBucketStoreConfig(BaseConfig):
    """Bucket store configuration."""

    sync_dir: str = Field(default="/data/tsdb-sync")


class MimirBlocksStorageConfig(BaseConfig):
    """Blocks storage configuration."""

    backend: str = Field(default="s3")
    s3: Optional[MimirS3Config] = Field(default=None)
    tsdb: Optional[MimirTSDBConfig] = Field(default=None)
    bucket_store: Optional[MimirBucketStoreConfig] = Field(default=None)

