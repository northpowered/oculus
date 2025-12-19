# Prompt 02: Loki Configuration Changes

## Objective

Update all Loki configuration models to accept and use a `replicas` parameter for dynamic replication factor configuration.

## Files to Modify

1. `operator/oculus_operator/configs/loki/distributor.py`
2. `operator/oculus_operator/configs/loki/ingester.py`
3. `operator/oculus_operator/configs/loki/querier.py`
4. `operator/oculus_operator/configs/loki/query_frontend.py`
5. `operator/oculus_operator/configs/loki/compactor.py`

## Changes Required

### Pattern (Apply to all 5 files)

Update the `from_oculus_spec()` method signature:

**Before:**
```python
@classmethod
def from_oculus_spec(
    cls,
    namespace: str,
    auth_enabled: bool,
    s3_endpoint: str,
    bucket_name: str,
    s3_region: str,
    s3_force_path_style: bool = True,
) -> "Loki{Component}FullConfig":
```

**After:**
```python
@classmethod
def from_oculus_spec(
    cls,
    namespace: str,
    auth_enabled: bool,
    s3_endpoint: str,
    bucket_name: str,
    s3_region: str,
    replicas: int = 3,
    s3_force_path_style: bool = True,
) -> "Loki{Component}FullConfig":
```

### Update replication_factor Usage

In the `LokiCommonConfig` initialization within each method:

**Before:**
```python
common=LokiCommonConfig(
    path_prefix="/loki",
    storage=LokiCommonStorageConfig(...),
    replication_factor=1,  # HARDCODED
    ring=LokiRingConfig(...),
),
```

**After:**
```python
common=LokiCommonConfig(
    path_prefix="/loki",
    storage=LokiCommonStorageConfig(...),
    replication_factor=replicas,  # DYNAMIC
    ring=LokiRingConfig(...),
),
```

## Validation

After changes:
1. All methods should have `replicas: int = 3` parameter
2. All methods should use `replication_factor=replicas`
3. No hardcoded `replication_factor=1` should remain
4. Default value of 3 matches CRD default

## Testing

Run unit tests:
```bash
pytest operator/tests/test_configs/test_loki_configs.py -v
```

Expected: All tests pass (they already expect RF=3 for default case)

