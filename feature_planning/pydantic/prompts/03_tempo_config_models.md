# Prompt 03: Tempo Configuration Pydantic Models

## Objective

Create comprehensive Pydantic models for Grafana Tempo configuration, enabling type-safe configuration generation and validation.

## Context

The oculus-operator currently generates Tempo configurations using f-string templates in `oculus_operator/templates/tempo_config.py`. We need to replace this with Pydantic models that match the Tempo configuration schema.

## Reference Documentation

- Tempo Configuration: https://grafana.com/docs/tempo/latest/configuration/
- Tempo Configuration Reference: https://grafana.com/docs/tempo/latest/configuration/

## Prerequisites

- Complete Prompt 01 (Mimir config models) - base classes required
- Review current `templates/tempo_config.py` for field mapping

## Files to Create

### 1. `oculus_operator/configs/tempo/__init__.py`

```python
"""Tempo configuration models."""

from oculus_operator.configs.tempo.common import (
    TempoServerConfig,
    TempoMemberlistConfig,
)
from oculus_operator.configs.tempo.storage import (
    TempoS3Config,
    TempoPoolConfig,
    TempoBlockConfig,
    TempoWALConfig,
    TempoTraceStorageConfig,
    TempoStorageConfig,
)
from oculus_operator.configs.tempo.receivers import (
    TempoOTLPConfig,
    TempoJaegerConfig,
    TempoZipkinConfig,
    TempoReceiversConfig,
)
from oculus_operator.configs.tempo.distributor import TempoDistributorFullConfig
from oculus_operator.configs.tempo.ingester import TempoIngesterFullConfig
from oculus_operator.configs.tempo.querier import TempoQuerierFullConfig
from oculus_operator.configs.tempo.compactor import TempoCompactorFullConfig

__all__ = [
    "TempoServerConfig",
    "TempoMemberlistConfig",
    "TempoS3Config",
    "TempoPoolConfig",
    "TempoBlockConfig",
    "TempoWALConfig",
    "TempoTraceStorageConfig",
    "TempoStorageConfig",
    "TempoOTLPConfig",
    "TempoJaegerConfig",
    "TempoZipkinConfig",
    "TempoReceiversConfig",
    "TempoDistributorFullConfig",
    "TempoIngesterFullConfig",
    "TempoQuerierFullConfig",
    "TempoCompactorFullConfig",
]
```

### 2. `oculus_operator/configs/tempo/common.py`

```python
"""Common Tempo configuration models."""

from typing import List
from pydantic import Field
from oculus_operator.configs.base import BaseConfig, LogLevel


class TempoServerConfig(BaseConfig):
    """Tempo server configuration."""
    
    http_listen_port: int = Field(default=3200, ge=1, le=65535)
    grpc_listen_port: int = Field(default=9095, ge=1, le=65535)
    log_level: LogLevel = Field(default=LogLevel.INFO)


class TempoMemberlistConfig(BaseConfig):
    """Memberlist configuration for Tempo clustering."""
    
    join_members: List[str] = Field(default_factory=list)
    bind_port: int = Field(default=7946, ge=1, le=65535)
    
    @classmethod
    def for_namespace(cls, namespace: str) -> "TempoMemberlistConfig":
        """Create memberlist config with FQDN join members."""
        return cls(
            join_members=[
                f"tempo-distributor.{namespace}.svc.cluster.local:7946",
                f"tempo-ingester.{namespace}.svc.cluster.local:7946",
                f"tempo-querier.{namespace}.svc.cluster.local:7946",
                f"tempo-compactor.{namespace}.svc.cluster.local:7946",
            ],
            bind_port=7946,
        )
```

### 3. `oculus_operator/configs/tempo/storage.py`

