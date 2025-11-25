# Prompt 01: Mimir Configuration Pydantic Models

## Objective

Create comprehensive Pydantic models for Grafana Mimir configuration, enabling type-safe configuration generation and validation.

## Context

The oculus-operator currently generates Mimir configurations using f-string templates in `oculus_operator/templates/mimir_config.py`. We need to replace this with Pydantic models that:
1. Provide full type safety
2. Enable IDE autocompletion
3. Validate configurations against Mimir requirements
4. Serialize to YAML for ConfigMaps

## Reference Documentation

- Mimir Configuration: https://grafana.com/docs/mimir/latest/configure/
- Mimir Configuration Reference: https://grafana.com/docs/mimir/latest/configure/configuration-parameters/

## Files to Create

### 1. `oculus_operator/configs/__init__.py`

```python
"""Configuration models for observability components."""

from oculus_operator.configs.base import BaseConfig, LogLevel
```

### 2. `oculus_operator/configs/base.py`

```python
"""Base configuration classes and common types."""

from enum import Enum
from typing import Any
from pydantic import BaseModel, ConfigDict
import yaml


class LogLevel(str, Enum):
    DEBUG = "debug"
    INFO = "info"
    WARN = "warn"
    ERROR = "error"


class BaseConfig(BaseModel):
    """Base class for all configuration models."""
    
    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
        validate_default=True,
        extra="forbid",
    )
    
    def to_yaml(self) -> str:
        """Serialize to YAML string."""
        return yaml.dump(
            self.model_dump(exclude_none=True, by_alias=False),
            default_flow_style=False,
            sort_keys=False,
            allow_unicode=True,
        )
    
    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary."""
        return self.model_dump(exclude_none=True, by_alias=False)
```

### 3. `oculus_operator/configs/mimir/__init__.py`

```python
"""Mimir configuration models."""

from oculus_operator.configs.mimir.common import (
    MimirServerConfig,
    MimirActivityTrackerConfig,
    MimirMemberlistConfig,
    MimirConsulConfig,
    MimirKVStoreConfig,
    MimirRingConfig,
)
from oculus_operator.configs.mimir.storage import (
    MimirS3Config,
    MimirStorageConfig,
    MimirBlocksStorageConfig,
    MimirTSDBConfig,
    MimirBucketStoreConfig,
)
from oculus_operator.configs.mimir.limits import MimirLimitsConfig
from oculus_operator.configs.mimir.distributor import MimirDistributorFullConfig
from oculus_operator.configs.mimir.ingester import MimirIngesterFullConfig
from oculus_operator.configs.mimir.querier import MimirQuerierFullConfig
from oculus_operator.configs.mimir.query_frontend import MimirQueryFrontendFullConfig
from oculus_operator.configs.mimir.store_gateway import MimirStoreGatewayFullConfig
from oculus_operator.configs.mimir.compactor import MimirCompactorFullConfig

__all__ = [
    # Common
    "MimirServerConfig",
    "MimirActivityTrackerConfig",
    "MimirMemberlistConfig",
    "MimirConsulConfig",
    "MimirKVStoreConfig",
    "MimirRingConfig",
    # Storage
    "MimirS3Config",
    "MimirStorageConfig",
    "MimirBlocksStorageConfig",
    "MimirTSDBConfig",
    "MimirBucketStoreConfig",
    # Limits
    "MimirLimitsConfig",
    # Component configs
    "MimirDistributorFullConfig",
    "MimirIngesterFullConfig",
    "MimirQuerierFullConfig",
    "MimirQueryFrontendFullConfig",
    "MimirStoreGatewayFullConfig",
    "MimirCompactorFullConfig",
]
```

### 4. `oculus_operator/configs/mimir/common.py`

Create models for shared Mimir configuration sections:

