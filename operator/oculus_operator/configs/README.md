# Oculus Configuration Models

Type-safe configuration models for observability components using Pydantic v2.

## Overview

This module provides comprehensive Pydantic models for generating and validating configurations for observability components like Grafana Mimir, Loki, and Tempo. These models replace string-based template generation with type-safe configuration objects.

## Features

- **Type Safety:** Full type annotations with Pydantic v2
- **Validation:** Automatic validation of configuration values
- **IDE Support:** Autocompletion and inline documentation
- **YAML Serialization:** Clean YAML output for Kubernetes ConfigMaps
- **Environment Variables:** Support for placeholder variables
- **Factory Methods:** Easy construction from higher-level specifications

## Directory Structure

```
configs/
├── __init__.py           # Main exports
├── base.py              # Base configuration classes
├── README.md            # This file
└── mimir/               # Mimir-specific configurations
    ├── __init__.py      # Mimir exports
    ├── common.py        # Shared Mimir models
    ├── storage.py       # Storage configuration
    ├── limits.py        # Limits and quotas
    ├── distributor.py   # Distributor component
    ├── ingester.py      # Ingester component
    ├── querier.py       # Querier component
    ├── query_frontend.py # Query Frontend component
    ├── store_gateway.py  # Store Gateway component
    └── compactor.py      # Compactor component
```

## Quick Start

### Basic Usage

```python
from oculus_operator.configs.mimir import MimirDistributorFullConfig

# Create configuration using factory method
config = MimirDistributorFullConfig.from_oculus_spec(
    namespace="oculus-prod",
    multitenancy_enabled=True,
    s3_endpoint="${S3_ENDPOINT}",
    bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
    s3_region="${S3_REGION:-us-east-1}",
)

# Serialize to YAML
yaml_output = config.to_yaml()

# Export as dictionary
config_dict = config.to_dict()
```

### Type-Safe Modification

```python
from oculus_operator.configs.mimir import MimirDistributorFullConfig

config = MimirDistributorFullConfig.from_oculus_spec(...)

# IDE provides autocompletion for all fields
config.server.http_listen_port = 9090
config.limits.ingestion_rate = 20000

# Validation happens automatically
try:
    config.server.http_listen_port = 70000  # Port must be <= 65535
except ValidationError as e:
    print(f"Validation error: {e}")
```

## Base Classes

### BaseConfig

All configuration models inherit from `BaseConfig`:

```python
from oculus_operator.configs.base import BaseConfig

class MyConfig(BaseConfig):
    field1: str
    field2: int = 100
```

**Features:**
- Strict validation (`extra="forbid"`)
- Automatic enum value serialization
- None value exclusion in output
- Built-in YAML and dictionary serialization

**Methods:**
- `to_yaml() -> str`: Serialize to YAML string
- `to_dict() -> dict`: Serialize to dictionary

### LogLevel Enum

```python
from oculus_operator.configs.base import LogLevel

class ServerConfig(BaseConfig):
    log_level: LogLevel = LogLevel.INFO
```

Available values: `DEBUG`, `INFO`, `WARN`, `ERROR`

## Mimir Configuration Models

### Component Configurations

Each Mimir component has a full configuration model:

```python
from oculus_operator.configs.mimir import (
    MimirDistributorFullConfig,
    MimirIngesterFullConfig,
    MimirQuerierFullConfig,
    MimirQueryFrontendFullConfig,
    MimirStoreGatewayFullConfig,
    MimirCompactorFullConfig,
)
```

### Common Models

Shared configuration sections:

```python
from oculus_operator.configs.mimir import (
    MimirServerConfig,           # HTTP/gRPC server config
    MimirActivityTrackerConfig,  # Activity tracking
    MimirConsulConfig,           # Consul KV store
    MimirKVStoreConfig,          # KV store wrapper
    MimirRingConfig,             # Ring configuration
    MimirMemberlistConfig,       # Memberlist clustering
)
```

### Storage Models

Storage and S3 configuration:

```python
from oculus_operator.configs.mimir import (
    MimirS3Config,              # S3 configuration
    MimirStorageConfig,         # Storage wrapper
    MimirCommonConfig,          # Common storage config
    MimirBlocksStorageConfig,   # Blocks storage
    MimirTSDBConfig,            # TSDB configuration
    MimirBucketStoreConfig,     # Bucket store sync
)
```

