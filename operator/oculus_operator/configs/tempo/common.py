"""Common Tempo configuration models."""

from pydantic import Field
from oculus_operator.configs.base import BaseConfig, LogLevel


class TempoServerConfig(BaseConfig):
    """Tempo server configuration."""

    http_listen_port: int = Field(default=3200, ge=1, le=65535)
    grpc_listen_port: int = Field(default=9095, ge=1, le=65535)
    log_level: LogLevel = Field(default=LogLevel.INFO)


class TempoMemberlistConfig(BaseConfig):
    """Memberlist configuration for Tempo clustering."""

    join_members: list[str] = Field(default_factory=list)
    bind_port: int = Field(default=7946, ge=1, le=65535)

    @classmethod
    def for_namespace(cls, namespace: str) -> "TempoMemberlistConfig":
        """Create memberlist config with service names for namespace."""
        return cls(
            join_members=[
                f"tempo-distributor.{namespace}.svc.cluster.local:7946",
                f"tempo-ingester.{namespace}.svc.cluster.local:7946",
                f"tempo-querier.{namespace}.svc.cluster.local:7946",
                f"tempo-compactor.{namespace}.svc.cluster.local:7946",
            ],
            bind_port=7946,
        )

