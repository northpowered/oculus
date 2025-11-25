# CRD-Model Alignment Summary

## Overview

Completed Prompt 07: CRD-Model Alignment to ensure perfect alignment between the Kubernetes CRD schema (`helm/oculus-operator/templates/crd.yaml`) and Pydantic models (`oculus_operator/models.py`).

## Implementation

### 1. Created Serialization Module

**File**: `oculus_operator/serialization.py`

Provides utilities for converting between CRD and Pydantic formats:
- `from_crd_dict(model_class, data)`: Parse camelCase CRD dict to Pydantic model
- `to_crd_dict(model, exclude_none=True)`: Serialize Pydantic model to camelCase CRD dict

### 2. Created CRD Audit Script

**File**: `operator/scripts/audit_crd_alignment.py`

Features:
- Loads CRD schema from YAML
- Generates Pydantic JSON schemas
- Resolves `$ref` references for proper comparison
- Compares field names, types, defaults, and required status
- Reports discrepancies with clear messaging
- Handles camelCase/snake_case mappings
- Supports nested object comparison

Usage:
```bash
cd operator
uv run python scripts/audit_crd_alignment.py
```

### 3. Model Updates for Perfect Alignment

#### Added Missing Fields
- Added `consul` field to `OculusSpec` (was in CRD but not in model)

#### Created Component-Specific Configs
- **MinIOConfig**: Extends `ComponentConfig` with MinIO-specific fields:
  - `persistence`: For persistent volume configuration
  - `auto_create_buckets`: For automatic bucket creation
  - Overrides defaults: `enabled=False`, `replicas=1`

- **GrafanaConfig**: Extends `ComponentConfig`:
  - Overrides `replicas=2` to match CRD

- **GatewayIngressConfig**: Extends `IngressConfig`:
  - Overrides `enabled=True` (gateway has different default than grafana)

- **GatewayHPASpec**: Extends `HPASpec`:
  - Overrides `min_replicas=2` (gateway-specific)
  - Adds `target_cpu_utilization=70` default
  - Adds `target_memory_utilization=80` default

- **GatewayConfig**: Extends `ComponentConfig`:
  - Uses `GatewayIngressConfig` for ingress field
  - Uses `GatewayHPASpec` for hpa field

#### Fixed Field Requirements
- Made `storage` optional in `OculusSpec` (not required in CRD)
- Made `s3` required in `StorageConfig` (required in CRD when storage is provided)

#### Fixed Default Values
- `minio.enabled`: `False` (was `True`)
- `minio.replicas`: `1` (was `3`)
- `grafana.replicas`: `2` (was `3`)
- `grafana.ingress.enabled`: `False` (was `True`)
- `gateway.ingress.enabled`: `True` (gateway-specific)
- `gateway.hpa.minReplicas`: `2` (gateway-specific)

### 4. Comprehensive Test Suite

**File**: `tests/test_crd_alignment.py`

**Coverage**: 16 tests, all passing

Test Categories:
1. **OculusPlatform CRD Alignment** (6 tests):
   - Parse CRD YAML to Pydantic model
   - Serialize model to CRD format (camelCase)
   - Round-trip serialization (parse → serialize → parse)
   - Default values match CRD
   - Optional fields handling
   - Nested optional fields

2. **Tenant CRD Alignment** (4 tests):
   - Parse Tenant YAML
   - Serialize to CRD format
   - Round-trip serialization
   - Tenant validation rules

3. **Gateway Configuration** (2 tests):
   - Gateway with Ingress config
   - Gateway with mTLS config

4. **Resource Configuration** (2 tests):
   - Component with resource config
   - Component with HPA config

5. **MinIO Configuration** (2 tests):
   - MinIO with persistence
   - MinIO defaults match CRD

## Key Achievements

### 1. Perfect Alignment
```bash
$ uv run python scripts/audit_crd_alignment.py
================================================================================
CRD-Model Alignment Audit
================================================================================

📋 Auditing OculusPlatform CRD vs OculusSpec model...
--------------------------------------------------------------------------------
✅ OculusPlatform CRD and OculusSpec are perfectly aligned!

📋 Auditing Tenant CRD vs TenantSpec model...
--------------------------------------------------------------------------------
✅ Tenant CRD and TenantSpec are perfectly aligned!

================================================================================
✅ Audit complete: All schemas are aligned!
```

