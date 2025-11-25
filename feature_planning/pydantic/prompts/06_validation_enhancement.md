# Prompt 06: Validation Enhancement

## Objective

Add comprehensive validation to Pydantic models to ensure configurations match upstream component requirements.

## Context

After creating the base Pydantic models (Prompts 01-04) and renderers (Prompt 05), we need to add validators that:
1. Enforce upstream configuration requirements
2. Provide helpful error messages
3. Catch common misconfigurations early

## Prerequisites

- Complete Prompts 01-05
- Review `CONFIG_VALIDATION.md` for identified issues

## Validation Categories

### 1. Duration/Size Format Validators

Create reusable validators for common formats:

```python
# oculus_operator/configs/validators.py

import re
from typing import Optional


def validate_duration(v: Optional[str], field_name: str = "duration") -> Optional[str]:
    """
    Validate duration format (e.g., 1s, 5m, 2h, 1d).
    
    Raises:
        ValueError: If format is invalid
    """
    if v is None:
        return v
    
    pattern = r"^(\d+)(s|m|h|d)$"
    if not re.match(pattern, v):
        raise ValueError(
            f"{field_name} must be in format: <number><unit> "
            f"where unit is s (seconds), m (minutes), h (hours), or d (days). "
            f"Examples: '30s', '5m', '2h', '1d'. Got: '{v}'"
        )
    return v


def validate_size(v: Optional[str], field_name: str = "size") -> Optional[str]:
    """
    Validate size format (e.g., 1KB, 10MB, 1GB).
    
    Raises:
        ValueError: If format is invalid
    """
    if v is None:
        return v
    
    pattern = r"^(\d+)(B|KB|MB|GB|TB|PB)$"
    if not re.match(pattern, v):
        raise ValueError(
            f"{field_name} must be in format: <number><unit> "
            f"where unit is B, KB, MB, GB, TB, or PB. "
            f"Examples: '256KB', '10MB', '1GB'. Got: '{v}'"
        )
    return v


def parse_duration_to_seconds(duration: str) -> int:
    """Convert duration string to seconds."""
    match = re.match(r"^(\d+)(s|m|h|d)$", duration)
    if not match:
        raise ValueError(f"Invalid duration format: {duration}")
    
    value = int(match.group(1))
    unit = match.group(2)
    
    multipliers = {"s": 1, "m": 60, "h": 3600, "d": 86400}
    return value * multipliers[unit]


def parse_size_to_bytes(size: str) -> int:
    """Convert size string to bytes."""
    match = re.match(r"^(\d+)(B|KB|MB|GB|TB|PB)$", size)
    if not match:
        raise ValueError(f"Invalid size format: {size}")
    
    value = int(match.group(1))
    unit = match.group(2)
    
    multipliers = {
        "B": 1,
        "KB": 1024,
        "MB": 1024**2,
        "GB": 1024**3,
        "TB": 1024**4,
        "PB": 1024**5,
    }
    return value * multipliers[unit]
```

### 2. Mimir-Specific Validators

