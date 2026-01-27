"""Tempo Compactor configuration."""

from typing import Literal
from pydantic import Field
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.tempo.common import TempoServerConfig, TempoMemberlistConfig
from oculus_operator.configs.tempo.storage import (
    TempoStorageConfig,
    TempoTraceStorageConfig,
    TempoS3Config,
)


class TempoCompactionSettings(BaseConfig):
    """Compaction settings for compactor."""

    block_retention: str = Field(default="336h")  # 14 days
    compacted_block_retention: str = Field(default="1h")
    retention_concurrency: int = Field(default=10, ge=1)
    max_compaction_objects: int = Field(default=1000000, ge=1)
    max_block_bytes: int = Field(default=1073741824, ge=1)  # 1GB


class TempoCompactorSettings(BaseConfig):
    """Compactor-specific settings."""

    compaction: TempoCompactionSettings = Field(default_factory=TempoCompactionSettings)


class TempoCompactorFullConfig(BaseConfig):
    """Complete Tempo Compactor configuration."""

    namespace: str = Field(..., exclude=True)

    # Component target
    target: Literal["compactor"] = "compactor"

    # Top-level settings
    multitenancy_enabled: bool = Field(default=True)

    server: TempoServerConfig = Field(default_factory=TempoServerConfig)

    compactor: TempoCompactorSettings = Field(default_factory=TempoCompactorSettings)

    memberlist: TempoMemberlistConfig

    storage: TempoStorageConfig

    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
    ) -> "TempoCompactorFullConfig":
        """Create config from OculusSpec parameters."""
        return cls(
            namespace=namespace,
            memberlist=TempoMemberlistConfig.for_namespace(namespace),
            storage=TempoStorageConfig(
                trace=TempoTraceStorageConfig(
                    backend="s3",
                    s3=TempoS3Config(
                        bucket=bucket_name or "${TEMPO_BUCKET_NAME:-tempo-data}",
                        endpoint=s3_endpoint or "${S3_ENDPOINT}",
                        region=s3_region or "${S3_REGION:-us-east-1}",
                    ),
                ),
            ),
        )