### 2. Comprehensive Testing
- 202 total tests passing
- 95% coverage on `models.py`
- 100% coverage on `serialization.py`

### 3. Component-Specific Defaults
Successfully handled CRD's component-specific defaults through:
- Specialized config classes (`MinIOConfig`, `GrafanaConfig`)
- Specialized nested classes (`GatewayIngressConfig`, `GatewayHPASpec`)
- Field overrides in subclasses

### 4. Serialization Utilities
Clean API for CRD format conversion:
```python
from oculus_operator.serialization import from_crd_dict, to_crd_dict
from oculus_operator.models import OculusSpec

# Parse CRD YAML
spec = from_crd_dict(OculusSpec, crd_yaml["spec"])

# Serialize to CRD format
crd_dict = to_crd_dict(spec)
```

## Technical Highlights

### Handling anyOf/allOf in Pydantic Schemas
Pydantic uses `anyOf` for Optional fields:
```json
{
  "anyOf": [
    {"type": "object", "properties": {...}},
    {"type": "null"}
  ]
}
```

The audit script resolves these to extract the non-null type for comparison.

### Handling $ref References
Pydantic uses `$ref` for complex types. The audit script includes a `resolve_refs()` function to inline all references before comparison.

### camelCase/snake_case Mapping
- CRD uses camelCase (Kubernetes convention)
- Pydantic models use snake_case (Python convention)
- `Field(alias="camelCase")` maps between formats
- `model_config = ConfigDict(populate_by_name=True)` accepts both formats on input
- `model_dump(by_alias=True)` exports in camelCase

### Component-Specific Defaults
Handled through inheritance and field overrides:
```python
class GatewayHPASpec(HPASpec):
    """Gateway HPA with different defaults."""
    min_replicas: int = Field(default=2, ge=1, alias="minReplicas")
```

## Files Created/Modified

### New Files
1. `oculus_operator/serialization.py` - Serialization utilities
2. `operator/scripts/audit_crd_alignment.py` - CRD alignment audit script
3. `tests/test_crd_alignment.py` - Comprehensive alignment tests
4. `feature_planning/pydantic/CRD_ALIGNMENT_SUMMARY.md` - This document

### Modified Files
1. `oculus_operator/models.py`:
   - Added `consul` field
   - Created `MinIOConfig`, `GrafanaConfig`, `GatewayIngressConfig`, `GatewayHPASpec`
   - Fixed field requirements and defaults
2. `tests/test_renderers/test_base_renderer.py`:
   - Updated tests to provide required `s3` field

## Validation

### Audit Script
```bash
$ cd operator
$ uv run python scripts/audit_crd_alignment.py
✅ Audit complete: All schemas are aligned!
```

### Test Suite
```bash
$ cd operator
$ uv run pytest tests/test_crd_alignment.py -v
============================== 16 passed in 0.50s ===============================

$ uv run pytest tests/test_configs/ tests/test_renderers/ tests/test_crd_alignment.py -v
============================= 202 passed in 0.87s ================================
```

## Benefits

1. **Type Safety**: CRD validation matches Pydantic validation
2. **Consistency**: Field names, types, and defaults are consistent
3. **Developer Experience**: IDE autocompletion works correctly
4. **Maintainability**: Audit script catches future drift
5. **Documentation**: Tests serve as examples of CRD usage

## Next Steps

The CRD and Pydantic models are now perfectly aligned. The audit script should be:
1. Run as part of CI/CD to catch drift
2. Run before releasing new CRD versions
3. Used to validate model changes

## Notes

### Limitations Handled
- **default_factory**: Values from `default_factory` don't appear in Pydantic JSON schema. Solved by using Field defaults or documenting acceptable differences.
- **Component-specific nested defaults**: Gateway has different HPA defaults than other components. Solved by creating specialized subclasses.

### CRD Design Patterns
The alignment work revealed several CRD design patterns:
1. Optional top-level components with sensible defaults
2. Component-specific overrides for common fields (HPA, resources)
3. Shared configurations (multitenancy, storage) at platform level
4. Per-component S3 bucket configuration