```python
"""Tempo storage configuration models."""

from typing import Optional
from pydantic import Field, field_validator
from oculus_operator.configs.base import BaseConfig


class TempoS3Config(BaseConfig):
    """S3 configuration for Tempo."""
    
    bucket: str = Field(default="${TEMPO_BUCKET_NAME:-tempo-data}")
    endpoint: str = Field(default="${S3_ENDPOINT}")
    region: str = Field(default="${S3_REGION:-us-east-1}")
    insecure: bool = Field(default=True)
    # Force path style is typically needed for MinIO
    forcepathstyle: Optional[bool] = Field(default=None)


class TempoPoolConfig(BaseConfig):
    """Pool configuration for trace storage."""
    
    max_workers: int = Field(default=100, ge=1)
    queue_depth: int = Field(default=10000, ge=1)


class TempoBlockConfig(BaseConfig):
    """Block configuration for trace storage."""
    
    bloom_filter_false_positive: float = Field(default=0.01, gt=0, lt=1)
    
    @field_validator("bloom_filter_false_positive")
    @classmethod
    def validate_bloom_filter(cls, v: float) -> float:
        """Ensure bloom filter false positive rate is reasonable."""
        if v > 0.1:
            raise ValueError("bloom_filter_false_positive should be <= 0.1 for good query performance")
        return v


class TempoWALConfig(BaseConfig):
    """WAL (Write-Ahead Log) configuration."""
    
    path: str = Field(default="/var/tempo/wal")


class TempoLocalConfig(BaseConfig):
    """Local storage configuration."""
    
    path: str = Field(default="/var/tempo/blocks")


class TempoTraceStorageConfig(BaseConfig):
    """Trace storage configuration."""
    
    backend: str = Field(default="s3")
    s3: Optional[TempoS3Config] = Field(default=None)
    pool: TempoPoolConfig = Field(default_factory=TempoPoolConfig)
    block: TempoBlockConfig = Field(default_factory=TempoBlockConfig)
    wal: TempoWALConfig = Field(default_factory=TempoWALConfig)
    local: Optional[TempoLocalConfig] = Field(default=None)


class TempoStorageConfig(BaseConfig):
    """Top-level storage configuration."""
    
    trace: TempoTraceStorageConfig
```

### 4. `oculus_operator/configs/tempo/receivers.py`

```python
"""Tempo receiver configuration models."""

from typing import Optional
from pydantic import Field
from oculus_operator.configs.base import BaseConfig


class TempoGRPCEndpointConfig(BaseConfig):
    """GRPC endpoint configuration."""
    
    endpoint: str = Field(default="0.0.0.0:4317")


class TempoHTTPEndpointConfig(BaseConfig):
    """HTTP endpoint configuration."""
    
    endpoint: str = Field(default="0.0.0.0:4318")


class TempoOTLPProtocolsConfig(BaseConfig):
    """OTLP protocols configuration."""
    
    grpc: TempoGRPCEndpointConfig = Field(default_factory=TempoGRPCEndpointConfig)
    http: TempoHTTPEndpointConfig = Field(default_factory=TempoHTTPEndpointConfig)


class TempoOTLPConfig(BaseConfig):
    """OTLP receiver configuration."""
    
    protocols: TempoOTLPProtocolsConfig = Field(default_factory=TempoOTLPProtocolsConfig)


class TempoJaegerThriftHTTPConfig(BaseConfig):
    """Jaeger Thrift HTTP configuration."""
    
    endpoint: str = Field(default="0.0.0.0:14268")


class TempoJaegerGRPCConfig(BaseConfig):
    """Jaeger gRPC configuration."""
    
    endpoint: str = Field(default="0.0.0.0:14250")


class TempoJaegerProtocolsConfig(BaseConfig):
    """Jaeger protocols configuration."""
    
    thrift_http: TempoJaegerThriftHTTPConfig = Field(default_factory=TempoJaegerThriftHTTPConfig)
    grpc: TempoJaegerGRPCConfig = Field(default_factory=TempoJaegerGRPCConfig)


class TempoJaegerConfig(BaseConfig):
    """Jaeger receiver configuration."""
    
    protocols: TempoJaegerProtocolsConfig = Field(default_factory=TempoJaegerProtocolsConfig)


class TempoZipkinConfig(BaseConfig):
    """Zipkin receiver configuration."""
    
    endpoint: str = Field(default="0.0.0.0:9411")


class TempoReceiversConfig(BaseConfig):
    """All receivers configuration."""
    
    otlp: TempoOTLPConfig = Field(default_factory=TempoOTLPConfig)
    jaeger: TempoJaegerConfig = Field(default_factory=TempoJaegerConfig)
    zipkin: TempoZipkinConfig = Field(default_factory=TempoZipkinConfig)
```

### 5. `oculus_operator/configs/tempo/metrics_generator.py`

