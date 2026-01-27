"""Consul server configuration models."""

from typing import Optional, List, Literal
from pydantic import Field, field_validator, model_validator
from typing_extensions import Self
from oculus_operator.configs.base import BaseConfig
import json


class ConsulPortsConfig(BaseConfig):
    """Consul port configuration."""

    grpc: int = Field(default=8502, ge=1, le=65535)
    http: int = Field(default=8500, ge=1, le=65535)
    dns: int = Field(default=8600, ge=1, le=65535)
    server: int = Field(default=8300, ge=1, le=65535)
    serf_lan: int = Field(default=8301, ge=1, le=65535)
    serf_wan: int = Field(default=8302, ge=1, le=65535)

    @model_validator(mode="after")
    def validate_unique_ports(self) -> Self:
        """Ensure all ports are unique."""
        ports = [
            self.grpc, self.http, self.dns,
            self.server, self.serf_lan, self.serf_wan
        ]
        if len(ports) != len(set(ports)):
            raise ValueError("All Consul ports must be unique")
        return self


class ConsulUIConfig(BaseConfig):
    """Consul UI configuration."""

    enabled: bool = Field(default=True)
    content_path: Optional[str] = Field(default=None, alias="content_path")


class ConsulConnectConfig(BaseConfig):
    """Consul Connect (service mesh) configuration."""

    enabled: bool = Field(default=True)


class ConsulACLConfig(BaseConfig):
    """Consul ACL configuration."""

    enabled: bool = Field(default=False)
    default_policy: Literal["allow", "deny"] = Field(default="allow")
    enable_token_persistence: bool = Field(default=False)

    @model_validator(mode="after")
    def validate_policy_when_enabled(self) -> Self:
        """Warn if ACL enabled with allow default policy."""
        if self.enabled and self.default_policy == "allow":
            import warnings
            warnings.warn(
                "ACL enabled with default_policy='allow' provides "
                "no security. Consider using default_policy='deny' "
                "for production."
            )
        return self


class ConsulTelemetryConfig(BaseConfig):
    """Consul telemetry configuration."""

    prometheus_retention_time: str = Field(default="60s")
    disable_hostname: bool = Field(default=True)


class ConsulPerformanceConfig(BaseConfig):
    """Consul performance tuning configuration."""

    raft_multiplier: int = Field(default=1, ge=1, le=10)


class ConsulAutopilotConfig(BaseConfig):
    """Consul Autopilot configuration for cluster stability."""

    cleanup_dead_servers: bool = Field(
        default=True,
        description="Automatically remove dead servers from cluster"
    )
    last_contact_threshold: str = Field(
        default="200ms",
        description="Max time without leader contact before server unhealthy"
    )
    max_trailing_logs: int = Field(
        default=250,
        ge=0,
        description="Max log entries a server can trail before unhealthy"
    )
    server_stabilization_time: str = Field(
        default="10s",
        description="Min time a server must be stable before promotion"
    )


class ConsulServerConfig(BaseConfig):
    """Complete Consul server configuration."""

    # Metadata (not serialized)
    namespace: str = Field(..., exclude=True)

    # Core settings
    datacenter: str = Field(default="oculus")
    data_dir: str = Field(default="/consul/data")
    log_level: str = Field(default="INFO")
    server: bool = Field(default=True)

    # Networking
    client_addr: str = Field(default="0.0.0.0")
    bind_addr: str = Field(default="0.0.0.0")

    # Cluster settings
    bootstrap_expect: int = Field(default=3, ge=1, le=9)
    retry_join: List[str] = Field(default_factory=list)

    # Feature configurations
    ui_config: ConsulUIConfig = Field(
        default_factory=ConsulUIConfig,
        alias="ui_config"
    )
    connect: ConsulConnectConfig = Field(
        default_factory=ConsulConnectConfig
    )
    ports: ConsulPortsConfig = Field(default_factory=ConsulPortsConfig)
    acl: ConsulACLConfig = Field(default_factory=ConsulACLConfig)
    telemetry: Optional[ConsulTelemetryConfig] = Field(default=None)
    performance: Optional[ConsulPerformanceConfig] = Field(default=None)
    autopilot: Optional[ConsulAutopilotConfig] = Field(default=None)

    # Additional settings
    leave_on_terminate: bool = Field(default=False)
    skip_leave_on_interrupt: bool = Field(default=True)
    rejoin_after_leave: bool = Field(default=True)
    server_rejoin_age_max: str = Field(
        default="720h",  # 30 days instead of default 7 days (168h)
        description="Maximum age for stale server to rejoin cluster"
    )

    @field_validator("bootstrap_expect")
    @classmethod
    def validate_bootstrap_expect(cls, v: int) -> int:
        """Validate bootstrap_expect for quorum."""
        if v > 1 and v % 2 == 0:
            import warnings
            warnings.warn(
                f"bootstrap_expect of {v} is even. "
                f"Consider using odd numbers (3, 5, 7) for proper quorum."
            )
        return v

    @model_validator(mode="after")
    def validate_retry_join_matches_bootstrap(self) -> Self:
        """Ensure retry_join has enough members for bootstrap."""
        if len(self.retry_join) < self.bootstrap_expect:
            import warnings
            warnings.warn(
                f"retry_join has {len(self.retry_join)} members but "
                f"bootstrap_expect is {self.bootstrap_expect}. "
                f"Cluster may not form properly."
            )
        return self

    def to_json(self) -> str:
        """Serialize to JSON format for Consul config file."""
        return json.dumps(
            self.model_dump(
                exclude_none=True,
                by_alias=False,
                exclude={"namespace"}
            ),
            indent=2
        )

    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        replicas: int = 3,  # Default to 3 for proper quorum (use 1 for dev if needed)
        datacenter: str = "oculus",
        acl_enabled: bool = False,
        enable_telemetry: bool = True,
        enable_autopilot: bool = True,
    ) -> "ConsulServerConfig":
        """Create config from OculusSpec parameters.
        
        Args:
            namespace: Kubernetes namespace
            replicas: Number of Consul server replicas (default 3 for quorum; use 1 for dev)
            datacenter: Consul datacenter name
            acl_enabled: Enable ACL
            enable_telemetry: Enable Prometheus telemetry
            enable_autopilot: Enable Autopilot for cluster stability
        """
        # Build retry_join list using headless service DNS
        retry_join = [
            f"consul-{i}.consul-headless.{namespace}.svc.cluster.local"
            for i in range(replicas)
        ]

        # Build telemetry config
        telemetry = None
        if enable_telemetry:
            telemetry = ConsulTelemetryConfig(
                prometheus_retention_time="60s",
                disable_hostname=True,
            )

        # Build autopilot config
        autopilot = None
        if enable_autopilot:
            autopilot = ConsulAutopilotConfig(
                cleanup_dead_servers=True,
                last_contact_threshold="200ms",
                max_trailing_logs=250,
                server_stabilization_time="10s",
            )

        return cls(
            namespace=namespace,
            datacenter=datacenter,
            data_dir="/consul/data",
            log_level="INFO",
            server=True,
            client_addr="0.0.0.0",
            bind_addr="0.0.0.0",
            bootstrap_expect=replicas,
            retry_join=retry_join,
            ui_config=ConsulUIConfig(enabled=True),
            connect=ConsulConnectConfig(enabled=True),
            ports=ConsulPortsConfig(),
            acl=ConsulACLConfig(enabled=acl_enabled),
            telemetry=telemetry,
            autopilot=autopilot,
            server_rejoin_age_max="720h",
        )

