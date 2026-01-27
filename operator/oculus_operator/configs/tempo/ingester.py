"""Tempo Ingester configuration."""

from typing import Literal
from pydantic import Field, field_validator
import re
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.tempo.common import TempoServerConfig, TempoMemberlistConfig
from oculus_operator.configs.tempo.storage import (
    TempoStorageConfig,
    TempoTraceStorageConfig,
    TempoS3Config,
)


class TempoIngesterSettings(BaseConfig):
    """Ingester-specific settings."""

    max_block_duration: str = Field(default="5m")
    max_block_bytes: int = Field(default=1073741824, ge=1)  # 1GB
    trace_idle_period: str = Field(default="10s")
    flush_check_period: str = Field(default="10s")
    concurrent_flushes: int = Field(default=4, ge=1)

    @field_validator("max_block_duration")
    @classmethod
    def validate_block_duration(cls, v: str) -> str:
        """Warn if block duration is too short."""
        match = re.match(r"(\d+)([smh])", v)
        if match:
            value, unit = int(match.group(1)), match.group(2)
            minutes = value * (60 if unit == "h" else 1 if unit == "m" else 1 / 60)
            if minutes < 5:
                raise ValueError(
                    "max_block_duration should be at least 5m to avoid excessive block creation"
                )
        return v


class TempoIngesterFullConfig(BaseConfig):
    """Complete Tempo Ingester configuration."""

    namespace: str = Field(..., exclude=True)

    # Component target
    target: Literal["ingester"] = "ingester"

    # Top-level settings
    multitenancy_enabled: bool = Field(default=True)

    server: TempoServerConfig = Field(default_factory=TempoServerConfig)

    ingester: TempoIngesterSettings = Field(default_factory=TempoIngesterSettings)

    memberlist: TempoMemberlistConfig

    storage: TempoStorageConfig

    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
    ) -> "TempoIngesterFullConfig":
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

