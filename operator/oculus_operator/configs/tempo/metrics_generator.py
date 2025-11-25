"""Tempo metrics generator configuration."""

from pydantic import Field
from oculus_operator.configs.base import BaseConfig


class TempoMetricsRemoteWriteConfig(BaseConfig):
    """Remote write configuration for metrics generator."""

    url: str = Field(...)
    send_exemplars: bool = Field(default=True)


class TempoMetricsStorageConfig(BaseConfig):
    """Storage configuration for metrics generator."""

    path: str = Field(default="/var/tempo/generator/wal")
    remote_write: list[TempoMetricsRemoteWriteConfig] = Field(default_factory=list)


class TempoMetricsRegistryConfig(BaseConfig):
    """Registry configuration for metrics generator."""

    external_labels: dict[str, str] = Field(default_factory=dict)


class TempoMetricsGeneratorConfig(BaseConfig):
    """Metrics generator configuration."""

    registry: TempoMetricsRegistryConfig = Field(default_factory=TempoMetricsRegistryConfig)
    storage: TempoMetricsStorageConfig = Field(default_factory=TempoMetricsStorageConfig)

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
            storage=TempoMetricsStorageConfig(
                path="/var/tempo/generator/wal",
                remote_write=[
                    TempoMetricsRemoteWriteConfig(
                        url=f"http://mimir-distributor.{namespace}.svc.cluster.local:8080/api/v1/push",
                        send_exemplars=True,
                    )
                ],
            ),
        )

