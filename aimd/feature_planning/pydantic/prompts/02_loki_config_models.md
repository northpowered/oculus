# Prompt 02: Loki Configuration Pydantic Models

## Objective

Create comprehensive Pydantic models for Grafana Loki configuration, enabling type-safe configuration generation and validation.

## Context

The oculus-operator currently generates Loki configurations using f-string templates in `oculus_operator/templates/loki_config.py`. We need to replace this with Pydantic models that match the Loki configuration schema.

## Reference Documentation

- Loki Configuration: https://grafana.com/docs/loki/latest/configuration/
- Loki Configuration Reference: https://grafana.com/docs/loki/latest/configure/

## Prerequisites

- Complete Prompt 01 (Mimir config models) - base classes required
- Review current `templates/loki_config.py` for field mapping

## Files to Create

### 1. `oculus_operator/configs/loki/__init__.py`

```python
"""Loki configuration models."""

from oculus_operator.configs.loki.common import (
    LokiServerConfig,
    LokiConsulConfig,
    LokiKVStoreConfig,
    LokiRingConfig,
    LokiCommonConfig,
)
from oculus_operator.configs.loki.storage import (
    LokiS3Config,
    LokiStorageConfig,
    LokiTSDBShipperConfig,
    LokiFilesystemConfig,
)
from oculus_operator.configs.loki.schema import (
    LokiSchemaConfig,
    LokiSchemaEntry,
    LokiIndexConfig,
)
from oculus_operator.configs.loki.limits import LokiLimitsConfig
from oculus_operator.configs.loki.distributor import LokiDistributorFullConfig
from oculus_operator.configs.loki.ingester import LokiIngesterFullConfig
from oculus_operator.configs.loki.querier import LokiQuerierFullConfig
from oculus_operator.configs.loki.query_frontend import LokiQueryFrontendFullConfig
from oculus_operator.configs.loki.compactor import LokiCompactorFullConfig

__all__ = [
    "LokiServerConfig",
    "LokiConsulConfig",
    "LokiKVStoreConfig",
    "LokiRingConfig",
    "LokiCommonConfig",
    "LokiS3Config",
    "LokiStorageConfig",
    "LokiTSDBShipperConfig",
    "LokiFilesystemConfig",
    "LokiSchemaConfig",
    "LokiSchemaEntry",
    "LokiIndexConfig",
    "LokiLimitsConfig",
    "LokiDistributorFullConfig",
    "LokiIngesterFullConfig",
    "LokiQuerierFullConfig",
    "LokiQueryFrontendFullConfig",
    "LokiCompactorFullConfig",
]
```

### 2. `oculus_operator/configs/loki/common.py`

```python
"""Common Loki configuration models."""

from typing import Optional
from pydantic import Field
from oculus_operator.configs.base import BaseConfig, LogLevel


class LokiServerConfig(BaseConfig):
    """Loki server configuration."""
    
    http_listen_port: int = Field(default=3100, ge=1, le=65535)
    grpc_listen_port: int = Field(default=9096, ge=1, le=65535)
    log_level: LogLevel = Field(default=LogLevel.INFO)


class LokiConsulConfig(BaseConfig):
    """Consul configuration for Loki."""
    
    host: str = Field(...)
    http_client_timeout: str = Field(default="20s")
    consistent_reads: bool = Field(default=True)


class LokiKVStoreConfig(BaseConfig):
    """KV store configuration for Loki rings."""
    
    store: str = Field(default="consul")
    consul: Optional[LokiConsulConfig] = Field(default=None)


class LokiRingConfig(BaseConfig):
    """Ring configuration for Loki."""
    
    instance_addr: str = Field(default="127.0.0.1")
    kvstore: LokiKVStoreConfig


class LokiS3StorageConfig(BaseConfig):
    """S3 storage configuration within common section."""
    
    endpoint: str = Field(default="${S3_ENDPOINT}")
    bucketnames: str = Field(default="${LOKI_BUCKET_NAME:-loki-data}")
    region: str = Field(default="${S3_REGION:-us-east-1}")
    s3forcepathstyle: bool = Field(default=True)
    insecure: bool = Field(default=True)


class LokiCommonStorageConfig(BaseConfig):
    """Storage configuration within common section."""
    
    s3: LokiS3StorageConfig


class LokiCommonConfig(BaseConfig):
    """Common configuration section for Loki."""
    
    path_prefix: str = Field(default="/loki")
    storage: LokiCommonStorageConfig
    replication_factor: int = Field(default=3, ge=1)
    ring: LokiRingConfig
```

### 3. `oculus_operator/configs/loki/schema.py`

