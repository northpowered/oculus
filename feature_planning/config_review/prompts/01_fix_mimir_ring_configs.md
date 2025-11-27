# Prompt 01: Fix Mimir Ring Configuration Schemas

## Objective

Fix the Mimir Pydantic models to use component-specific ring configurations that match the Mimir 3.0 configuration schema.

## Problem Statement

The current implementation uses a single `MimirRingConfig` class for all components, but Mimir 3.0 has different ring schemas for different components:

**Current Error (mimir-distributor):**
```
yaml: unmarshal errors:
  line 21: field replication_factor not found in type distributor.RingConfig
  line 22: field num_tokens not found in type distributor.RingConfig
  line 23: field final_sleep not found in type distributor.RingConfig
```

## Official Mimir Documentation

Reference: https://grafana.com/docs/mimir/latest/configure/

### Distributor Ring Config
The distributor ring ONLY supports:
- `kvstore` - KV store configuration
- `heartbeat_period` - How often to heartbeat
- `heartbeat_timeout` - How long until instance is considered unhealthy

**Does NOT support:** `replication_factor`, `num_tokens`, `final_sleep`

### Ingester Ring Config
The ingester ring supports ALL fields:
- `kvstore`
- `heartbeat_period`
- `heartbeat_timeout`
- `replication_factor` - Number of ingesters to replicate data to
- `num_tokens` - Number of tokens per ingester
- `final_sleep` - How long to wait before shutting down

## Files to Modify

1. `operator/oculus_operator/configs/mimir/common.py`
2. `operator/oculus_operator/configs/mimir/distributor.py`
3. `operator/tests/test_configs/test_mimir_configs.py`

## Implementation Steps

### Step 1: Update common.py - Create Component-Specific Ring Configs

```python
# In operator/oculus_operator/configs/mimir/common.py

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
```

### Step 2: Update distributor.py - Use Correct Ring Config

```python
# In operator/oculus_operator/configs/mimir/distributor.py

from oculus_operator.configs.mimir.common import (
    MimirServerConfig,
    MimirActivityTrackerConfig,
    MimirDistributorRingConfig,  # Changed from MimirRingConfig
    MimirKVStoreConfig,
    MimirConsulConfig,
)

class MimirDistributorSettings(BaseConfig):
    """Distributor-specific settings."""

    pool: MimirDistributorPoolConfig = Field(default_factory=MimirDistributorPoolConfig)
    ring: MimirDistributorRingConfig  # Changed from MimirRingConfig
```

### Step 3: Update Factory Method in distributor.py

```python
@classmethod
def from_oculus_spec(
    cls,
    namespace: str,
    multitenancy_enabled: bool,
    s3_endpoint: str,
    bucket_name: str,
    s3_region: str,
) -> "MimirDistributorFullConfig":
    """Create config from OculusSpec parameters."""
    consul_host = f"consul.{namespace}.svc.cluster.local:8500"

    return cls(
        namespace=namespace,
        multitenancy_enabled=multitenancy_enabled,
        distributor=MimirDistributorSettings(
            ring=MimirDistributorRingConfig(  # Use distributor-specific config
                kvstore=MimirKVStoreConfig(
                    store="consul",
                    consul=MimirConsulConfig(host=consul_host),
                ),
                # Only heartbeat settings, no replication_factor/num_tokens/final_sleep
            ),
        ),
        common=MimirCommonConfig(
            storage=MimirStorageConfig(
                backend="s3",
                s3=MimirS3Config(
                    endpoint=s3_endpoint or "${S3_ENDPOINT}",
                    bucket_name=bucket_name or "${MIMIR_BUCKET_NAME:-mimir-data}",
                    region=s3_region or "${S3_REGION:-us-east-1}",
                ),
            ),
        ),
    )
```

### Step 4: Update Tests

```python
# In tests/test_configs/test_mimir_configs.py

def test_distributor_ring_has_no_replication_factor(self):
    """Distributor ring should NOT have replication_factor, num_tokens, final_sleep."""
    config = MimirDistributorFullConfig.from_oculus_spec(
        namespace="test",
        multitenancy_enabled=True,
        s3_endpoint="${S3_ENDPOINT}",
        bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
        s3_region="${S3_REGION:-us-east-1}",
    )
    
    yaml_output = config.to_yaml()
    parsed = yaml.safe_load(yaml_output)
    
    distributor_ring = parsed["distributor"]["ring"]
    
    # These should NOT be present
    assert "replication_factor" not in distributor_ring
    assert "num_tokens" not in distributor_ring
    assert "final_sleep" not in distributor_ring
    
    # These SHOULD be present
    assert "kvstore" in distributor_ring
    assert "heartbeat_period" in distributor_ring
```

## Expected Output

After fix, the mimir-distributor ConfigMap should look like:

```yaml
distributor:
  pool:
    health_check_ingesters: true
  ring:
    kvstore:
      store: consul
      consul:
        host: consul.oculus-01.svc.cluster.local:8500
        http_client_timeout: 20s
        consistent_reads: true
    heartbeat_period: 15s
    heartbeat_timeout: 1m
    # NO replication_factor, num_tokens, final_sleep
```

## Validation

1. Run tests: `pytest tests/test_configs/test_mimir_configs.py -v`
2. Check generated YAML doesn't have invalid fields
3. Deploy and verify mimir-distributor starts without config errors

## References

- [Mimir Distributor Ring Config](https://grafana.com/docs/mimir/latest/configure/#distributor)
- [Mimir Ingester Ring Config](https://grafana.com/docs/mimir/latest/configure/#ingester)

