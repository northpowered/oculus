# Agent Prompt: Update Pydantic Models for Self-Monitoring Support

## Objective

Update the Pydantic models in `operator/oculus_operator/models.py` to support the self-monitoring configuration from the CRD.

## Context

The Oculus operator uses Pydantic models to validate and work with CRD specifications. You need to add new model classes to represent the self-monitoring configuration, matching the CRD schema defined in the previous step.

## Current State

- Models file: `operator/oculus_operator/models.py`
- Existing model classes: `ComponentConfig`, `GrafanaConfig`, `GatewayConfig`, `MinIOConfig`, `OculusSpec`, etc.
- All models use `ConfigDict` with `populate_by_name=True` for camelCase/snake_case conversion
- All models have proper Field definitions with descriptions and defaults

## Task

Add Pydantic model classes for self-monitoring configuration and update `OculusSpec` to include the new field.

## Requirements

### 1. Create SelfMonitoringMetricsConfig Class

```python
class SelfMonitoringMetricsConfig(BaseModel):
    """Metrics collection configuration for self-monitoring."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(
        default=True,
        description="Enable Prometheus metrics collection from Oculus components"
    )
```

### 2. Create SelfMonitoringLogsConfig Class

```python
class SelfMonitoringLogsConfig(BaseModel):
    """Logs collection configuration for self-monitoring."""

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(
        default=True,
        description="Enable log collection from Oculus component pods"
    )
```

### 3. Create SelfMonitoringConfig Class

```python
class SelfMonitoringConfig(BaseModel):
    """Self-monitoring configuration using Grafana Alloy.
    
    When enabled, deploys a Grafana Alloy agent that collects metrics
    and logs from all Oculus components in the namespace and sends
    them through the gateway to Mimir and Loki.
    """

    model_config = ConfigDict(populate_by_name=True)

    enabled: bool = Field(
        default=True,
        description="Enable self-monitoring agent"
    )
    version: str = Field(
        default="1.4.0",
        description="Grafana Alloy image version/tag"
    )
    replicas: int = Field(
        default=1,
        ge=1,
        le=3,
        description="Number of self-monitoring agent replicas"
    )
    tenant: str = Field(
        default="default",
        description="Tenant ID used in X-Scope-OrgID header for multi-tenancy"
    )
    log_level: str = Field(
        default="info",
        alias="logLevel",
        description="Logging level for the Alloy agent"
    )
    scrape_interval: str = Field(
        default="30s",
        alias="scrapeInterval",
        description="Prometheus scrape interval for metrics collection"
    )
    metrics: Optional[SelfMonitoringMetricsConfig] = Field(
        default_factory=SelfMonitoringMetricsConfig,
        description="Metrics collection configuration"
    )
    logs: Optional[SelfMonitoringLogsConfig] = Field(
        default_factory=SelfMonitoringLogsConfig,
        description="Logs collection configuration"
    )
    resources: Optional[ResourceConfig] = Field(
        None,
        description="Resource configuration for self-monitoring agent pods"
    )

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is one of the allowed values."""
        valid_levels = ["debug", "info", "warn", "error"]
        if v not in valid_levels:
            raise ValueError(f"log_level must be one of {valid_levels}")
        return v

    @field_validator("tenant")
    @classmethod
    def validate_tenant(cls, v: str) -> str:
        """Validate tenant ID format."""
        if not v or len(v) > 63:
            raise ValueError("tenant must be between 1 and 63 characters")
        # Allow alphanumeric and hyphens (not at start/end)
        if not all(c.isalnum() or c == '-' for c in v):
            raise ValueError("tenant can only contain alphanumeric characters and hyphens")
        if v.startswith('-') or v.endswith('-'):
            raise ValueError("tenant cannot start or end with a hyphen")
        return v

    @field_validator("scrape_interval")
    @classmethod
    def validate_scrape_interval(cls, v: str) -> str:
        """Validate scrape interval format."""
        import re
        pattern = r'^[0-9]+(ms|s|m|h)$'
        if not re.match(pattern, v):
            raise ValueError("scrape_interval must be a number followed by ms, s, m, or h (e.g., '30s', '1m')")
        return v
```

### 4. Update OculusSpec Class

Add the `self_monitoring` field to the existing `OculusSpec` class:

```python
class OculusSpec(BaseModel):
    """Oculus platform specification."""

    model_config = ConfigDict(populate_by_name=True)

    # ... existing fields ...

    # Add after minio field:
    self_monitoring: Optional[SelfMonitoringConfig] = Field(
        default_factory=lambda: SelfMonitoringConfig(enabled=True),
        alias="selfMonitoring",
        description="Self-monitoring configuration using Grafana Alloy"
    )
```

### 5. Ensure Imports

Add `re` import at the top if not already present:

```python
import re  # For scrape_interval validation
```

## Implementation Steps

1. **Open the models file**
   - File: `operator/oculus_operator/models.py`