```python
"""Loki schema configuration models."""

from typing import List, Literal
from pydantic import Field
from oculus_operator.configs.base import BaseConfig


class LokiIndexConfig(BaseConfig):
    """Index configuration for Loki schema."""
    
    prefix: str = Field(default="index_")
    period: str = Field(default="24h")


class LokiSchemaEntry(BaseConfig):
    """Single schema configuration entry."""
    
    # Note: 'from' is a reserved keyword, using alias
    from_date: str = Field(alias="from")
    store: Literal["tsdb", "boltdb-shipper"] = Field(default="tsdb")
    object_store: Literal["s3", "gcs", "azure", "filesystem"] = Field(default="s3")
    schema: Literal["v11", "v12", "v13"] = Field(default="v13")
    index: LokiIndexConfig = Field(default_factory=LokiIndexConfig)
    
    model_config = ConfigDict(
        populate_by_name=True,
        extra="forbid",
    )


class LokiSchemaConfig(BaseConfig):
    """Schema configuration for Loki."""
    
    configs: List[LokiSchemaEntry] = Field(default_factory=list)
    
    @classmethod
    def default_schema(cls) -> "LokiSchemaConfig":
        """Create default schema configuration."""
        return cls(
            configs=[
                LokiSchemaEntry(
                    from_date="2020-10-24",
                    store="tsdb",
                    object_store="s3",
                    schema="v13",
                    index=LokiIndexConfig(prefix="index_", period="24h"),
                )
            ]
        )
```

### 4. `oculus_operator/configs/loki/storage.py`

```python
"""Loki storage configuration models."""

from typing import Optional
from pydantic import Field
from oculus_operator.configs.base import BaseConfig


class LokiS3Config(BaseConfig):
    """S3 configuration for Loki storage_config."""
    
    endpoint: str = Field(default="${S3_ENDPOINT}")
    bucketnames: str = Field(default="${LOKI_BUCKET_NAME:-loki-data}")
    region: str = Field(default="${S3_REGION:-us-east-1}")
    s3forcepathstyle: bool = Field(default=True)
    insecure: bool = Field(default=True)


class LokiTSDBShipperConfig(BaseConfig):
    """TSDB shipper configuration."""
    
    active_index_directory: str = Field(default="/loki/tsdb-index")
    cache_location: str = Field(default="/loki/tsdb-cache")
    cache_ttl: Optional[str] = Field(default=None)
    query_ready_num_days: Optional[int] = Field(default=None)
    shared_store: Optional[str] = Field(default=None)


class LokiFilesystemConfig(BaseConfig):
    """Filesystem storage configuration."""
    
    directory: str = Field(default="/loki/chunks")


class LokiStorageConfig(BaseConfig):
    """Storage configuration for Loki."""
    
    tsdb_shipper: LokiTSDBShipperConfig = Field(default_factory=LokiTSDBShipperConfig)
    filesystem: Optional[LokiFilesystemConfig] = Field(default=None)
```

### 5. `oculus_operator/configs/loki/limits.py`

```python
"""Loki limits configuration."""

from typing import Optional
from pydantic import Field, field_validator
import re
from oculus_operator.configs.base import BaseConfig


class LokiLimitsConfig(BaseConfig):
    """Loki limits configuration."""
    
    # Sample rejection
    reject_old_samples: bool = Field(default=True)
    reject_old_samples_max_age: str = Field(default="168h")
    
    # Ingestion limits
    ingestion_rate_mb: int = Field(default=16, ge=1)
    ingestion_burst_size_mb: int = Field(default=32, ge=1)
    
    # Stream limits
    per_stream_rate_limit: str = Field(default="3MB")
    per_stream_rate_limit_burst: str = Field(default="15MB")
    max_streams_per_user: Optional[int] = Field(default=None)
    max_line_size: Optional[str] = Field(default=None)
    
    # Query limits
    max_query_length: Optional[str] = Field(default=None)
    max_query_parallelism: Optional[int] = Field(default=None)
    max_query_series: Optional[int] = Field(default=None)
    
    @field_validator("reject_old_samples_max_age", "max_query_length")
    @classmethod
    def validate_duration(cls, v: Optional[str]) -> Optional[str]:
        """Validate duration format (e.g., 168h, 24h, 60m)."""
        if v is None:
            return v
        if not re.match(r"^\d+[smhd]$", v):
            raise ValueError("Duration must be in format: 168h, 24h, 60m, etc.")
        return v
    
    @field_validator("per_stream_rate_limit", "per_stream_rate_limit_burst", "max_line_size")
    @classmethod
    def validate_size(cls, v: Optional[str]) -> Optional[str]:
        """Validate size format (e.g., 3MB, 15MB, 256KB)."""
        if v is None:
            return v
        if not re.match(r"^\d+[KMGTP]?B$", v):
            raise ValueError("Size must be in format: 3MB, 256KB, 1GB, etc.")
        return v
```

### 6. `oculus_operator/configs/loki/distributor.py`