```python
"""Tempo metrics generator configuration."""

from typing import Optional, List, Dict
from pydantic import Field
from oculus_operator.configs.base import BaseConfig


class TempoMetricsRemoteWriteConfig(BaseConfig):
    """Remote write configuration for metrics generator."""
    
    url: str = Field(...)
    send_exemplars: bool = Field(default=True)


class TempoMetricsStorageConfig(BaseConfig):
    """Storage configuration for metrics generator."""
    
    path: str = Field(default="/var/tempo/generator/wal")
    remote_write: List[TempoMetricsRemoteWriteConfig] = Field(default_factory=list)


class TempoMetricsRegistryConfig(BaseConfig):
    """Registry configuration for metrics generator."""
    
    external_labels: Dict[str, str] = Field(default_factory=dict)


class TempoMetricsGeneratorConfig(BaseConfig):
    """Metrics generator configuration."""
    
    registry: TempoMetricsRegistryConfig = Field(default_factory=TempoMetricsRegistryConfig)
    storage: TempoMetricsStorageConfig = Field(default_factory=TempoMetricsStorageConfig)
    
    @classmethod
    def for_namespace(cls, namespace: str) -> "TempoMetricsGeneratorConfig":
        """Create metrics generator config for a namespace."""
        return cls(
            registry=TempoMetricsRegistryConfig(
                external_labels={
                    "source": "tempo",
                    "cluster": "oculus",
                }
            ),
            storage=TempoMetricsStorageConfig(
                path="/var/tempo/generator/wal",
                remote_write=[
                    TempoMetricsRemoteWriteConfig(
                        url=f"http://mimir-distributor.{namespace}.svc.cluster.local:8080/api/v1/push",
                        send_exemplars=True,
                    )
                ],
            ),
        )
```

### 6. `oculus_operator/configs/tempo/distributor.py`

```python
"""Tempo Distributor configuration."""

from pydantic import Field
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.tempo.common import TempoServerConfig, TempoMemberlistConfig
from oculus_operator.configs.tempo.storage import (
    TempoStorageConfig,
    TempoTraceStorageConfig,
    TempoS3Config,
)
from oculus_operator.configs.tempo.receivers import TempoReceiversConfig
from oculus_operator.configs.tempo.metrics_generator import TempoMetricsGeneratorConfig


class TempoDistributorSettings(BaseConfig):
    """Distributor-specific settings."""
    
    receivers: TempoReceiversConfig = Field(default_factory=TempoReceiversConfig)


class TempoDistributorFullConfig(BaseConfig):
    """Complete Tempo Distributor configuration."""
    
    # Metadata (not serialized)
    namespace: str = Field(..., exclude=True)
    
    server: TempoServerConfig = Field(default_factory=TempoServerConfig)
    
    distributor: TempoDistributorSettings = Field(default_factory=TempoDistributorSettings)
    
    memberlist: TempoMemberlistConfig
    
    storage: TempoStorageConfig
    
    metrics_generator: TempoMetricsGeneratorConfig
    
    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
    ) -> "TempoDistributorFullConfig":
        """Create config from OculusSpec parameters."""
        return cls(
            namespace=namespace,
            memberlist=TempoMemberlistConfig.for_namespace(namespace),
            storage=TempoStorageConfig(
                trace=TempoTraceStorageConfig(
                    backend="s3",
                    s3=TempoS3Config(
                        bucket=bucket_name or "${TEMPO_BUCKET_NAME:-tempo-data}",
                        endpoint=s3_endpoint or "${S3_ENDPOINT}",
                        region=s3_region or "${S3_REGION:-us-east-1}",
                    ),
                ),
            ),
            metrics_generator=TempoMetricsGeneratorConfig.for_namespace(namespace),
        )
```

### 7. `oculus_operator/configs/tempo/ingester.py`