2. **Add new classes in correct order**
   - Add `SelfMonitoringMetricsConfig` before `SelfMonitoringLogsConfig`
   - Add `SelfMonitoringLogsConfig` before `SelfMonitoringConfig`
   - Add `SelfMonitoringConfig` before `OculusSpec`
   - This ensures all referenced classes are defined first

3. **Update OculusSpec**
   - Add the `self_monitoring` field after `minio`
   - Use the alias "selfMonitoring" for CRD compatibility

4. **Add validators**
   - Add validators for `log_level`, `tenant`, and `scrape_interval`
   - Ensure validators use `@classmethod` decorator

5. **Test the models**
   ```python
   from oculus_operator.models import OculusSpec, SelfMonitoringConfig
   
   # Test with CRD-style input (camelCase)
   spec = OculusSpec.model_validate({
       "namespace": "test",
       "storage": {"s3": {"endpoint": "http://test:9000"}},
       "selfMonitoring": {
           "enabled": True,
           "tenant": "test-tenant",
           "logLevel": "debug",
           "scrapeInterval": "15s"
       }
   })
   
   print(spec.self_monitoring.tenant)  # test-tenant
   print(spec.self_monitoring.log_level)  # debug
   ```

## Validation Checklist

- [ ] SelfMonitoringMetricsConfig class created
- [ ] SelfMonitoringLogsConfig class created
- [ ] SelfMonitoringConfig class created with all fields
- [ ] Field aliases match CRD camelCase names
- [ ] Default values match CRD defaults
- [ ] Validators implemented for:
  - [ ] log_level (enum validation)
  - [ ] tenant (format validation)
  - [ ] scrape_interval (pattern validation)
- [ ] OculusSpec updated with self_monitoring field
- [ ] to_crd_dict() works correctly with new field
- [ ] Model can be instantiated with CRD-style input
- [ ] Model can be instantiated with Python-style input

## Test Cases

### Test 1: Default Values

```python
config = SelfMonitoringConfig()
assert config.enabled == True
assert config.version == "1.4.0"
assert config.replicas == 1
assert config.tenant == "default"
assert config.log_level == "info"
assert config.scrape_interval == "30s"
assert config.metrics.enabled == True
assert config.logs.enabled == True
```

### Test 2: CamelCase Input

```python
config = SelfMonitoringConfig.model_validate({
    "logLevel": "debug",
    "scrapeInterval": "1m"
})
assert config.log_level == "debug"
assert config.scrape_interval == "1m"
```

### Test 3: Invalid Log Level

```python
import pytest
with pytest.raises(ValueError, match="log_level must be one of"):
    SelfMonitoringConfig(log_level="invalid")
```

### Test 4: Invalid Tenant

```python
import pytest
with pytest.raises(ValueError):
    SelfMonitoringConfig(tenant="-invalid")
```

### Test 5: Invalid Scrape Interval

```python
import pytest
with pytest.raises(ValueError, match="scrape_interval must be"):
    SelfMonitoringConfig(scrape_interval="30")  # Missing unit
```

### Test 6: to_crd_dict

```python
spec = OculusSpec(
    namespace="test",
    storage={"s3": {"endpoint": "http://test:9000"}},
    self_monitoring=SelfMonitoringConfig(tenant="my-tenant")
)
crd_dict = spec.to_crd_dict()
assert "selfMonitoring" in crd_dict
assert crd_dict["selfMonitoring"]["tenant"] == "my-tenant"
```

## Common Issues and Solutions

### Issue: Import error for SelfMonitoringConfig in OculusSpec
**Solution**: Define SelfMonitoringConfig before OculusSpec in the file

### Issue: CamelCase fields not working
**Solution**: Ensure `populate_by_name=True` in model_config and alias is set

### Issue: Validator not called
**Solution**: Ensure @classmethod decorator is on the line after @field_validator

### Issue: Default factory error
**Solution**: Use `default_factory=lambda: SelfMonitoringConfig(...)` not direct instantiation

### Issue: Circular import
**Solution**: Keep all models in the same file (models.py)

## Expected Output

After implementation:

```python
>>> from oculus_operator.models import OculusSpec
>>> spec = OculusSpec.model_validate({
...     "namespace": "test",
...     "storage": {"s3": {"endpoint": "http://test:9000"}},
...     "selfMonitoring": {"enabled": True, "tenant": "prod"}
... })
>>> spec.self_monitoring.tenant
'prod'
>>> spec.to_crd_dict()["selfMonitoring"]["enabled"]
True
```

## Next Steps

After completing this task:
1. Run existing tests to ensure no regressions
2. Add unit tests for new models
3. Proceed to next prompt: `03_config_renderer_prompt.md`

## References

- Current models: `operator/oculus_operator/models.py`
- Pydantic documentation: https://docs.pydantic.dev/latest/
- CRD specification: `feature_planning/self-monitoring/CRD_SPEC.md`

