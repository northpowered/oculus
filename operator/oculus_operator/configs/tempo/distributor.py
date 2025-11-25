"""Tempo Distributor configuration."""

from typing import Literal
from pydantic import Field
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.tempo.common import TempoServerConfig, TempoMemberlistConfig
from oculus_operator.configs.tempo.storage import (
    TempoStorageConfig,
    TempoTraceStorageConfig,
    TempoS3Config,
)
from oculus_operator.configs.tempo.receivers import TempoReceiversConfig
from oculus_operator.configs.tempo.metrics_generator import TempoMetricsGeneratorConfig


class TempoDistributorSettings(BaseConfig):
    """Distributor-specific settings."""

    receivers: TempoReceiversConfig = Field(default_factory=TempoReceiversConfig)


class TempoDistributorFullConfig(BaseConfig):
    """Complete Tempo Distributor configuration."""

    # Metadata (not serialized)
    namespace: str = Field(..., exclude=True)

    # Component target
    target: Literal["distributor"] = "distributor"

    # Top-level settings
    multitenancy_enabled: bool = Field(default=True)

    server: TempoServerConfig = Field(default_factory=TempoServerConfig)

    distributor: TempoDistributorSettings = Field(default_factory=TempoDistributorSettings)

    memberlist: TempoMemberlistConfig

    storage: TempoStorageConfig

    metrics_generator: TempoMetricsGeneratorConfig

    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
    ) -> "TempoDistributorFullConfig":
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
            metrics_generator=TempoMetricsGeneratorConfig.for_namespace(namespace),
        )