```python
"""Loki Distributor configuration."""

from pydantic import Field
from oculus_operator.configs.base import BaseConfig
from oculus_operator.configs.loki.common import (
    LokiServerConfig,
    LokiCommonConfig,
    LokiCommonStorageConfig,
    LokiS3StorageConfig,
    LokiRingConfig,
    LokiKVStoreConfig,
    LokiConsulConfig,
)
from oculus_operator.configs.loki.schema import LokiSchemaConfig
from oculus_operator.configs.loki.storage import LokiStorageConfig, LokiTSDBShipperConfig
from oculus_operator.configs.loki.limits import LokiLimitsConfig


class LokiDistributorFullConfig(BaseConfig):
    """Complete Loki Distributor configuration."""
    
    # Metadata (not serialized)
    namespace: str = Field(..., exclude=True)
    
    # Top-level settings
    auth_enabled: bool = Field(default=True)
    
    server: LokiServerConfig = Field(default_factory=LokiServerConfig)
    
    common: LokiCommonConfig
    
    schema_config: LokiSchemaConfig = Field(default_factory=LokiSchemaConfig.default_schema)
    
    storage_config: LokiStorageConfig = Field(default_factory=LokiStorageConfig)
    
    limits_config: LokiLimitsConfig = Field(default_factory=LokiLimitsConfig)
    
    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        auth_enabled: bool,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
        s3_force_path_style: bool = True,
    ) -> "LokiDistributorFullConfig":
        """Create config from OculusSpec parameters."""
        consul_host = f"consul.{namespace}.svc.cluster.local:8500"
        
        return cls(
            namespace=namespace,
            auth_enabled=auth_enabled,
            common=LokiCommonConfig(
                path_prefix="/loki",
                storage=LokiCommonStorageConfig(
                    s3=LokiS3StorageConfig(
                        endpoint=s3_endpoint or "${S3_ENDPOINT}",
                        bucketnames=bucket_name or "${LOKI_BUCKET_NAME:-loki-data}",
                        region=s3_region or "${S3_REGION:-us-east-1}",
                        s3forcepathstyle=s3_force_path_style,
                    ),
                ),
                replication_factor=3,
                ring=LokiRingConfig(
                    instance_addr="127.0.0.1",
                    kvstore=LokiKVStoreConfig(
                        store="consul",
                        consul=LokiConsulConfig(host=consul_host),
                    ),
                ),
            ),
            storage_config=LokiStorageConfig(
                tsdb_shipper=LokiTSDBShipperConfig(
                    shared_store="s3",
                ),
            ),
        )
```

### 7-10. Additional Component Configs

Create similar files for:
- `oculus_operator/configs/loki/ingester.py` - LokiIngesterFullConfig
- `oculus_operator/configs/loki/querier.py` - LokiQuerierFullConfig
- `oculus_operator/configs/loki/query_frontend.py` - LokiQueryFrontendFullConfig
- `oculus_operator/configs/loki/compactor.py` - LokiCompactorFullConfig

Each should include component-specific fields from the Loki configuration reference.

## Key Differences from Mimir

1. **Schema Configuration**: Loki has a unique `schema_config` section with versioned schema entries
2. **Field Names**: Loki uses `bucketnames` (plural) vs Mimir's `bucket_name`
3. **S3 Path Style**: Loki uses `s3forcepathstyle` (no underscores)
4. **Limits**: Different limit fields focused on log ingestion

## Validation Steps

1. **Run Type Checks**:
```bash
mypy oculus_operator/configs/loki/
```

2. **Create Unit Tests** in `tests/test_configs/test_loki_configs.py`:

```python
import pytest
from pydantic import ValidationError
from oculus_operator.configs.loki import (
    LokiDistributorFullConfig,
    LokiLimitsConfig,
    LokiSchemaConfig,
)


class TestLokiDistributorConfig:
    def test_from_oculus_spec(self):
        config = LokiDistributorFullConfig.from_oculus_spec(
            namespace="oculus",
            auth_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="loki-data",
            s3_region="us-east-1",
        )
        assert config.auth_enabled is True
        assert config.common.replication_factor == 3
    
    def test_to_yaml(self):
        config = LokiDistributorFullConfig.from_oculus_spec(...)
        yaml_output = config.to_yaml()
        assert "auth_enabled: true" in yaml_output
        assert "schema_config:" in yaml_output


class TestLokiLimitsConfig:
    def test_duration_validation(self):
        # Valid duration
        limits = LokiLimitsConfig(reject_old_samples_max_age="168h")
        assert limits.reject_old_samples_max_age == "168h"
        
        # Invalid duration
        with pytest.raises(ValidationError):
            LokiLimitsConfig(reject_old_samples_max_age="invalid")
    
    def test_size_validation(self):
        # Valid size
        limits = LokiLimitsConfig(per_stream_rate_limit="5MB")
        assert limits.per_stream_rate_limit == "5MB"
        
        # Invalid size
        with pytest.raises(ValidationError):
            LokiLimitsConfig(per_stream_rate_limit="invalid")


class TestLokiSchemaConfig:
    def test_default_schema(self):
        schema = LokiSchemaConfig.default_schema()
        assert len(schema.configs) == 1
        assert schema.configs[0].schema == "v13"
        assert schema.configs[0].store == "tsdb"
```

## Expected Outcome

- Complete Pydantic models for all Loki microservice configurations
- Type-safe configuration with duration/size validation
- Clean YAML serialization with proper field names
- Unit tests with >90% coverage

## Next Steps

After completing this task:
1. Run all tests: `pytest tests/test_configs/test_loki_configs.py`
2. Proceed to Prompt 03: Tempo Configuration Models

