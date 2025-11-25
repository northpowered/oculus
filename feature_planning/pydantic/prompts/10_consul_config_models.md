# Prompt 10: Consul Configuration Pydantic Models

## Objective

Create comprehensive Pydantic models for HashiCorp Consul configuration, which is used as the KV store for Mimir, Loki, and Tempo ring membership.

## Context

The oculus-operator deploys Consul as a StatefulSet for distributed state management. The current implementation uses dictionary-building in `templates/consul_config.py`. We need to create Pydantic models that:
1. Model Consul server configuration
2. Provide proper validation for port configurations
3. Support dynamic retry_join configuration based on namespace

## Reference Documentation

- Consul Configuration: https://developer.hashicorp.com/consul/docs/agent/config
- Consul Configuration Reference: https://developer.hashicorp.com/consul/docs/agent/config/config-files

## Prerequisites

- Complete Prompts 01-09 (base infrastructure, testing, and Traefik)
- Review current `templates/consul_config.py` for existing logic

## Files to Create

### 1. `oculus_operator/configs/consul/__init__.py`

```python
"""Consul configuration models."""

from oculus_operator.configs.consul.server import (
    ConsulPortsConfig,
    ConsulUIConfig,
    ConsulConnectConfig,
    ConsulACLConfig,
    ConsulTelemetryConfig,
    ConsulServerConfig,
)

__all__ = [
    "ConsulPortsConfig",
    "ConsulUIConfig",
    "ConsulConnectConfig",
    "ConsulACLConfig",
    "ConsulTelemetryConfig",
    "ConsulServerConfig",
]
```

### 2. `oculus_operator/configs/consul/server.py`

```python
"""Consul server configuration models."""

from typing import Optional, List, Literal
from pydantic import Field, field_validator, model_validator
from typing_extensions import Self
from oculus_operator.configs.base import BaseConfig, LogLevel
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
                "ACL enabled with default_policy='allow' provides no security. "
                "Consider using default_policy='deny' for production."
            )
        return self


class ConsulTelemetryConfig(BaseConfig):
    """Consul telemetry configuration."""
    
    prometheus_retention_time: str = Field(default="60s")
    disable_hostname: bool = Field(default=True)


class ConsulPerformanceConfig(BaseConfig):
    """Consul performance tuning configuration."""
    
    raft_multiplier: int = Field(default=1, ge=1, le=10)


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
    connect: ConsulConnectConfig = Field(default_factory=ConsulConnectConfig)
    ports: ConsulPortsConfig = Field(default_factory=ConsulPortsConfig)
    acl: ConsulACLConfig = Field(default_factory=ConsulACLConfig)
    telemetry: Optional[ConsulTelemetryConfig] = Field(default=None)
    performance: Optional[ConsulPerformanceConfig] = Field(default=None)
    
    # Additional settings
    leave_on_terminate: bool = Field(default=False)
    skip_leave_on_interrupt: bool = Field(default=True)
    rejoin_after_leave: bool = Field(default=True)
    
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
            self.model_dump(exclude_none=True, by_alias=False, exclude={"namespace"}),
            indent=2
        )
    
    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        replicas: int = 3,
        datacenter: str = "oculus",
        acl_enabled: bool = False,
        enable_telemetry: bool = True,
    ) -> "ConsulServerConfig":
        """Create config from OculusSpec parameters."""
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
        )
```

### 3. Update `oculus_operator/renderers/consul_renderer.py`

```python
"""Consul configuration renderer."""

from typing import Literal
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.configs.consul import ConsulServerConfig


ConsulComponent = Literal["server"]


class ConsulRenderer(ConfigRenderer):
    """Renderer for Consul configurations."""
    
    def render(self, component: ConsulComponent) -> str:
        """Render Consul configuration."""
        match component:
            case "server":
                return self._render_server()
            case _:
                raise ValueError(f"Unknown Consul component: {component}")
    
    def _render_server(self) -> str:
        """Render Consul server configuration."""
        # Get replicas from minio config (Consul typically matches MinIO)
        replicas = 3
        if self.spec.minio and hasattr(self.spec.minio, "replicas"):
            replicas = self.spec.minio.replicas
        
        config = ConsulServerConfig.from_oculus_spec(
            namespace=self.namespace,
            replicas=replicas,
            datacenter="oculus",
            acl_enabled=False,
            enable_telemetry=True,
        )
        
        return config.to_json()
```

### 4. Update `oculus_operator/renderers/__init__.py`

Add Consul and Traefik renderers:

```python
"""Configuration renderers for observability components."""

from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.renderers.mimir_renderer import MimirRenderer
from oculus_operator.renderers.loki_renderer import LokiRenderer
from oculus_operator.renderers.tempo_renderer import TempoRenderer
from oculus_operator.renderers.grafana_renderer import GrafanaRenderer
from oculus_operator.renderers.traefik_renderer import TraefikRenderer
from oculus_operator.renderers.consul_renderer import ConsulRenderer

__all__ = [
    "ConfigRenderer",
    "MimirRenderer",
    "LokiRenderer",
    "TempoRenderer",
    "GrafanaRenderer",
    "TraefikRenderer",
    "ConsulRenderer",
]
```

## Validation Steps

1. **Run Type Checks**:
```bash
mypy oculus_operator/configs/consul/
```

2. **Create Unit Tests** in `tests/test_configs/test_consul_configs.py`:

```python
import pytest
import json
from pydantic import ValidationError
from oculus_operator.configs.consul import (
    ConsulServerConfig,
    ConsulPortsConfig,
    ConsulACLConfig,
)


class TestConsulServerConfig:
    def test_from_oculus_spec(self):
        config = ConsulServerConfig.from_oculus_spec(
            namespace="oculus",
            replicas=3,
        )
        
        assert config.datacenter == "oculus"
        assert config.bootstrap_expect == 3
        assert len(config.retry_join) == 3
        assert "consul-0.consul-headless.oculus" in config.retry_join[0]
    
    def test_to_json(self):
        config = ConsulServerConfig.from_oculus_spec(
            namespace="oculus",
            replicas=3,
        )
        
        json_output = config.to_json()
        parsed = json.loads(json_output)
        
        assert parsed["datacenter"] == "oculus"
        assert parsed["server"] is True
        assert parsed["bootstrap_expect"] == 3
        assert "ports" in parsed
        assert parsed["ports"]["http"] == 8500
    
    def test_retry_join_uses_namespace(self):
        config = ConsulServerConfig.from_oculus_spec(
            namespace="custom-namespace",
            replicas=3,
        )
        
        for member in config.retry_join:
            assert "custom-namespace" in member
    
    def test_odd_replicas_no_warning(self):
        import warnings
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            config = ConsulServerConfig.from_oculus_spec(
                namespace="oculus",
                replicas=3,
            )
            # No warning for odd number
            assert not any("even" in str(warning.message).lower() for warning in w)
    
    def test_even_replicas_warning(self):
        import warnings
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            config = ConsulServerConfig.from_oculus_spec(
                namespace="oculus",
                replicas=4,  # Even number
            )
            # Should warn about even bootstrap_expect
            assert any("even" in str(warning.message).lower() for warning in w)


class TestConsulPortsConfig:
    def test_default_ports(self):
        ports = ConsulPortsConfig()
        
        assert ports.http == 8500
        assert ports.grpc == 8502
        assert ports.dns == 8600
        assert ports.server == 8300
    
    def test_duplicate_ports_fail(self):
        with pytest.raises(ValidationError):
            ConsulPortsConfig(
                http=8500,
                grpc=8500,  # Duplicate!
            )


class TestConsulACLConfig:
    def test_acl_disabled_default(self):
        acl = ConsulACLConfig()
        assert acl.enabled is False
    
    def test_acl_enabled_with_allow_warns(self):
        import warnings
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            acl = ConsulACLConfig(enabled=True, default_policy="allow")
            assert any("security" in str(warning.message).lower() for warning in w)
```

## JSON Output Format

Consul uses JSON for its configuration files. The `to_json()` method produces:

```json
{
  "datacenter": "oculus",
  "data_dir": "/consul/data",
  "log_level": "INFO",
  "server": true,
  "ui_config": {
    "enabled": true
  },
  "client_addr": "0.0.0.0",
  "bind_addr": "0.0.0.0",
  "bootstrap_expect": 3,
  "retry_join": [
    "consul-0.consul-headless.oculus.svc.cluster.local",
    "consul-1.consul-headless.oculus.svc.cluster.local",
    "consul-2.consul-headless.oculus.svc.cluster.local"
  ],
  "connect": {
    "enabled": true
  },
  "ports": {
    "grpc": 8502,
    "http": 8500,
    "dns": 8600,
    "server": 8300,
    "serf_lan": 8301,
    "serf_wan": 8302
  },
  "acl": {
    "enabled": false,
    "default_policy": "allow"
  },
  "telemetry": {
    "prometheus_retention_time": "60s",
    "disable_hostname": true
  }
}
```

## Expected Outcome

- Complete Pydantic models for Consul server configuration
- Proper validation for ports, quorum, and ACL settings
- Clean JSON serialization
- Unit tests with full coverage

## Next Steps

After completing this task:
1. Run all tests: `pytest tests/test_configs/test_consul_configs.py`
2. Update builders to use new renderers
3. Proceed to Prompt 11: Documentation (final stage)

