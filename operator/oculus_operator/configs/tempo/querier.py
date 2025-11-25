"""Tempo Querier configuration."""

from typing import Literal
from pydantic import Field
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.tempo.common import TempoServerConfig, TempoMemberlistConfig
from oculus_operator.configs.tempo.storage import (
    TempoStorageConfig,
    TempoTraceStorageConfig,
    TempoS3Config,
)


class TempoQuerierSettings(BaseConfig):
    """Querier-specific settings."""

    max_concurrent_queries: int = Field(default=20, ge=1)


class TempoQuerierFullConfig(BaseConfig):
    """Complete Tempo Querier configuration."""

    namespace: str = Field(..., exclude=True)

    # Component target
    target: Literal["querier"] = "querier"

    # Top-level settings
    multitenancy_enabled: bool = Field(default=True)

    server: TempoServerConfig = Field(default_factory=TempoServerConfig)

    querier: TempoQuerierSettings = Field(default_factory=TempoQuerierSettings)

    memberlist: TempoMemberlistConfig

    storage: TempoStorageConfig

    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
    ) -> "TempoQuerierFullConfig":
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

