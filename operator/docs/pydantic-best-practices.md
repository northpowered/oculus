# Pydantic Best Practices for Kubernetes CRD Models

## Default Values for Optional Fields

### The Problem

When parsing Kubernetes CRD YAML into Pydantic models, `default_factory` does **not** work for missing fields:

```python
# ❌ DOES NOT WORK for YAML parsing
class MySpec(BaseModel):
    optional_field: Optional[SubConfig] = Field(
        default_factory=lambda: SubConfig(enabled=True)
    )
```

**Why it doesn't work:**
- `default_factory` only applies when creating objects programmatically: `MySpec(field="value")`
- When parsing YAML via `MySpec.model_validate(yaml_dict)`, if the field is missing:
  - Pydantic sees it's `Optional[...]`
  - Sets the value to `None`
  - Never calls `default_factory`

### The Solution

Use `@model_validator(mode='after')` to set defaults **after** parsing:

```python
# ✅ WORKS for YAML parsing
class MySpec(BaseModel):
    optional_field: Optional[SubConfig] = Field(
        None,
        description="Optional configuration"
    )
    
    @model_validator(mode='after')
    def set_defaults(self) -> 'MySpec':
        """Set defaults for optional fields when missing."""
        if self.optional_field is None:
            self.optional_field = SubConfig(enabled=True)
        return self
```

## Real Example: Self-Monitoring Config

### Before (Broken)

```python
class OculusSpec(BaseModel):
    self_monitoring: Optional[SelfMonitoringConfig] = Field(
        default_factory=lambda: SelfMonitoringConfig(enabled=True),
        alias="selfMonitoring",
        description="Self-monitoring configuration"
    )
```

**Problem:** When parsing this YAML:
```yaml
spec:
  namespace: oculus
  # No selfMonitoring field
```

Result: `spec.self_monitoring = None` (default_factory never called)

### After (Fixed)

```python
class OculusSpec(BaseModel):
    self_monitoring: Optional[SelfMonitoringConfig] = Field(
        None,
        alias="selfMonitoring",
        description="Self-monitoring configuration"
    )
    
    @model_validator(mode='after')
    def set_self_monitoring_defaults(self) -> 'OculusSpec':
        """Set default self_monitoring if not provided."""
        if self.self_monitoring is None:
            self.self_monitoring = SelfMonitoringConfig(enabled=True)
        return self
```

**Result:** When parsing the same YAML:
- Pydantic sets `self_monitoring = None` initially
- `@model_validator` runs and sets `self_monitoring = SelfMonitoringConfig(enabled=True)`
- Final value: proper config object with defaults ✅

## When to Use Each Pattern

### Use `default_factory` when:
- Creating objects programmatically in Python code
- Field should always be set (not Optional)
- Not parsing from external data (YAML, JSON, etc.)

```python
class Config(BaseModel):
    items: List[str] = Field(default_factory=list)  # OK for lists
    timestamp: datetime = Field(default_factory=datetime.now)  # OK
```

### Use `@model_validator(mode='after')` when:
- Parsing Kubernetes CRD YAML
- Field is Optional and should default to a complex object
- Need to set defaults based on other field values
- Migrating from older CRD versions

```python
class CRDSpec(BaseModel):
    feature: Optional[FeatureConfig] = Field(None)
    
    @model_validator(mode='after')
    def set_defaults(self) -> 'CRDSpec':
        if self.feature is None:
            self.feature = FeatureConfig(enabled=True)
        return self
```

## Common Patterns

### Pattern 1: Simple Default Object

```python
class MySpec(BaseModel):
    config: Optional[SubConfig] = Field(None)
    
    @model_validator(mode='after')
    def set_config_defaults(self) -> 'MySpec':
        if self.config is None:
            self.config = SubConfig()
        return self
```

### Pattern 2: Conditional Defaults

```python
class MySpec(BaseModel):
    feature_enabled: bool = True
    feature_config: Optional[FeatureConfig] = Field(None)
    
    @model_validator(mode='after')
    def set_feature_defaults(self) -> 'MySpec':
        if self.feature_enabled and self.feature_config is None:
            self.feature_config = FeatureConfig(
                replicas=3,
                resources=ResourceConfig()
            )
        return self
```

### Pattern 3: Migration Support

```python
class MySpec(BaseModel):
    new_field: Optional[NewConfig] = Field(None)
    old_field: Optional[OldConfig] = Field(None, deprecated=True)
    
    @model_validator(mode='after')
    def migrate_old_config(self) -> 'MySpec':
        # Migrate from old to new
        if self.new_field is None and self.old_field is not None:
            self.new_field = NewConfig.from_old(self.old_field)
        # Set defaults if both missing
        elif self.new_field is None:
            self.new_field = NewConfig(enabled=True)
        return self
```

## Testing Defaults

Always test that defaults work correctly:

```python
def test_defaults_from_yaml():
    """Test defaults are set when field missing from YAML."""
    yaml_dict = {
        "namespace": "test",
        # field_with_default is missing
    }
    
    spec = MySpec.model_validate(yaml_dict)
    
    assert spec.field_with_default is not None
    assert spec.field_with_default.enabled is True


def test_explicit_value_from_yaml():
    """Test explicit value overrides default."""
    yaml_dict = {
        "namespace": "test",
        "fieldWithDefault": {
            "enabled": False
        }
    }
    
    spec = MySpec.model_validate(yaml_dict)
    
    assert spec.field_with_default is not None
    assert spec.field_with_default.enabled is False
```

## Pitfalls to Avoid

### ❌ Don't: Rely on default_factory for CRD parsing

```python
# This won't work!
optional_field: Optional[Config] = Field(
    default_factory=lambda: Config(enabled=True)
)
```

### ❌ Don't: Modify in-place without returning

```python
@model_validator(mode='after')
def set_defaults(self):  # Missing return type hint
    if self.field is None:
        self.field = Config()
    # Missing return!  # ❌
```

### ❌ Don't: Use mode='before' for this pattern

```python
# Wrong mode - use 'after' not 'before'
@model_validator(mode='before')  # ❌
def set_defaults(cls, values):
    # This is for raw dict manipulation
    pass
```

### ✅ Do: Return self and use correct mode

```python
@model_validator(mode='after')
def set_defaults(self) -> 'MyClass':
    if self.field is None:
        self.field = Config()
    return self  # ✅
```

## References

- **Pydantic Documentation:** https://docs.pydantic.dev/latest/concepts/validators/#model-validators
- **Real Bug Fix:** `/feature_planning/self-monitoring/BUGFIX_DEFAULT_ENABLED.md`
- **Example Implementation:** `/operator/oculus_operator/models.py` (line ~656)

---

**Last Updated:** December 1, 2025  
**Applies To:** Pydantic v2.x with Kubernetes CRD parsing