### Limits Models

```python
from oculus_operator.configs.mimir import MimirLimitsConfig

limits = MimirLimitsConfig(
    ingestion_rate=10000,
    ingestion_burst_size=20000,
    max_global_series_per_user=150000,
    max_query_parallelism=16,
)
```

## Examples

### Creating a Distributor Configuration

```python
from oculus_operator.configs.mimir import MimirDistributorFullConfig

config = MimirDistributorFullConfig.from_oculus_spec(
    namespace="oculus-test",
    multitenancy_enabled=True,
    s3_endpoint="http://minio.oculus-test.svc.cluster.local:9000",
    bucket_name="mimir-data",
    s3_region="us-east-1",
)

# Access nested configuration
print(config.server.http_listen_port)  # 8080
print(config.distributor.ring.replication_factor)  # 3

# Modify values
config.limits.ingestion_rate = 15000

# Generate YAML
yaml_str = config.to_yaml()
```

### Creating an Ingester Configuration

```python
from oculus_operator.configs.mimir import MimirIngesterFullConfig

config = MimirIngesterFullConfig.from_oculus_spec(
    namespace="oculus-test",
    multitenancy_enabled=True,
    s3_endpoint="${S3_ENDPOINT}",
    bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
    s3_region="${S3_REGION:-us-east-1}",
)

# Access ingester-specific configuration
print(config.ingester.ring.replication_factor)  # 1
print(config.memberlist.node_name)  # "mimir-ingester"
print(config.blocks_storage.tsdb.dir)  # "/data"
```

### Using Environment Variables

The models support environment variable placeholders:

```python
config = MimirDistributorFullConfig.from_oculus_spec(
    namespace="prod",
    multitenancy_enabled=True,
    s3_endpoint="${S3_ENDPOINT}",  # Will be preserved in YAML
    bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",  # With default
    s3_region="${S3_REGION:-us-east-1}",
)

yaml_output = config.to_yaml()
# YAML will contain: endpoint: ${S3_ENDPOINT}
```

## Validation

### Automatic Validation

Pydantic automatically validates all fields:

```python
from oculus_operator.configs.mimir import MimirServerConfig
from pydantic import ValidationError

# Valid configuration
config = MimirServerConfig(
    http_listen_port=8080,
    grpc_listen_port=9095,
)

# Invalid: port out of range
try:
    config = MimirServerConfig(http_listen_port=70000)
except ValidationError as e:
    print(e)  # Port must be <= 65535
```

### Custom Validators

Some models include custom validation logic:

```python
from oculus_operator.configs.mimir import MimirLimitsConfig

# Valid: burst >= rate
limits = MimirLimitsConfig(
    ingestion_rate=5000,
    ingestion_burst_size=10000,
)

# Invalid: burst < rate
try:
    limits = MimirLimitsConfig(
        ingestion_rate=10000,
        ingestion_burst_size=5000,
    )
except ValidationError as e:
    print(e)  # ingestion_burst_size must be >= ingestion_rate
```

## Serialization

### YAML Serialization

```python
config = MimirDistributorFullConfig.from_oculus_spec(...)

yaml_str = config.to_yaml()
# Clean YAML output ready for ConfigMap
```

**Features:**
- None values excluded automatically
- Preserves key order
- Human-readable formatting
- Environment variables preserved

### Dictionary Serialization

```python
config = MimirDistributorFullConfig.from_oculus_spec(...)

config_dict = config.to_dict()
# Pure Python dictionary for further processing
```

**Features:**
- Excludes None values
- Excludes metadata fields (marked with `exclude=True`)
- Nested dictionaries for complex structures

## Testing

### Unit Tests

All configuration models have comprehensive unit tests:

```bash
# Run all config tests
pytest tests/test_configs/ -v

# Run with coverage
pytest tests/test_configs/ --cov=oculus_operator/configs --cov-report=term-missing

# Run specific test class
pytest tests/test_configs/test_mimir_configs.py::TestMimirDistributorConfig -v
```

### YAML Comparison Tests

Tests validate that Pydantic models produce equivalent output to templates:

```bash
pytest tests/test_configs/test_yaml_comparison.py -v
```

## Type Checking

Run mypy to check types:

```bash
mypy oculus_operator/configs/
```

## Best Practices

### 1. Use Factory Methods

Always use `from_oculus_spec()` when possible:

```python
# Good
config = MimirDistributorFullConfig.from_oculus_spec(
    namespace="oculus",
    multitenancy_enabled=True,
    s3_endpoint="${S3_ENDPOINT}",
    bucket_name="mimir-data",
    s3_region="us-east-1",
)

# Avoid: Manual construction is more verbose and error-prone
```

### 2. Leverage Type Safety

Use IDE features for exploration and validation:

```python
config = MimirDistributorFullConfig.from_oculus_spec(...)

# IDE shows all available fields with types
config.server.  # <-- IDE autocomplete
config.limits.  # <-- IDE autocomplete
```

### 3. Handle Validation Errors

Always catch validation errors in production code:

```python
from pydantic import ValidationError

try:
    config = MimirServerConfig(http_listen_port=invalid_port)
except ValidationError as e:
    logger.error(f"Invalid configuration: {e}")
    # Handle error appropriately
```

### 4. Test Configuration Generation

Write tests for custom configurations:

```python
def test_custom_distributor_config():
    config = MimirDistributorFullConfig.from_oculus_spec(
        namespace="test",
        multitenancy_enabled=False,
        s3_endpoint="http://minio:9000",
        bucket_name="test-bucket",
        s3_region="us-east-1",
    )
    
    assert config.multitenancy_enabled is False
    assert config.common.storage.s3.bucket_name == "test-bucket"
```

## Migration from Templates

### Before (Template-based)

```python
from oculus_operator.templates.mimir_config import MimirDistributorConfig

template = MimirDistributorConfig()
yaml_str = template.render(namespace, spec)
# String manipulation, no type safety
```

### After (Pydantic-based)

```python
from oculus_operator.configs.mimir import MimirDistributorFullConfig

config = MimirDistributorFullConfig.from_oculus_spec(
    namespace=namespace,
    multitenancy_enabled=spec.multitenancy.enabled,
    s3_endpoint="${S3_ENDPOINT}",
    bucket_name="mimir-data",
    s3_region="us-east-1",
)
yaml_str = config.to_yaml()
# Full type safety, validation, IDE support
```

## Performance Considerations

- Model instantiation is fast (~1ms per config)
- YAML serialization is efficient
- Validation happens at construction time
- Models can be reused and modified

## Troubleshooting

### ValidationError: extra fields not permitted

Pydantic models use `extra="forbid"` to catch typos:

```python
# Error: unknown field
config = MimirServerConfig(
    http_listen_port=8080,
    unknown_field="value",  # ❌ ValidationError
)
```

### Field Required Error

Ensure all required fields are provided:

```python
from oculus_operator.configs.mimir import MimirConsulConfig

# Error: host is required
config = MimirConsulConfig()  # ❌ ValidationError

# Correct
config = MimirConsulConfig(host="consul.oculus.svc:8500")  # ✓
```

### Type Mismatches

Provide correct types for fields:

```python
# Error: expecting int, got str
config = MimirServerConfig(http_listen_port="8080")  # ❌ ValidationError

# Correct
config = MimirServerConfig(http_listen_port=8080)  # ✓
```

## Future Enhancements

Planned improvements:

1. Loki configuration models
2. Tempo configuration models
3. Gateway configuration models
4. Cross-component validation
5. Configuration diffing and updates
6. Configuration presets and profiles

## Contributing

When adding new configuration models:

1. Inherit from `BaseConfig`
2. Use appropriate type annotations
3. Add default values where appropriate
4. Include docstrings for all classes and fields
5. Add custom validators if needed
6. Write comprehensive unit tests
7. Update this README

## Resources

- [Pydantic Documentation](https://docs.pydantic.dev/)
- [Grafana Mimir Configuration](https://grafana.com/docs/mimir/latest/configure/)
- [Project Tests](../../tests/test_configs/)

## Support

For issues or questions:

1. Check existing tests for examples
2. Review the implementation summary
3. Consult the Pydantic documentation
4. Open an issue with details