```python
"""Tempo Ingester configuration."""

from pydantic import Field, field_validator
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.tempo.common import TempoServerConfig, TempoMemberlistConfig
from oculus_operator.configs.tempo.storage import (
    TempoStorageConfig,
    TempoTraceStorageConfig,
    TempoS3Config,
)


class TempoIngesterSettings(BaseConfig):
    """Ingester-specific settings."""
    
    max_block_duration: str = Field(default="30m")
    max_block_bytes: int = Field(default=1073741824)  # 1GB
    trace_idle_period: str = Field(default="10s")
    flush_check_period: str = Field(default="10s")
    concurrent_flushes: int = Field(default=4, ge=1)
    
    @field_validator("max_block_duration")
    @classmethod
    def validate_block_duration(cls, v: str) -> str:
        """Warn if block duration is too short."""
        import re
        match = re.match(r"(\d+)([smh])", v)
        if match:
            value, unit = int(match.group(1)), match.group(2)
            minutes = value * (60 if unit == "h" else 1 if unit == "m" else 1/60)
            if minutes < 5:
                raise ValueError("max_block_duration should be at least 5m to avoid excessive block creation")
        return v


class TempoIngesterFullConfig(BaseConfig):
    """Complete Tempo Ingester configuration."""
    
    namespace: str = Field(..., exclude=True)
    
    server: TempoServerConfig = Field(default_factory=TempoServerConfig)
    
    ingester: TempoIngesterSettings = Field(default_factory=TempoIngesterSettings)
    
    memberlist: TempoMemberlistConfig
    
    storage: TempoStorageConfig
    
    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
    ) -> "TempoIngesterFullConfig":
        """Create config from OculusSpec parameters."""
        return cls(
            namespace=namespace,
            memberlist=TempoMemberlistConfig.for_namespace(namespace),
            storage=TempoStorageConfig(
                trace=TempoTraceStorageConfig(
                    backend="s3",
                    s3=TempoS3Config(
                        bucket=bucket_name or "${TEMPO_BUCKET_NAME:-tempo-data}",
                        endpoint=s3_endpoint or "${S3_ENDPOINT}",
                        region=s3_region or "${S3_REGION:-us-east-1}",
                    ),
                ),
            ),
        )
```

### 8-9. Additional Component Configs

Create similar files for:
- `oculus_operator/configs/tempo/querier.py` - TempoQuerierFullConfig
- `oculus_operator/configs/tempo/compactor.py` - TempoCompactorFullConfig

## Key Differences from Mimir/Loki

1. **Receivers**: Tempo has unique receiver configuration for OTLP, Jaeger, and Zipkin
2. **Metrics Generator**: Tempo can generate metrics from traces
3. **Storage Structure**: Uses `storage.trace` hierarchy
4. **Field Names**: Uses `bucket` instead of `bucket_name`

## Validation Steps

1. **Run Type Checks**:
```bash
mypy oculus_operator/configs/tempo/
```

2. **Create Unit Tests** in `tests/test_configs/test_tempo_configs.py`:

```python
import pytest
from pydantic import ValidationError
from oculus_operator.configs.tempo import (
    TempoDistributorFullConfig,
    TempoIngesterSettings,
    TempoBlockConfig,
)


class TestTempoDistributorConfig:
    def test_from_oculus_spec(self):
        config = TempoDistributorFullConfig.from_oculus_spec(
            namespace="oculus",
            s3_endpoint="http://minio:9000",
            bucket_name="tempo-data",
            s3_region="us-east-1",
        )
        assert config.storage.trace.backend == "s3"
        assert len(config.memberlist.join_members) == 4
    
    def test_receivers_defaults(self):
        config = TempoDistributorFullConfig.from_oculus_spec(...)
        assert config.distributor.receivers.otlp.protocols.grpc.endpoint == "0.0.0.0:4317"
        assert config.distributor.receivers.jaeger.protocols.thrift_http.endpoint == "0.0.0.0:14268"


class TestTempoIngesterSettings:
    def test_block_duration_validation(self):
        # Valid duration
        settings = TempoIngesterSettings(max_block_duration="30m")
        assert settings.max_block_duration == "30m"
        
        # Too short duration
        with pytest.raises(ValidationError):
            TempoIngesterSettings(max_block_duration="1m")


class TestTempoBlockConfig:
    def test_bloom_filter_validation(self):
        # Valid false positive rate
        config = TempoBlockConfig(bloom_filter_false_positive=0.01)
        assert config.bloom_filter_false_positive == 0.01
        
        # Too high false positive rate
        with pytest.raises(ValidationError):
            TempoBlockConfig(bloom_filter_false_positive=0.2)
```

## Expected Outcome

- Complete Pydantic models for all Tempo configurations
- Type-safe receiver configuration
- Proper validation for storage and ingester settings
- Clean YAML serialization

## Next Steps

After completing this task:
1. Run all tests: `pytest tests/test_configs/test_tempo_configs.py`
2. Proceed to Prompt 04: Grafana Configuration Models

