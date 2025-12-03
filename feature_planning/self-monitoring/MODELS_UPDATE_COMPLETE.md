# Models Update Complete: Self-Monitoring Support

## Summary

Successfully updated the Pydantic models in `operator/oculus_operator/models.py` to support the self-monitoring configuration. All new models have been tested and validated without introducing any regressions to existing functionality.

## Changes Made

### 1. Updated Imports

**File**: `operator/oculus_operator/models.py`

Added import for `re` module (line 7) to support scrape interval pattern validation:

```python
import re
```

### 2. Created New Model Classes

Added three new Pydantic model classes before `OculusSpec`:

#### SelfMonitoringMetricsConfig

Simple configuration class for metrics collection:
- `enabled` (bool, default: True) - Enable/disable metrics collection

#### SelfMonitoringLogsConfig

Simple configuration class for logs collection:
- `enabled` (bool, default: True) - Enable/disable logs collection

#### SelfMonitoringConfig

Main configuration class with comprehensive validation:

**Basic Fields:**
- `enabled` (bool, default: True) - Enable/disable self-monitoring
- `version` (str, default: "1.4.0") - Grafana Alloy image version
- `replicas` (int, default: 1, min: 1, max: 3) - Number of agent replicas
- `tenant` (str, default: "default") - Tenant ID for X-Scope-OrgID header
- `log_level` (str, default: "info", alias: "logLevel") - Logging level
- `scrape_interval` (str, default: "30s", alias: "scrapeInterval") - Scrape interval

**Nested Objects:**
- `metrics` (SelfMonitoringMetricsConfig) - Metrics configuration
- `logs` (SelfMonitoringLogsConfig) - Logs configuration
- `resources` (ResourceConfig, optional) - Resource configuration

**Validators:**
1. **log_level validator**: Ensures value is one of ["debug", "info", "warn", "error"]
2. **tenant validator**: Validates tenant ID format (1-63 chars, alphanumeric + hyphens, not at start/end)
3. **scrape_interval validator**: Validates format matches pattern `^[0-9]+(ms|s|m|h)$`

### 3. Updated OculusSpec

Added the `self_monitoring` field to `OculusSpec` class after the `consul` field:

```python
self_monitoring: Optional[SelfMonitoringConfig] = Field(
    default_factory=lambda: SelfMonitoringConfig(enabled=True),
    alias="selfMonitoring",
    description="Self-monitoring configuration using Grafana Alloy"
)
```

## Validation and Testing

### Comprehensive Test Suite

Created and ran a comprehensive test suite that validated:

1. ✅ **Default Values** - All defaults correctly applied
2. ✅ **CamelCase Input** - CRD-style input (camelCase) is accepted
3. ✅ **Invalid Log Level** - Validation rejects invalid log levels
4. ✅ **Invalid Tenant** - Validation rejects invalid tenant formats
5. ✅ **Invalid Scrape Interval** - Validation rejects invalid intervals
6. ✅ **to_crd_dict** - Serialization to CRD format (camelCase) works
7. ✅ **Full OculusSpec** - Integration with OculusSpec works correctly
8. ✅ **Valid Scrape Intervals** - All valid formats accepted (30s, 1m, 5m, 1h, 100ms)
9. ✅ **Valid Log Levels** - All valid levels accepted (debug, info, warn, error)
10. ✅ **Replicas Validation** - Min/max constraints enforced (1-3)

### Regression Testing

Ran existing operator test suite:
- ✅ **16/16 tests passed** - No regressions introduced
- ✅ **89% model coverage** - Good test coverage maintained

## Features Implemented

### 1. CRD Compatibility

The models support both Python-style (snake_case) and CRD-style (camelCase) field names:

```python
# Python-style
config = SelfMonitoringConfig(log_level="debug")

# CRD-style
config = SelfMonitoringConfig.model_validate({"logLevel": "debug"})
```

### 2. Automatic Defaults

When a field is not specified, sensible defaults are applied:

```python
config = SelfMonitoringConfig()
# enabled = True
# version = "1.4.0"
# replicas = 1
# tenant = "default"
# log_level = "info"
# scrape_interval = "30s"
# metrics.enabled = True
# logs.enabled = True
```

### 3. Comprehensive Validation

All fields have appropriate validation:
- **Enums**: log_level must be one of 4 valid values
- **Patterns**: scrape_interval must match duration format
- **Ranges**: replicas must be between 1-3
- **Format**: tenant must follow Kubernetes naming conventions

### 4. to_crd_dict Serialization

The models properly serialize to CRD format with camelCase field names:

```python
spec = OculusSpec(
    namespace="test",
    storage={"s3": {"endpoint": "http://test:9000"}},
    self_monitoring=SelfMonitoringConfig(tenant="my-tenant")
)
crd_dict = spec.to_crd_dict()
# crd_dict["selfMonitoring"]["logLevel"] = "info"  # CamelCase!
```