```python
"""Common Mimir configuration models."""

from typing import Optional, List
from pydantic import Field
from oculus_operator.configs.base import BaseConfig, LogLevel


class MimirServerConfig(BaseConfig):
    """Mimir server configuration."""
    
    http_listen_port: int = Field(default=8080, ge=1, le=65535)
    grpc_listen_port: int = Field(default=9095, ge=1, le=65535)
    log_level: LogLevel = Field(default=LogLevel.INFO)
    http_listen_address: Optional[str] = Field(default=None)
    grpc_listen_address: Optional[str] = Field(default=None)


class MimirActivityTrackerConfig(BaseConfig):
    """Mimir activity tracker configuration."""
    
    filepath: str = Field(default="/tmp/metrics-activity.log")
    max_entries: int = Field(default=1024, ge=0)


class MimirConsulConfig(BaseConfig):
    """Consul KV store configuration for Mimir."""
    
    host: str = Field(...)  # Required
    http_client_timeout: str = Field(default="20s")
    consistent_reads: bool = Field(default=True)


class MimirKVStoreConfig(BaseConfig):
    """KV store configuration for Mimir rings."""
    
    store: str = Field(default="consul")  # consul, etcd, memberlist
    consul: Optional[MimirConsulConfig] = Field(default=None)


class MimirRingConfig(BaseConfig):
    """Ring configuration for Mimir components."""
    
    kvstore: MimirKVStoreConfig
    heartbeat_period: str = Field(default="15s")
    heartbeat_timeout: str = Field(default="1m")
    replication_factor: int = Field(default=3, ge=1)
    num_tokens: int = Field(default=512, ge=1)
    final_sleep: str = Field(default="0s")


class MimirMemberlistConfig(BaseConfig):
    """Memberlist configuration for Mimir."""
    
    node_name: str = Field(...)
    randomize_node_name: bool = Field(default=True)
    abort_if_cluster_join_fails: bool = Field(default=False)
    bind_addr: List[str] = Field(default=["0.0.0.0"])
    bind_port: int = Field(default=7946)
    join_members: List[str] = Field(default_factory=list)
```

### 5. `oculus_operator/configs/mimir/storage.py`

Create models for Mimir storage configuration:

```python
"""Mimir storage configuration models."""

from typing import Optional
from pydantic import Field
from oculus_operator.configs.base import BaseConfig


class MimirS3Config(BaseConfig):
    """S3 storage configuration for Mimir."""
    
    endpoint: str = Field(default="${S3_ENDPOINT}")
    bucket_name: str = Field(default="${MIMIR_BUCKET_NAME:-mimir-data}")
    region: str = Field(default="${S3_REGION:-us-east-1}")
    insecure: bool = Field(default=True)
    # Access credentials should come from environment variables
    # access_key_id and secret_access_key are NOT included in config file


class MimirStorageConfig(BaseConfig):
    """Common storage configuration."""
    
    backend: str = Field(default="s3")
    s3: MimirS3Config


class MimirCommonConfig(BaseConfig):
    """Common configuration section."""
    
    storage: MimirStorageConfig


class MimirTSDBConfig(BaseConfig):
    """TSDB configuration for ingesters."""
    
    dir: str = Field(default="/data")


class MimirBucketStoreConfig(BaseConfig):
    """Bucket store configuration."""
    
    sync_dir: str = Field(default="/data/tsdb-sync")


class MimirBlocksStorageConfig(BaseConfig):
    """Blocks storage configuration."""
    
    backend: str = Field(default="s3")
    s3: Optional[MimirS3Config] = Field(default=None)
    tsdb: Optional[MimirTSDBConfig] = Field(default=None)
    bucket_store: Optional[MimirBucketStoreConfig] = Field(default=None)
```

### 6. `oculus_operator/configs/mimir/limits.py`

```python
"""Mimir limits configuration."""

from typing import Optional
from pydantic import Field, field_validator
from oculus_operator.configs.base import BaseConfig


class MimirLimitsConfig(BaseConfig):
    """Mimir limits configuration."""
    
    # Ingestion limits
    ingestion_rate: int = Field(default=10000, ge=0)
    ingestion_burst_size: int = Field(default=20000, ge=0)
    
    # Series limits
    max_global_series_per_user: int = Field(default=150000, ge=0)
    max_global_series_per_metric: int = Field(default=20000, ge=0)
    
    # Query limits
    max_query_parallelism: Optional[int] = Field(default=None, ge=1)
    max_cache_freshness: Optional[str] = Field(default=None)
    
    # Compactor limits
    compactor_blocks_retention_period: Optional[str] = Field(default=None)
    
    @field_validator("ingestion_burst_size")
    @classmethod
    def validate_burst_size(cls, v: int, info) -> int:
        """Ensure burst size is >= ingestion rate."""
        rate = info.data.get("ingestion_rate", 10000)
        if v < rate:
            raise ValueError("ingestion_burst_size must be >= ingestion_rate")
        return v
```

### 7. `oculus_operator/configs/mimir/distributor.py`

