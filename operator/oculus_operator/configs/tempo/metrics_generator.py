"""Tempo metrics generator configuration."""

from typing import Literal
from pydantic import Field
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.tempo.common import (
    TempoServerConfig,
    TempoMemberlistConfig,
)
from oculus_operator.configs.tempo.storage import (
    TempoStorageConfig,
    TempoTraceStorageConfig,
    TempoS3Config,
)


class TempoMetricsRemoteWriteConfig(BaseConfig):
    """Remote write configuration for metrics generator."""

    url: str = Field(...)
    send_exemplars: bool = Field(default=True)


class TempoMetricsProcessorStorageConfig(BaseConfig):
    """Storage configuration for metrics generator processor."""

    path: str = Field(default="/var/tempo/generator/wal")
    remote_write: list[TempoMetricsRemoteWriteConfig] = Field(default_factory=list)


class TempoMetricsProcessorConfig(BaseConfig):
    """Processor configuration for metrics generator."""

    storage: TempoMetricsProcessorStorageConfig = Field(
        default_factory=TempoMetricsProcessorStorageConfig
    )


class TempoMetricsRegistryConfig(BaseConfig):
    """Registry configuration for metrics generator."""

    external_labels: dict[str, str] = Field(default_factory=dict)


class TempoMetricsGeneratorSettings(BaseConfig):
    """Metrics generator settings."""

    registry: TempoMetricsRegistryConfig = Field(default_factory=TempoMetricsRegistryConfig)
    processor: TempoMetricsProcessorConfig = Field(
        default_factory=TempoMetricsProcessorConfig
    )


class TempoMetricsGeneratorConfig(BaseConfig):
    """Metrics generator configuration (used as part of other components)."""

    registry: TempoMetricsRegistryConfig = Field(default_factory=TempoMetricsRegistryConfig)
    storage: TempoMetricsProcessorStorageConfig = Field(
        default_factory=TempoMetricsProcessorStorageConfig
    )

    @classmethod
    def for_namespace(cls, namespace: str) -> "TempoMetricsGeneratorConfig":
        """Create metrics generator config for a namespace."""
        return cls(
            registry=TempoMetricsRegistryConfig(
                external_labels={
                    "source": "tempo",
                    "cluster": "oculus",
                }
            ),
            storage=TempoMetricsProcessorStorageConfig(
                path="/var/tempo/generator/wal",
                remote_write=[
                    TempoMetricsRemoteWriteConfig(
                        url=f"http://mimir-distributor.{namespace}.svc.cluster.local:8080/api/v1/push",
                        send_exemplars=True,
                    )
                ],
            ),
        )


class TempoMetricsGeneratorFullConfig(BaseConfig):
    """Complete Tempo Metrics Generator configuration."""

    namespace: str = Field(..., exclude=True)

    # Component target
    target: Literal["metrics-generator"] = "metrics-generator"

    # Top-level settings
    multitenancy_enabled: bool = Field(default=True)

    server: TempoServerConfig = Field(default_factory=TempoServerConfig)

    metrics_generator: TempoMetricsGeneratorSettings = Field(
        default_factory=TempoMetricsGeneratorSettings
    )

    memberlist: TempoMemberlistConfig

    storage: TempoStorageConfig

    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
    ) -> "TempoMetricsGeneratorFullConfig":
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
            metrics_generator=TempoMetricsGeneratorSettings(
                registry=TempoMetricsRegistryConfig(
                    external_labels={
                        "source": "tempo",
                        "cluster": "oculus",
                    }
                ),
                processor=TempoMetricsProcessorConfig(
                    storage=TempoMetricsProcessorStorageConfig(
                        path="/var/tempo/generator/wal",
                        remote_write=[
                            TempoMetricsRemoteWriteConfig(
                                url=f"http://mimir-distributor.{namespace}.svc.cluster.local:8080/api/v1/push",
                                send_exemplars=True,
                            )
                        ],
                    ),
                ),
            ),
        )

