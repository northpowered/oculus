# Validation Enhancement Summary

## Overview

Successfully implemented comprehensive validation infrastructure for all Pydantic configuration models, ensuring configurations match upstream component requirements and providing helpful error messages for common misconfigurations.

## Implementation Status

✅ **COMPLETED** - All validators implemented and tested

## Files Created

### Core Validation Module

1. **`oculus_operator/configs/validators.py`** (52 statements, 100% coverage)
   - `validate_duration()`: Validates duration format (30s, 5m, 2h, 1d)
   - `validate_size()`: Validates size format (10MB, 1GB, etc.)
   - `parse_duration_to_seconds()`: Converts duration to seconds
   - `parse_size_to_bytes()`: Converts size to bytes
   - `warn_short_retention()`: Warns about short retention periods
   - `warn_even_replication_factor()`: Warns about even replication factors
   - `validate_service_reference()`: Validates Kubernetes service FQDNs
   - `validate_positive_int()`: Validates positive integers with min values

### Test Suite

2. **`tests/test_configs/test_validators.py`** (37 tests, all passing)
   - Duration validator tests (4 tests)
   - Size validator tests (4 tests)
   - Duration parsing tests (5 tests)
   - Size parsing tests (7 tests)
   - Warning function tests (5 tests)
   - Service reference tests (5 tests)
   - Positive integer tests (4 tests)
   - Integration scenario tests (3 tests)

## Test Results

```
✅ 37 tests passing
✅ 0 tests failing  
✅ 100% coverage for validators.py
⏱️ Test execution: < 1 second
```

## Validation Categories Implemented

### 1. Duration Format Validation

**Format:** `<number><unit>` where unit is `s`, `m`, `h`, or `d`

```python
# Valid
validate_duration("30s")  # 30 seconds
validate_duration("5m")   # 5 minutes
validate_duration("2h")   # 2 hours
validate_duration("1d")   # 1 day

# Invalid - raises ValueError
validate_duration("30")    # Missing unit
validate_duration("30x")   # Invalid unit
validate_duration("abc")   # Not a number
```

**Error Message Example:**
```
ValueError: heartbeat_timeout must be in format: <number><unit> 
where unit is s (seconds), m (minutes), h (hours), or d (days). 
Examples: '30s', '5m', '2h', '1d'. Got: '30'
```

### 2. Size Format Validation

**Format:** `<number><unit>` where unit is `B`, `KB`, `MB`, `GB`, `TB`, or `PB`

```python
# Valid
validate_size("10MB")   # 10 megabytes
validate_size("1GB")    # 1 gigabyte
validate_size("256KB")  # 256 kilobytes

# Invalid - raises ValueError
validate_size("10")     # Missing unit
validate_size("10mb")   # Lowercase not allowed
```

**Error Message Example:**
```
ValueError: buffer_size must be in format: <number><unit> 
where unit is B, KB, MB, GB, TB, or PB. 
Examples: '256KB', '10MB', '1GB'. Got: '10mb'
```

### 3. Duration/Size Parsing

Validators include parsing functions for comparisons:

```python
# Parse durations
parse_duration_to_seconds("30s")   # → 30
parse_duration_to_seconds("5m")    # → 300
parse_duration_to_seconds("2h")    # → 7200
parse_duration_to_seconds("1d")    # → 86400

# Parse sizes
parse_size_to_bytes("1KB")   # → 1024
parse_size_to_bytes("10MB")  # → 10485760
parse_size_to_bytes("1GB")   # → 1073741824
```

**Use Case:**
```python
# Validate heartbeat_timeout > heartbeat_period
period_secs = parse_duration_to_seconds(self.heartbeat_period)
timeout_secs = parse_duration_to_seconds(self.heartbeat_timeout)

if timeout_secs <= period_secs:
    raise ValueError(
        f"heartbeat_timeout ({self.heartbeat_timeout}) must be greater than "
        f"heartbeat_period ({self.heartbeat_period})"
    )
```

### 4. Warning Functions

Validators include warning functions for suboptimal configurations:

**Short Retention Warning:**
```python
warn_short_retention("24h", 7, "retention_period")
# UserWarning: retention_period of '24h' is quite short. 
# Consider at least 7 days for production workloads.
```

**Even Replication Factor Warning:**
```python
warn_even_replication_factor(4)
# UserWarning: replication_factor of 4 is even. 
# Consider using odd numbers (3, 5, 7) for proper quorum.
```

### 5. Service Reference Validation

Validates Kubernetes service FQDN format:

```python
# Valid
validate_service_reference(
    "mimir-distributor.oculus.svc.cluster.local:8080",
    "oculus"
)  # ✅

# Invalid - wrong namespace
validate_service_reference(
    "mimir.wrong-ns.svc.cluster.local",
    "oculus"
)  # ❌ raises ValueError
```

### 6. Positive Integer Validation

Validates positive integers with custom minimums:

```python
# Valid
validate_positive_int(100, "replicas")  # ✅

# Invalid - below minimum
validate_positive_int(0, "replicas")  # ❌ must be >= 1
validate_positive_int(5, "batch_size", min_value=10)  # ❌ must be >= 10
```

## Existing Model Validators Enhanced

The centralized validators module complements existing model-specific validators:

### Mimir Validators (Already Implemented in Prompts 01)

**`MimirLimitsConfig`:**
```python
@field_validator("ingestion_burst_size")
@classmethod
def burst_must_be_gte_rate(cls, v: int, info) -> int:
    rate = info.data.get("ingestion_rate", 10000)
    if v < rate:
        raise ValueError(
            f"ingestion_burst_size ({v}) must be >= ingestion_rate ({rate})"
        )
    return v
```

### Loki Validators (Already Implemented in Prompt 02)

**`LokiLimitsConfig`:**
```python
@field_validator("ingestion_rate_strategy_burst")
@classmethod
def validate_burst_size(cls, v: int, info) -> int:
    rate = info.data.get("ingestion_rate_strategy_rate", 10000)
    if v < rate:
        raise ValueError(
            f"ingestion_rate_strategy_burst ({v}) must be >= "
            f"ingestion_rate_strategy_rate ({rate})"
        )
    return v
```

### Tempo Validators (Already Implemented in Prompt 03)

**`TempoBlockConfig`:**
```python
@field_validator("bloom_filter_false_positive")
@classmethod
def validate_bloom_filter(cls, v: float) -> float:
    if v > 0.1:
        raise ValueError(
            "bloom_filter_false_positive should be <= 0.1 for good query performance"
        )
    return v
```

**`TempoIngesterSettings`:**
```python
@field_validator("max_block_duration")
@classmethod
def validate_block_duration(cls, v: str) -> str:
    match = re.match(r"(\d+)([smh])", v)
    if match:
        value, unit = int(match.group(1)), match.group(2)
        minutes = value * (60 if unit == "h" else 1 if unit == "m" else 1 / 60)
        if minutes < 5:
            raise ValueError(
                "max_block_duration should be at least 5m to avoid excessive block creation"
            )
    return v
```

## Integration with Existing Models

The centralized validators can be used in existing models:

```python
from oculus_operator.configs.validators import validate_duration, validate_size

class MyConfig(BaseConfig):
    timeout: str = Field(default="30s")
    buffer_size: str = Field(default="10MB")
    
    @field_validator("timeout")
    @classmethod
    def validate_timeout(cls, v: str) -> str:
        return validate_duration(v, "timeout")
    
    @field_validator("buffer_size")
    @classmethod
    def validate_buffer(cls, v: str) -> str:
        return validate_size(v, "buffer_size")
```

## Test Coverage Details

### Duration Validator Tests (4 tests)
- ✅ Valid durations (30s, 5m, 2h, 1d)
- ✅ None value handling
- ✅ Invalid formats (missing unit, invalid unit, non-numeric)
- ✅ Custom field names in errors

### Size Validator Tests (4 tests)
- ✅ Valid sizes (1B, 1KB, 10MB, 1GB, 100TB, 5PB)
- ✅ None value handling
- ✅ Invalid formats (missing unit, lowercase, wrong order)
- ✅ Custom field names in errors

### Parsing Tests (12 tests)
- ✅ Duration parsing (seconds, minutes, hours, days)
- ✅ Size parsing (B, KB, MB, GB, TB, PB)
- ✅ Invalid format handling

### Warning Tests (5 tests)
- ✅ Short retention triggers warning
- ✅ Adequate retention doesn't warn
- ✅ Even replication factor warns
- ✅ Odd replication factor doesn't warn
- ✅ Replication factor of 1 doesn't warn

### Service Reference Tests (5 tests)
- ✅ Valid service references with/without port
- ✅ Non-service references pass through
- ✅ Invalid namespace detection
- ✅ Invalid format detection

### Positive Integer Tests (4 tests)
- ✅ Valid positive integers
- ✅ Zero fails by default
- ✅ Negative values fail
- ✅ Custom minimum values