```python
# oculus_operator/configs/mimir/validators.py

from pydantic import field_validator, model_validator
from typing import Self


class MimirLimitsConfig(BaseConfig):
    ingestion_rate: int = Field(default=10000, ge=0)
    ingestion_burst_size: int = Field(default=20000, ge=0)
    max_global_series_per_user: int = Field(default=150000, ge=0)
    max_global_series_per_metric: int = Field(default=20000, ge=0)
    compactor_blocks_retention_period: Optional[str] = Field(default=None)
    
    @field_validator("ingestion_burst_size")
    @classmethod
    def burst_must_be_gte_rate(cls, v: int, info) -> int:
        """Burst size must be >= ingestion rate."""
        rate = info.data.get("ingestion_rate", 10000)
        if v < rate:
            raise ValueError(
                f"ingestion_burst_size ({v}) must be >= ingestion_rate ({rate}). "
                f"Burst size allows temporary spikes above the average rate."
            )
        return v
    
    @field_validator("compactor_blocks_retention_period")
    @classmethod
    def validate_retention_period(cls, v: Optional[str]) -> Optional[str]:
        """Validate and warn about short retention periods."""
        if v is None:
            return v
        
        v = validate_duration(v, "compactor_blocks_retention_period")
        
        # Warning for short retention
        seconds = parse_duration_to_seconds(v)
        if seconds < 7 * 24 * 3600:  # Less than 7 days
            import warnings
            warnings.warn(
                f"compactor_blocks_retention_period of '{v}' is quite short. "
                f"Consider at least 7 days (168h) for production workloads."
            )
        return v
    
    @field_validator("max_global_series_per_metric")
    @classmethod
    def validate_series_per_metric(cls, v: int, info) -> int:
        """Ensure per-metric limit is less than per-user limit."""
        per_user = info.data.get("max_global_series_per_user", 150000)
        if v > per_user:
            raise ValueError(
                f"max_global_series_per_metric ({v}) cannot exceed "
                f"max_global_series_per_user ({per_user})"
            )
        return v


class MimirRingConfig(BaseConfig):
    replication_factor: int = Field(default=3, ge=1)
    num_tokens: int = Field(default=512, ge=1)
    heartbeat_period: str = Field(default="15s")
    heartbeat_timeout: str = Field(default="1m")
    
    @field_validator("replication_factor")
    @classmethod
    def validate_replication_factor(cls, v: int) -> int:
        """Validate replication factor for quorum."""
        if v > 1 and v % 2 == 0:
            import warnings
            warnings.warn(
                f"replication_factor of {v} is even. "
                f"Consider using odd numbers (3, 5, 7) for proper quorum."
            )
        return v
    
    @model_validator(mode="after")
    def validate_heartbeat_timeout(self) -> Self:
        """Ensure heartbeat timeout > heartbeat period."""
        period_seconds = parse_duration_to_seconds(self.heartbeat_period)
        timeout_seconds = parse_duration_to_seconds(self.heartbeat_timeout)
        
        if timeout_seconds <= period_seconds:
            raise ValueError(
                f"heartbeat_timeout ({self.heartbeat_timeout}) must be greater than "
                f"heartbeat_period ({self.heartbeat_period})"
            )
        return self
```

### 3. Loki-Specific Validators

```python
# oculus_operator/configs/loki/validators.py

class LokiSchemaEntry(BaseConfig):
    from_date: str = Field(alias="from")
    store: Literal["tsdb", "boltdb-shipper"] = "tsdb"
    schema: Literal["v11", "v12", "v13"] = "v13"
    
    @field_validator("from_date")
    @classmethod
    def validate_from_date(cls, v: str) -> str:
        """Validate date format YYYY-MM-DD."""
        import re
        from datetime import datetime
        
        pattern = r"^\d{4}-\d{2}-\d{2}$"
        if not re.match(pattern, v):
            raise ValueError(
                f"from date must be in YYYY-MM-DD format. Got: '{v}'"
            )
        
        # Validate it's a real date
        try:
            datetime.strptime(v, "%Y-%m-%d")
        except ValueError:
            raise ValueError(f"Invalid date: '{v}'")
        
        return v
    
    @model_validator(mode="after")
    def validate_store_schema_compatibility(self) -> Self:
        """Ensure store and schema versions are compatible."""
        if self.store == "tsdb" and self.schema in ["v11", "v12"]:
            raise ValueError(
                f"Schema {self.schema} is not compatible with tsdb store. "
                f"Use schema v13 with tsdb."
            )
        return self


class LokiLimitsConfig(BaseConfig):
    reject_old_samples_max_age: str = Field(default="168h")
    ingestion_rate_mb: int = Field(default=16, ge=1)
    ingestion_burst_size_mb: int = Field(default=32, ge=1)
    per_stream_rate_limit: str = Field(default="3MB")
    per_stream_rate_limit_burst: str = Field(default="15MB")
    
    @field_validator("reject_old_samples_max_age")
    @classmethod
    def validate_max_age(cls, v: str) -> str:
        return validate_duration(v, "reject_old_samples_max_age")
    
    @field_validator("per_stream_rate_limit", "per_stream_rate_limit_burst")
    @classmethod
    def validate_stream_rate(cls, v: str, info) -> str:
        return validate_size(v, info.field_name)
    
    @model_validator(mode="after")
    def validate_burst_gte_rate(self) -> Self:
        """Ensure burst limits are >= base limits."""
        rate_bytes = parse_size_to_bytes(self.per_stream_rate_limit)
        burst_bytes = parse_size_to_bytes(self.per_stream_rate_limit_burst)
        
        if burst_bytes < rate_bytes:
            raise ValueError(
                f"per_stream_rate_limit_burst ({self.per_stream_rate_limit_burst}) "
                f"must be >= per_stream_rate_limit ({self.per_stream_rate_limit})"
            )
        return self
```

