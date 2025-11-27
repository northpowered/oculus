# Prompt 03: Fix Consul Single-Node Configuration

## Objective

Fix the Consul configuration to work in single-node mode for development/testing environments, eliminating the "No cluster leader" error.

## Problem Statement

**Current Error (all components using Consul):**
```
unable to initialise ring state: Unexpected response code: 500 (No cluster leader)
```

**Current Consul Configuration:**
```json
{
  "bootstrap_expect": 3,
  "retry_join": [
    "consul-0.consul-headless.oculus-01.svc.cluster.local",
    "consul-1.consul-headless.oculus-01.svc.cluster.local",
    "consul-2.consul-headless.oculus-01.svc.cluster.local"
  ]
}
```

**Problem:** Only 1 Consul pod exists, but config expects 3 nodes for quorum.

## Official Consul Documentation

Reference: https://developer.hashicorp.com/consul/docs/agent/config

For single-node mode:
- `bootstrap_expect` should be `1` (or use `bootstrap: true`)
- `retry_join` should only list existing nodes

## Files to Modify

1. `operator/oculus_operator/configs/consul/server.py`
2. `operator/oculus_operator/renderers/consul_renderer.py` (if applicable)
3. `operator/oculus_operator/builders/consul_builder.py`

## Implementation Steps

### Step 1: Update Consul Server Config Model

```python
# In operator/oculus_operator/configs/consul/server.py

from typing import List, Optional
from pydantic import Field, field_validator
from oculus_operator.configs.base import BaseConfig


class ConsulServerConfig(BaseConfig):
    """Consul server configuration."""
    
    datacenter: str = Field(default="oculus")
    data_dir: str = Field(default="/consul/data")
    log_level: str = Field(default="INFO")
    server: bool = Field(default=True)
    client_addr: str = Field(default="0.0.0.0")
    bind_addr: str = Field(default="0.0.0.0")
    
    # Changed: Make bootstrap_expect configurable based on replicas
    bootstrap_expect: int = Field(default=1, ge=1)
    
    retry_join: List[str] = Field(default_factory=list)
    
    # UI configuration
    ui_config: dict = Field(default_factory=lambda: {"enabled": True})
    
    # Connect configuration
    connect: dict = Field(default_factory=lambda: {"enabled": True})
    
    # Ports
    ports: dict = Field(default_factory=lambda: {
        "grpc": 8502,
        "http": 8500,
        "dns": 8600,
        "server": 8300,
        "serf_lan": 8301,
        "serf_wan": 8302,
    })
    
    # ACL (disabled by default for dev)
    acl: dict = Field(default_factory=lambda: {
        "enabled": False,
        "default_policy": "allow",
        "enable_token_persistence": False,
    })
    
    # Telemetry
    telemetry: dict = Field(default_factory=lambda: {
        "prometheus_retention_time": "60s",
        "disable_hostname": True,
    })
    
    # Stability settings
    leave_on_terminate: bool = Field(default=False)
    skip_leave_on_interrupt: bool = Field(default=True)
    rejoin_after_leave: bool = Field(default=True)

    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        replicas: int = 1,  # Default to 1 for dev environments
        datacenter: str = "oculus",
    ) -> "ConsulServerConfig":
        """Create config from OculusSpec parameters.
        
        Args:
            namespace: Kubernetes namespace
            replicas: Number of Consul server replicas (1 for dev, 3+ for prod)
            datacenter: Consul datacenter name
        """
        # Build retry_join list based on replicas
        retry_join = [
            f"consul-{i}.consul-headless.{namespace}.svc.cluster.local"
            for i in range(replicas)
        ]
        
        return cls(
            datacenter=datacenter,
            bootstrap_expect=replicas,
            retry_join=retry_join,
        )
```

### Step 2: Update Consul Builder

```python
# In operator/oculus_operator/builders/consul_builder.py

def _get_consul_replicas(self, spec: OculusSpec) -> int:
    """Get number of Consul replicas from spec.
    
    For dev/single-node environments, defaults to 1.
    For production, should be 3 or 5 (odd numbers for quorum).
    """
    if spec.consul and spec.consul.replicas:
        return spec.consul.replicas
    # Default to 1 for development
    return 1

def _build_consul_configmap(self, namespace: str, spec: OculusSpec) -> Any:
    """Build Consul ConfigMap with correct replica count."""
    replicas = self._get_consul_replicas(spec)
    
    config = ConsulServerConfig.from_oculus_spec(
        namespace=namespace,
        replicas=replicas,
    )
    
    # ... rest of configmap generation
```