## Usage Examples

### Minimal Configuration

```python
from oculus_operator.models import OculusSpec

spec = OculusSpec(
    namespace="oculus",
    storage={"s3": {"endpoint": "http://minio:9000"}}
)
# self_monitoring is automatically created with enabled=True
```

### Custom Configuration

```python
from oculus_operator.models import OculusSpec, SelfMonitoringConfig

spec = OculusSpec(
    namespace="oculus",
    storage={"s3": {"endpoint": "http://minio:9000"}},
    self_monitoring=SelfMonitoringConfig(
        enabled=True,
        tenant="production",
        log_level="debug",
        scrape_interval="15s",
        replicas=2
    )
)
```

### From CRD YAML

```python
from oculus_operator.models import OculusSpec

spec = OculusSpec.model_validate({
    "namespace": "oculus",
    "storage": {"s3": {"endpoint": "http://minio:9000"}},
    "selfMonitoring": {
        "enabled": True,
        "tenant": "production",
        "logLevel": "debug",
        "scrapeInterval": "15s"
    }
})
```

### Disable Self-Monitoring

```python
from oculus_operator.models import OculusSpec, SelfMonitoringConfig

spec = OculusSpec(
    namespace="oculus",
    storage={"s3": {"endpoint": "http://minio:9000"}},
    self_monitoring=SelfMonitoringConfig(enabled=False)
)
```

## Validation Checklist

From the prompt requirements:

- ✅ SelfMonitoringMetricsConfig class created
- ✅ SelfMonitoringLogsConfig class created
- ✅ SelfMonitoringConfig class created with all fields
- ✅ Field aliases match CRD camelCase names
- ✅ Default values match CRD defaults
- ✅ Validators implemented:
  - ✅ log_level (enum validation)
  - ✅ tenant (format validation)
  - ✅ scrape_interval (pattern validation)
- ✅ OculusSpec updated with self_monitoring field
- ✅ to_crd_dict() works correctly with new field
- ✅ Model can be instantiated with CRD-style input
- ✅ Model can be instantiated with Python-style input
- ✅ All tests pass (no regressions)

## Files Modified

1. **operator/oculus_operator/models.py**
   - Added `re` import (line 7)
   - Added `SelfMonitoringMetricsConfig` class (~line 485)
   - Added `SelfMonitoringLogsConfig` class (~line 495)
   - Added `SelfMonitoringConfig` class (~line 505)
   - Updated `OculusSpec` to include `self_monitoring` field (~line 665)

## Files Created

1. **feature_planning/self-monitoring/MODELS_UPDATE_COMPLETE.md** - This summary

## Code Quality

- ✅ Follows existing code style and patterns
- ✅ Uses ConfigDict(populate_by_name=True) for CRD compatibility
- ✅ Includes comprehensive docstrings
- ✅ Field descriptions match CRD schema
- ✅ Validators follow existing patterns (@field_validator, @classmethod)
- ✅ No regressions in existing tests

## Next Steps

According to the implementation plan, the next tasks are:

1. **Create Alloy Configuration Generator** 
   - Implement `operator/oculus_operator/configs/alloy/config.py`
   - Generate Grafana Alloy configuration for metrics and logs collection
   - Refer to: `feature_planning/self-monitoring/prompts/03_config_renderer_prompt.md`

2. **Create Self-Monitoring Renderer**
   - Implement `operator/oculus_operator/renderers/alloy_renderer.py`
   - Generate Kubernetes manifests (Deployment, ConfigMap, RBAC)

3. **Update Operator Controller**
   - Integrate self-monitoring into reconciliation logic
   - Update handlers to deploy self-monitoring component

## Notes

- The models use Pydantic v2 syntax (`field_validator`, `ConfigDict`)
- All validators are classmethod-based for Pydantic v2 compatibility
- Default factory functions use lambda to avoid mutable default issues
- The `populate_by_name=True` config enables both snake_case and camelCase field names
- Validation errors are clear and actionable for users

## Testing Recommendations

For future integration testing, consider:

1. Test end-to-end CRD → Model → Manifests flow
2. Test validation in operator controller
3. Test resource defaults are properly applied
4. Test to_crd_dict roundtrip (dict → model → dict)
5. Test with various tenant ID formats
6. Test with various scrape interval formats

## References

- Implementation Prompt: `feature_planning/self-monitoring/prompts/02_models_update_prompt.md`
- CRD Schema: `helm/oculus-operator/templates/crd.yaml` (lines 806-878)
- Implementation Plan: `feature_planning/self-monitoring/IMPLEMENTATION_PLAN.md`
- Architecture: `feature_planning/self-monitoring/ARCHITECTURE.md`
- Pydantic Documentation: https://docs.pydantic.dev/latest/