### 4. Tempo-Specific Validators

```python
# oculus_operator/configs/tempo/validators.py

class TempoIngesterSettings(BaseConfig):
    max_block_duration: str = Field(default="30m")
    max_block_bytes: int = Field(default=1073741824)
    trace_idle_period: str = Field(default="10s")
    flush_check_period: str = Field(default="10s")
    
    @field_validator("max_block_duration")
    @classmethod
    def validate_block_duration(cls, v: str) -> str:
        v = validate_duration(v, "max_block_duration")
        
        seconds = parse_duration_to_seconds(v)
        if seconds < 5 * 60:  # Less than 5 minutes
            raise ValueError(
                f"max_block_duration of '{v}' is too short. "
                f"Minimum recommended is 5m to avoid excessive block creation. "
                f"Default is 30m."
            )
        return v
    
    @field_validator("max_block_bytes")
    @classmethod
    def validate_block_bytes(cls, v: int) -> int:
        """Validate block size is reasonable."""
        if v < 10 * 1024 * 1024:  # Less than 10MB
            raise ValueError(
                f"max_block_bytes of {v} bytes is too small. "
                f"Minimum recommended is 10MB (10485760 bytes)."
            )
        if v > 10 * 1024 * 1024 * 1024:  # More than 10GB
            raise ValueError(
                f"max_block_bytes of {v} bytes is too large. "
                f"Maximum recommended is 10GB."
            )
        return v


class TempoBlockConfig(BaseConfig):
    bloom_filter_false_positive: float = Field(default=0.01)
    
    @field_validator("bloom_filter_false_positive")
    @classmethod
    def validate_bloom_filter(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("bloom_filter_false_positive must be positive")
        if v > 0.1:
            raise ValueError(
                f"bloom_filter_false_positive of {v} is too high. "
                f"Maximum recommended is 0.1 (10%). Default is 0.01 (1%)."
            )
        if v > 0.05:
            import warnings
            warnings.warn(
                f"bloom_filter_false_positive of {v} may reduce query accuracy. "
                f"Consider using 0.01 (1%) for better performance."
            )
        return v
```

### 5. Cross-Model Validators

