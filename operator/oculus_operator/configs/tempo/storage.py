"""Tempo storage configuration models."""

from typing import Optional
from pydantic import Field, field_validator
from oculus_operator.configs.base import BaseConfig


class TempoS3Config(BaseConfig):
    """S3 configuration for Tempo."""

    bucket: str = Field(default="${TEMPO_BUCKET_NAME:-tempo-data}")
    endpoint: str = Field(default="${S3_ENDPOINT}")
    region: str = Field(default="${S3_REGION:-us-east-1}")
    insecure: bool = Field(default=True)
    # Force path style is typically needed for MinIO
    forcepathstyle: Optional[bool] = Field(default=None)


class TempoPoolConfig(BaseConfig):
    """Pool configuration for trace storage."""

    max_workers: int = Field(default=100, ge=1)
    queue_depth: int = Field(default=10000, ge=1)


class TempoBlockConfig(BaseConfig):
    """Block configuration for trace storage."""

    bloom_filter_false_positive: float = Field(default=0.05, gt=0, lt=1)

    @field_validator("bloom_filter_false_positive")
    @classmethod
    def validate_bloom_filter(cls, v: float) -> float:
        """Ensure bloom filter false positive rate is reasonable."""
        if v > 0.1:
            raise ValueError(
                "bloom_filter_false_positive should be <= 0.1 for good query performance"
            )
        return v


class TempoWALConfig(BaseConfig):
    """WAL (Write-Ahead Log) configuration."""

    path: str = Field(default="/var/tempo/wal")


class TempoLocalConfig(BaseConfig):
    """Local storage configuration."""

    path: str = Field(default="/var/tempo/blocks")


class TempoTraceStorageConfig(BaseConfig):
    """Trace storage configuration."""

    backend: str = Field(default="s3")
    s3: Optional[TempoS3Config] = Field(default=None)
    pool: TempoPoolConfig = Field(default_factory=TempoPoolConfig)
    block: TempoBlockConfig = Field(default_factory=TempoBlockConfig)
    wal: TempoWALConfig = Field(default_factory=TempoWALConfig)
    local: Optional[TempoLocalConfig] = Field(default=None)


class TempoStorageConfig(BaseConfig):
    """Top-level storage configuration."""

    trace: TempoTraceStorageConfig