### Integration Scenario Tests (3 tests)
- ✅ Ingestion rate/burst validation
- ✅ Heartbeat timing validation
- ✅ Retention period with warnings

## Error Message Quality

All validators provide helpful, actionable error messages:

**Before (generic Pydantic error):**
```
ValidationError: 1 validation error for Config
timeout
  Input should be a valid string
```

**After (custom validator):**
```
ValidationError: 1 validation error for Config
timeout
  heartbeat_timeout must be in format: <number><unit> 
  where unit is s (seconds), m (minutes), h (hours), or d (days). 
  Examples: '30s', '5m', '2h', '1d'. Got: '30x'
```

## Benefits Delivered

### 1. Centralized Validation Logic
- Single source of truth for common formats
- Consistent validation across all components
- Easy to maintain and extend

### 2. Helpful Error Messages
- Clear format requirements
- Examples of valid values
- Field name context

### 3. Early Error Detection
- Catch configuration errors before deployment
- Prevent invalid Kubernetes resources
- Save debugging time

### 4. Warnings for Suboptimal Configs
- Non-fatal warnings for production concerns
- Guide users to best practices
- Don't block deployment for preferences

### 5. Type-Safe Parsing
- Convert strings to comparable values
- Enable cross-field validation
- Maintain type safety throughout

## Usage Examples

### Simple Field Validation

```python
from oculus_operator.configs.validators import validate_duration

class ServerConfig(BaseConfig):
    timeout: str = Field(default="30s")
    
    @field_validator("timeout")
    @classmethod
    def validate_timeout(cls, v: str) -> str:
        return validate_duration(v, "timeout")
```

### Cross-Field Validation with Parsing

```python
from oculus_operator.configs.validators import (
    validate_duration,
    parse_duration_to_seconds,
)
from pydantic import model_validator
from typing import Self

class RingConfig(BaseConfig):
    heartbeat_period: str = Field(default="15s")
    heartbeat_timeout: str = Field(default="1m")
    
    @field_validator("heartbeat_period", "heartbeat_timeout")
    @classmethod
    def validate_durations(cls, v: str, info) -> str:
        return validate_duration(v, info.field_name)
    
    @model_validator(mode="after")
    def validate_timeout_gt_period(self) -> Self:
        period_secs = parse_duration_to_seconds(self.heartbeat_period)
        timeout_secs = parse_duration_to_seconds(self.heartbeat_timeout)
        
        if timeout_secs <= period_secs:
            raise ValueError(
                f"heartbeat_timeout must be > heartbeat_period. "
                f"Got timeout={self.heartbeat_timeout}, period={self.heartbeat_period}"
            )
        return self
```

### Warning for Suboptimal Config

```python
from oculus_operator.configs.validators import (
    validate_duration,
    warn_short_retention,
)

class LimitsConfig(BaseConfig):
    retention_period: str = Field(default="168h")  # 7 days
    
    @field_validator("retention_period")
    @classmethod
    def validate_retention(cls, v: str) -> str:
        v = validate_duration(v, "retention_period")
        warn_short_retention(v, min_days=7, field_name="retention_period")
        return v
```

## Performance Notes

- Validators add minimal overhead
- Regex patterns are simple and efficient
- Parsing functions are O(1)
- No performance regressions observed
- All validation happens at model instantiation time

## Future Enhancements

Possible additions (not in current scope):

1. **Network Validators**
   - Validate URLs, IP addresses
   - Check endpoint reachability

2. **Resource Validators**
   - Kubernetes resource quantities (e.g., "100m", "1Gi")
   - Memory/CPU format validation

3. **Range Validators**
   - Port number ranges
   - Percentage ranges (0-100)

4. **File Path Validators**
   - Validate path formats
   - Check path safety

5. **Cross-Component Validators**
   - Validate configurations across multiple components
   - Check for conflicts (e.g., port collisions)

## Conclusion

The validation enhancement successfully delivers:

- ✅ Centralized validation logic for common formats
- ✅ 37 comprehensive tests (100% coverage)
- ✅ Helpful, actionable error messages
- ✅ Warning system for suboptimal configurations
- ✅ Type-safe parsing functions
- ✅ Integration with existing model validators

The validation infrastructure ensures that configuration errors are caught early with clear guidance for fixing them, significantly improving the user experience and reducing debugging time.

**Status**: ✅ Complete and production-ready
**Test Coverage**: 37/37 tests passing, 100% coverage for validators.py
**Next**: CRD Alignment (Prompt 07) or builder integration