```python
"""Mimir Distributor configuration."""

from typing import Literal, Optional
from pydantic import Field, computed_field
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.mimir.common import (
    MimirServerConfig,
    MimirActivityTrackerConfig,
    MimirRingConfig,
    MimirKVStoreConfig,
    MimirConsulConfig,
)
from oculus_operator.configs.mimir.storage import MimirCommonConfig, MimirS3Config, MimirStorageConfig
from oculus_operator.configs.mimir.limits import MimirLimitsConfig


class MimirDistributorPoolConfig(BaseConfig):
    """Distributor pool configuration."""
    
    health_check_ingesters: bool = Field(default=True)


class MimirDistributorSettings(BaseConfig):
    """Distributor-specific settings."""
    
    pool: MimirDistributorPoolConfig = Field(default_factory=MimirDistributorPoolConfig)
    ring: MimirRingConfig


class MimirDistributorFullConfig(BaseConfig):
    """Complete Mimir Distributor configuration."""
    
    # Metadata
    namespace: str = Field(..., exclude=True)  # Used for computed fields, not serialized
    
    target: Literal["distributor"] = "distributor"
    
    server: MimirServerConfig = Field(default_factory=MimirServerConfig)
    activity_tracker: MimirActivityTrackerConfig = Field(
        default_factory=MimirActivityTrackerConfig
    )
    
    distributor: MimirDistributorSettings
    
    multitenancy_enabled: bool = Field(default=True)
    
    common: MimirCommonConfig
    limits: MimirLimitsConfig = Field(default_factory=MimirLimitsConfig)
    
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
                ring=MimirRingConfig(
                    kvstore=MimirKVStoreConfig(
                        store="consul",
                        consul=MimirConsulConfig(host=consul_host),
                    ),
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

### 8-11. Additional Component Configs

Create similar files for:
- `oculus_operator/configs/mimir/ingester.py` - MimirIngesterFullConfig
- `oculus_operator/configs/mimir/querier.py` - MimirQuerierFullConfig
- `oculus_operator/configs/mimir/query_frontend.py` - MimirQueryFrontendFullConfig
- `oculus_operator/configs/mimir/store_gateway.py` - MimirStoreGatewayFullConfig
- `oculus_operator/configs/mimir/compactor.py` - MimirCompactorFullConfig

Each should follow the same pattern as the distributor, including:
- A `target` field with the appropriate literal type
- Component-specific settings
- `from_oculus_spec` class method for easy construction
- Proper nested configuration structures

## Validation Steps

1. **Type Checking**:
```bash
cd operator
mypy oculus_operator/configs/
```

2. **Unit Tests**:
Create `tests/test_configs/test_mimir_configs.py`:

```python
import pytest
from pydantic import ValidationError
from oculus_operator.configs.mimir import (
    MimirDistributorFullConfig,
    MimirLimitsConfig,
)


class TestMimirDistributorConfig:
    def test_from_oculus_spec(self):
        config = MimirDistributorFullConfig.from_oculus_spec(
            namespace="oculus",
            multitenancy_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="mimir-data",
            s3_region="us-east-1",
        )
        assert config.target == "distributor"
        assert config.multitenancy_enabled is True
        assert "consul.oculus" in config.distributor.ring.kvstore.consul.host
    
    def test_to_yaml(self):
        config = MimirDistributorFullConfig.from_oculus_spec(
            namespace="oculus",
            multitenancy_enabled=True,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )
        yaml_output = config.to_yaml()
        assert "target: distributor" in yaml_output
        assert "multitenancy_enabled: true" in yaml_output


class TestMimirLimitsConfig:
    def test_default_values(self):
        limits = MimirLimitsConfig()
        assert limits.ingestion_rate == 10000
        assert limits.ingestion_burst_size == 20000
    
    def test_burst_size_validation(self):
        # Valid: burst >= rate
        limits = MimirLimitsConfig(ingestion_rate=5000, ingestion_burst_size=10000)
        assert limits.ingestion_burst_size == 10000
        
        # Invalid: burst < rate
        with pytest.raises(ValidationError):
            MimirLimitsConfig(ingestion_rate=10000, ingestion_burst_size=5000)
```

3. **YAML Output Validation**:
```python
def test_yaml_matches_expected_structure():
    config = MimirDistributorFullConfig.from_oculus_spec(...)
    yaml_output = config.to_yaml()
    parsed = yaml.safe_load(yaml_output)
    
    # Verify structure matches Mimir expectations
    assert "target" in parsed
    assert "server" in parsed
    assert "distributor" in parsed
    assert "common" in parsed
```

## Expected Outcome

- Complete Pydantic models for all Mimir microservice configurations
- Type-safe configuration generation
- Validation matching Mimir requirements
- Clean YAML serialization
- Unit tests with >90% coverage

## Comparison with Existing Template

Compare the YAML output from:
```python
# Old approach
from oculus_operator.templates import MimirDistributorConfig
old_template = MimirDistributorConfig()
old_yaml = old_template.render("oculus", spec)

# New approach
config = MimirDistributorFullConfig.from_oculus_spec(...)
new_yaml = config.to_yaml()

# Both should produce equivalent YAML
```

## Next Steps

After completing this task:
1. Run all tests: `pytest tests/test_configs/test_mimir_configs.py`
2. Proceed to Prompt 02: Loki Configuration Models

