"""Common Mimir configuration models."""

from typing import Optional
from pydantic import Field
from oculus_operator.configs.base import BaseConfig, LogLevel


class MimirServerConfig(BaseConfig):
    """Mimir server configuration."""

    http_listen_port: int = Field(default=8080, ge=1, le=65535)
    grpc_listen_port: int = Field(default=9095, ge=1, le=65535)
    log_level: LogLevel = Field(default=LogLevel.INFO)
    http_listen_address: Optional[str] = Field(default=None)
    grpc_listen_address: Optional[str] = Field(default=None)


class MimirActivityTrackerConfig(BaseConfig):
    """Mimir activity tracker configuration."""

    filepath: str = Field(default="/tmp/metrics-activity.log")
    max_entries: int = Field(default=1024, ge=0)


class MimirConsulConfig(BaseConfig):
    """Consul KV store configuration for Mimir."""

    host: str = Field(...)  # Required
    http_client_timeout: str = Field(default="20s")
    consistent_reads: bool = Field(default=True)


class MimirKVStoreConfig(BaseConfig):
    """KV store configuration for Mimir rings."""

    store: str = Field(default="consul")  # consul, etcd, memberlist
    prefix: str = Field(default="mimir/")
    consul: Optional[MimirConsulConfig] = Field(default=None)


class MimirDistributorRingConfig(BaseConfig):
    """Ring configuration for Mimir Distributor.
    
    NOTE: Distributor ring does NOT support replication_factor, num_tokens, final_sleep.
    These are ingester-specific settings.
    """
    kvstore: MimirKVStoreConfig
    heartbeat_period: str = Field(default="15s")
    heartbeat_timeout: str = Field(default="1m")


class MimirIngesterRingConfig(BaseConfig):
    """Ring configuration for Mimir Ingester.
    
    Ingester ring supports the full set of ring configuration options.
    """
    kvstore: MimirKVStoreConfig
    heartbeat_period: str = Field(default="15s")
    heartbeat_timeout: str = Field(default="1m")
    replication_factor: int = Field(default=1, ge=1)  # Changed from 3 to 1 for dev
    num_tokens: int = Field(default=512, ge=1)
    final_sleep: str = Field(default="0s")


# Keep MimirRingConfig as alias for backward compatibility during migration
MimirRingConfig = MimirIngesterRingConfig


class MimirMemberlistConfig(BaseConfig):
    """Memberlist configuration for Mimir."""

    node_name: str = Field(...)
    randomize_node_name: bool = Field(default=True)
    abort_if_cluster_join_fails: bool = Field(default=False)
    bind_addr: list[str] = Field(default_factory=lambda: ["0.0.0.0"])
    bind_port: int = Field(default=7946)
    join_members: list[str] = Field(default_factory=list)

