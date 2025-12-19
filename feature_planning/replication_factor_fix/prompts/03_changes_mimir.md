# Prompt 03: Mimir Configuration Changes

## Objective

Update all Mimir configuration models to accept and use a `replicas` parameter for dynamic replication factor configuration.

## Files to Modify

1. `operator/oculus_operator/configs/mimir/ingester.py`
2. `operator/oculus_operator/configs/mimir/distributor.py`
3. `operator/oculus_operator/configs/mimir/querier.py`
4. `operator/oculus_operator/configs/mimir/common.py`

## Changes Required

### Config Files (3 files)

Update the `from_oculus_spec()` method signature:

**Before:**
```python
@classmethod
def from_oculus_spec(
    cls,
    namespace: str,
    multitenancy_enabled: bool,
    s3_endpoint: str,
    bucket_name: str,
    s3_region: str,
) -> "Mimir{Component}FullConfig":
```

**After:**
```python
@classmethod
def from_oculus_spec(
    cls,
    namespace: str,
    multitenancy_enabled: bool,
    s3_endpoint: str,
    bucket_name: str,
    s3_region: str,
    replicas: int = 3,
) -> "Mimir{Component}FullConfig":
```

### Update replication_factor Usage

#### Ingester (ingester.py)

In `MimirIngesterSettings` initialization:

**Before:**
```python
ingester=MimirIngesterSettings(
    ring=MimirRingConfig(
        kvstore=MimirKVStoreConfig(...),
        heartbeat_period="15s",
        heartbeat_timeout="1m",
        replication_factor=1,  # HARDCODED
        num_tokens=512,
        final_sleep="0s",
    ),
),
```

**After:**
```python
ingester=MimirIngesterSettings(
    ring=MimirRingConfig(
        kvstore=MimirKVStoreConfig(...),
        heartbeat_period="15s",
        heartbeat_timeout="1m",
        replication_factor=replicas,  # DYNAMIC
        num_tokens=512,
        final_sleep="0s",
    ),
),
```

#### Distributor and Querier (distributor.py, querier.py)

In `MimirIngesterRefConfig` initialization:

**Before:**
```python
ingester=MimirIngesterRefConfig(
    ring=MimirIngesterRingConfig(
        kvstore=MimirKVStoreConfig(...),
        replication_factor=1,  # HARDCODED
    ),
),
```

**After:**
```python
ingester=MimirIngesterRefConfig(
    ring=MimirIngesterRingConfig(
        kvstore=MimirKVStoreConfig(...),
        replication_factor=replicas,  # DYNAMIC
    ),
),
```

### Common Model (common.py)

Update the default value and comment:

**Before:**
```python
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
```

**After:**
```python
class MimirIngesterRingConfig(BaseConfig):
    """Ring configuration for Mimir Ingester.
    
    Ingester ring supports the full set of ring configuration options.
    """
    kvstore: MimirKVStoreConfig
    heartbeat_period: str = Field(default="15s")
    heartbeat_timeout: str = Field(default="1m")
    replication_factor: int = Field(default=3, ge=1)
    num_tokens: int = Field(default=512, ge=1)
    final_sleep: str = Field(default="0s")
```

## Validation

After changes:
1. All methods should have `replicas: int = 3` parameter
2. All methods should use `replication_factor=replicas`
3. No hardcoded `replication_factor=1` should remain
4. Default value in common.py is now 3

## Testing

Run unit tests and update assertions:
```bash
pytest operator/tests/test_configs/test_mimir_configs.py -v
```

Test changes needed:
- Line 179: Change `assert config.ingester.ring.replication_factor == 1` to `== 3`
- Line 308: Change `assert config.store_gateway.sharding_ring.replication_factor == 1` to `== 3`