```python
# oculus_operator/configs/validators.py (add to existing file)

def validate_port_conflicts(configs: list[BaseConfig]) -> None:
    """Ensure no port conflicts across configurations."""
    seen_ports = {}
    
    for config in configs:
        if hasattr(config, "server"):
            http_port = config.server.http_listen_port
            grpc_port = config.server.grpc_listen_port
            
            for port, protocol in [(http_port, "HTTP"), (grpc_port, "gRPC")]:
                if port in seen_ports:
                    existing = seen_ports[port]
                    raise ValueError(
                        f"Port conflict: {port} is used by both "
                        f"{existing['component']} ({existing['protocol']}) and "
                        f"{config.__class__.__name__} ({protocol})"
                    )
                seen_ports[port] = {
                    "component": config.__class__.__name__,
                    "protocol": protocol,
                }


def validate_service_references(config: BaseConfig, namespace: str) -> None:
    """Validate that service references are correct FQDN format."""
    import re
    
    fqdn_pattern = rf"^[\w-]+\.{re.escape(namespace)}\.svc\.cluster\.local(:\d+)?$"
    
    def check_value(value: str, path: str) -> None:
        if ".svc.cluster.local" in value and not re.match(fqdn_pattern, value):
            raise ValueError(
                f"Invalid service reference at {path}: '{value}'. "
                f"Expected format: <service>.{namespace}.svc.cluster.local[:port]"
            )
    
    def walk_config(obj, path=""):
        if isinstance(obj, str):
            check_value(obj, path)
        elif isinstance(obj, dict):
            for k, v in obj.items():
                walk_config(v, f"{path}.{k}")
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                walk_config(v, f"{path}[{i}]")
    
    walk_config(config.model_dump())
```

## Unit Tests for Validators

```python
# tests/test_configs/test_validators.py

import pytest
from pydantic import ValidationError
from oculus_operator.configs.validators import (
    validate_duration,
    validate_size,
    parse_duration_to_seconds,
)
from oculus_operator.configs.mimir.limits import MimirLimitsConfig
from oculus_operator.configs.loki.limits import LokiLimitsConfig


class TestDurationValidator:
    def test_valid_durations(self):
        assert validate_duration("30s") == "30s"
        assert validate_duration("5m") == "5m"
        assert validate_duration("2h") == "2h"
        assert validate_duration("1d") == "1d"
    
    def test_invalid_durations(self):
        with pytest.raises(ValueError, match="must be in format"):
            validate_duration("30")  # Missing unit
        with pytest.raises(ValueError, match="must be in format"):
            validate_duration("30x")  # Invalid unit
        with pytest.raises(ValueError, match="must be in format"):
            validate_duration("abc")  # Not a number


class TestSizeValidator:
    def test_valid_sizes(self):
        assert validate_size("1KB") == "1KB"
        assert validate_size("10MB") == "10MB"
        assert validate_size("1GB") == "1GB"
    
    def test_invalid_sizes(self):
        with pytest.raises(ValueError, match="must be in format"):
            validate_size("10")  # Missing unit
        with pytest.raises(ValueError, match="must be in format"):
            validate_size("10mb")  # Lowercase not allowed


class TestMimirLimitsValidation:
    def test_burst_less_than_rate_fails(self):
        with pytest.raises(ValidationError) as exc_info:
            MimirLimitsConfig(
                ingestion_rate=10000,
                ingestion_burst_size=5000,
            )
        assert "must be >= ingestion_rate" in str(exc_info.value)
    
    def test_series_per_metric_exceeds_per_user_fails(self):
        with pytest.raises(ValidationError) as exc_info:
            MimirLimitsConfig(
                max_global_series_per_user=100000,
                max_global_series_per_metric=200000,
            )
        assert "cannot exceed" in str(exc_info.value)


class TestLokiSchemaValidation:
    def test_invalid_date_format(self):
        with pytest.raises(ValidationError) as exc_info:
            LokiSchemaEntry(**{"from": "2020/10/24"})
        assert "YYYY-MM-DD" in str(exc_info.value)
    
    def test_tsdb_requires_v13(self):
        with pytest.raises(ValidationError) as exc_info:
            LokiSchemaEntry(**{
                "from": "2020-10-24",
                "store": "tsdb",
                "schema": "v11",
            })
        assert "not compatible with tsdb" in str(exc_info.value)
```

## Expected Outcome

- Comprehensive validators for all configuration models
- Helpful error messages guiding users to fix issues
- Warnings for suboptimal configurations
- Cross-model validation for complex constraints

## Next Steps

After completing this task:
1. Run all tests: `pytest tests/test_configs/test_validators.py`
2. Proceed to Prompt 07: CRD Alignment