### Step 3: Update ConsulRenderer (if using renderer pattern)

```python
# In operator/oculus_operator/renderers/consul_renderer.py

class ConsulRenderer(ConfigRenderer):
    """Renderer for Consul configuration."""
    
    def render(self) -> str:
        """Render Consul server configuration."""
        replicas = self._get_replicas()
        
        config = ConsulServerConfig.from_oculus_spec(
            namespace=self.namespace,
            replicas=replicas,
        )
        
        return config.to_json()  # Consul uses JSON, not YAML
    
    def _get_replicas(self) -> int:
        """Get replica count from spec."""
        if self.spec.consul and hasattr(self.spec.consul, 'replicas'):
            return self.spec.consul.replicas or 1
        return 1
```

### Step 4: Update Tests

```python
# In tests/test_configs/test_consul_configs.py

class TestConsulServerConfig:
    """Test Consul server configuration."""
    
    def test_single_node_config(self):
        """Test single-node Consul configuration."""
        config = ConsulServerConfig.from_oculus_spec(
            namespace="oculus-dev",
            replicas=1,
        )
        
        assert config.bootstrap_expect == 1
        assert len(config.retry_join) == 1
        assert "consul-0" in config.retry_join[0]
        # consul-1 and consul-2 should NOT be in retry_join
        assert not any("consul-1" in j for j in config.retry_join)
        assert not any("consul-2" in j for j in config.retry_join)
    
    def test_three_node_config(self):
        """Test three-node Consul cluster configuration."""
        config = ConsulServerConfig.from_oculus_spec(
            namespace="oculus-prod",
            replicas=3,
        )
        
        assert config.bootstrap_expect == 3
        assert len(config.retry_join) == 3
        assert "consul-0" in config.retry_join[0]
        assert "consul-1" in config.retry_join[1]
        assert "consul-2" in config.retry_join[2]
    
    def test_json_output(self):
        """Test JSON output for Consul config."""
        config = ConsulServerConfig.from_oculus_spec(
            namespace="test",
            replicas=1,
        )
        
        json_output = config.to_json()
        parsed = json.loads(json_output)
        
        assert parsed["bootstrap_expect"] == 1
        assert len(parsed["retry_join"]) == 1
```

## Expected Output

After fix, the consul ConfigMap should look like (for single-node):

```json
{
  "datacenter": "oculus",
  "data_dir": "/consul/data",
  "log_level": "INFO",
  "server": true,
  "client_addr": "0.0.0.0",
  "bind_addr": "0.0.0.0",
  "bootstrap_expect": 1,
  "retry_join": [
    "consul-0.consul-headless.oculus-01.svc.cluster.local"
  ],
  "ui_config": {
    "enabled": true
  },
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
    "default_policy": "allow",
    "enable_token_persistence": false
  },
  "telemetry": {
    "prometheus_retention_time": "60s",
    "disable_hostname": true
  },
  "leave_on_terminate": false,
  "skip_leave_on_interrupt": true,
  "rejoin_after_leave": true
}
```

## Validation

1. Run tests: `pytest tests/test_configs/test_consul_configs.py -v`
2. Deploy Consul with 1 replica
3. Verify Consul elects itself as leader: `kubectl logs consul-0 -n oculus-01`
4. Verify Mimir/Loki components can connect to Consul ring

## CRD Considerations

Ensure the OculusPlatform CRD supports specifying Consul replicas:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-dev
spec:
  consul:
    enabled: true
    replicas: 1  # Single node for dev
```

## References

- [Consul Server Configuration](https://developer.hashicorp.com/consul/docs/agent/config/config-files)
- [Consul Bootstrap Configuration](https://developer.hashicorp.com/consul/docs/install/bootstrapping)
- [Consul Deployment Guide](https://developer.hashicorp.com/consul/tutorials/production-deploy/deployment-guide)

