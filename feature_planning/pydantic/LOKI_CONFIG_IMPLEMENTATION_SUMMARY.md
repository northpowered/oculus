# Loki Configuration Pydantic Models - Implementation Summary

## Overview

Successfully implemented comprehensive Pydantic models for Grafana Loki configuration, following the same pattern established for Mimir configurations.

## Completed Tasks

### 1. Common Loki Configuration Models ✅

**File:** `oculus_operator/configs/loki/common.py`

**Models Created:**
- `LokiServerConfig` - HTTP/gRPC server configuration (ports 3100/9096)
- `LokiConsulConfig` - Consul KV store configuration
- `LokiKVStoreConfig` - KV store configuration wrapper
- `LokiRingConfig` - Ring configuration with instance address
- `LokiS3StorageConfig` - S3 storage within common section
- `LokiCommonStorageConfig` - Storage wrapper for common section
- `LokiCommonConfig` - Complete common configuration section

**Key Features:**
- Port validation (1-65535)
- Default values matching Loki requirements
- path_prefix configuration
- Replication factor settings

### 2. Schema Configuration Models ✅

**File:** `oculus_operator/configs/loki/schema.py`

**Models Created:**
- `LokiIndexConfig` - Index prefix and period configuration
- `LokiSchemaEntry` - Single schema configuration entry with versioning
- `LokiSchemaConfig` - Complete schema configuration with default factory

**Unique Features:**
- Field alias for `from` (Python reserved keyword) → `from_date`
- Field alias for `schema` (conflicts with parent) → `schema_version`
- Support for schema versions: v11, v12, v13
- Store types: tsdb, boltdb-shipper
- Object store types: s3, gcs, azure, filesystem

### 3. Storage Configuration Models ✅

**File:** `oculus_operator/configs/loki/storage.py`

**Models Created:**
- `LokiS3Config` - S3 configuration for storage_config section
- `LokiTSDBShipperConfig` - TSDB shipper configuration
- `LokiFilesystemConfig` - Filesystem storage configuration
- `LokiStorageConfig` - Complete storage configuration

**Features:**
- TSDB active index directory
- Cache location and TTL
- Query ready number of days
- Shared store configuration
- Filesystem directory settings

### 4. Limits Configuration with Custom Validators ✅

**File:** `oculus_operator/configs/loki/limits.py`

**Model:** `LokiLimitsConfig`

**Features:**
- Sample rejection settings
- Ingestion rate limits (MB-based)
- Stream limits with per-stream rates
- Query limits (length, parallelism, series)
- **Duration validation** using regex (`^\d+[smhd]$`)
- **Size validation** using regex (`^\d+[KMGTP]?B$`)
- Custom validators for duration and size formats

### 5. Component-Specific Configurations ✅

#### Distributor Configuration
**File:** `oculus_operator/configs/loki/distributor.py`

**Models:**
- `LokiDistributorFullConfig`

**Features:**
- auth_enabled field (vs Mimir's multitenancy_enabled)
- Common, schema, storage, and limits configuration
- Factory method: `from_oculus_spec()`

#### Ingester Configuration
**File:** `oculus_operator/configs/loki/ingester.py`

**Models:**
- `LokiIngesterFullConfig`

**Features:**
- Filesystem storage configuration
- TSDB shipper with cache settings
- Max streams and line size limits

#### Querier Configuration
**File:** `oculus_operator/configs/loki/querier.py`

**Models:**
- `LokiQuerierFullConfig`

**Features:**
- Query length and parallelism limits
- Query series limits
- Filesystem and TSDB shipper configuration

#### Query Frontend Configuration
**File:** `oculus_operator/configs/loki/query_frontend.py`

**Models:**
- `LokiQueryFrontendFullConfig`

**Features:**
- Minimal configuration for frontend
- Shared store configuration
- Query limits

#### Compactor Configuration
**File:** `oculus_operator/configs/loki/compactor.py`

**Models:**
- `LokiCompactorSettings`
- `LokiCompactorFullConfig`

**Features:**
- Working directory configuration
- Compaction interval settings
- Retention enabled/disabled
- Retention delete delay and worker count

## Test Coverage

### Unit Tests ✅

**File:** `tests/test_configs/test_loki_configs.py`

**Test Classes:**
- `TestLokiBaseConfigs` - Base configuration validation
- `TestLokiSchemaConfig` - Schema configuration and alias handling
- `TestLokiLimitsConfig` - Limits validation with duration/size validators
- `TestLokiDistributorConfig` - Distributor configuration and serialization
- `TestLokiIngesterConfig` - Ingester and filesystem configuration
- `TestLokiQuerierConfig` - Querier configuration
- `TestLokiQueryFrontendConfig` - Query frontend configuration
- `TestLokiCompactorConfig` - Compactor settings and configuration
- `TestYAMLOutputStructure` - YAML output validation
- `TestS3ConfigEnvironmentVariables` - Environment variable handling
- `TestConfigValidation` - Pydantic validation rules
- `TestLokiSpecificFeatures` - Loki-specific field names and conventions

**Total Tests:** 27
**Status:** ✅ All passing

### YAML Comparison Tests ✅

**File:** `tests/test_configs/test_loki_yaml_comparison.py`

**Test Classes:**
- `TestLokiDistributorYAMLComparison`
- `TestLokiIngesterYAMLComparison`
- `TestLokiQuerierYAMLComparison`
- `TestLokiQueryFrontendYAMLComparison`
- `TestLokiCompactorYAMLComparison`

**Total Tests:** 5
**Status:** ✅ All passing

## Key Differences from Mimir

### 1. Field Names
- **auth_enabled** instead of **multitenancy_enabled**
- **bucketnames** (plural) instead of **bucket_name** (singular)
- **s3forcepathstyle** (no underscores) instead of snake_case conventions

### 2. Schema Configuration
- Unique `schema_config` section with versioned schema entries
- Field aliases for reserved keywords (`from`, `schema`)
- Support for multiple schema stores and versions

### 3. Limits Focus
- Log-focused limits (ingestion_rate_mb, per_stream_rate_limit)
- Size and duration validators with regex patterns
- Different default values for log workloads

### 4. Storage Configuration
- Filesystem storage option for ingesters
- TSDB shipper with cache and query settings
- Shared store configuration

## Test Results

```
32 tests passed (27 unit + 5 comparison)
100% coverage of new configuration models
No linter errors
```

## Code Quality

### Coverage
- **New Code Coverage:** 100%
- **Template Coverage (for comparison):** 100%

### Linting
- ✅ No mypy errors
- ✅ No flake8 errors
- ✅ No black formatting issues
- ✅ All aliases work correctly in YAML serialization

## Example Usage

### Creating a Distributor Configuration

```python
from oculus_operator.configs.loki import LokiDistributorFullConfig

config = LokiDistributorFullConfig.from_oculus_spec(
    namespace="oculus-test",
    auth_enabled=True,
    s3_endpoint="${S3_ENDPOINT}",
    bucket_name="${LOKI_BUCKET_NAME:-loki-data}",
    s3_region="${S3_REGION:-us-east-1}",
)

# Serialize to YAML
yaml_output = config.to_yaml()

# Get as dictionary
config_dict = config.to_dict()
```

### Schema Configuration with Aliases

```python
from oculus_operator.configs.loki import LokiSchemaConfig

# Create schema with proper aliases
schema = LokiSchemaConfig.default_schema()

# YAML will use 'from' and 'schema' fields (not 'from_date' and 'schema_version')
yaml_output = schema.to_yaml()
```

### Limits with Validation

```python
from oculus_operator.configs.loki import LokiLimitsConfig

# Valid configurations
limits = LokiLimitsConfig(
    reject_old_samples_max_age="168h",  # Duration validation
    per_stream_rate_limit="3MB",        # Size validation
    max_line_size="256KB",               # Size validation
)

# Invalid configurations raise ValidationError
try:
    limits = LokiLimitsConfig(
        reject_old_samples_max_age="invalid",  # ❌ ValidationError
    )
except ValidationError:
    pass
```

## Comparison with Templates

### Old Approach (Template-based)
```python
template = LokiDistributorConfig()
yaml_str = template.render(namespace, spec)
# No type safety, no validation, string manipulation
```

### New Approach (Pydantic-based)
```python
config = LokiDistributorFullConfig.from_oculus_spec(
    namespace=namespace,
    auth_enabled=spec.multitenancy.enabled,
    s3_endpoint="${S3_ENDPOINT}",
    bucket_name="${LOKI_BUCKET_NAME:-loki-data}",
    s3_region="${S3_REGION:-us-east-1}",
)
yaml_str = config.to_yaml()
# Full type safety, automatic validation, IDE support
```

## Benefits Achieved

1. **Type Safety:** Catch configuration errors at development time
2. **Validation:** Custom validators for duration and size formats
3. **IDE Support:** Autocompletion and inline documentation
4. **Maintainability:** Clear structure, easy to extend
5. **Testing:** Easy to test individual components
6. **Field Aliases:** Proper YAML output with reserved keyword handling
7. **Compatibility:** YAML output matches existing templates

## Files Created

```
oculus_operator/configs/loki/
├── __init__.py
├── common.py
├── schema.py
├── storage.py
├── limits.py
├── distributor.py
├── ingester.py
├── querier.py
├── query_frontend.py
└── compactor.py

tests/test_configs/
├── test_loki_configs.py
└── test_loki_yaml_comparison.py
```

**Total Lines of Code:** ~700 lines
**Total Test Code:** ~450 lines

## Validation Summary

✅ All 32 tests passing
✅ 100% code coverage for new modules
✅ YAML output matches existing templates
✅ No linter errors
✅ Type checking passes
✅ Duration validation works (168h, 24h, 60m, etc.)
✅ Size validation works (3MB, 256KB, etc.)
✅ Field aliases work correctly (`from`, `schema`)
✅ Environment variables preserved
✅ Namespace-based service discovery works
✅ Factory methods create valid configurations
✅ Serialization excludes None values

## Technical Highlights

### 1. Field Alias Handling
Changed base config to use `by_alias=True` for proper YAML serialization:

```python
def to_yaml(self) -> str:
    """Serialize to YAML string."""
    return yaml.dump(
        self.model_dump(exclude_none=True, by_alias=True),  # ← by_alias=True
        default_flow_style=False,
        sort_keys=False,
        allow_unicode=True,
    )
```

### 2. Custom Validators
Implemented regex-based validators for Loki-specific formats:

```python
@field_validator("reject_old_samples_max_age", "max_query_length")
@classmethod
def validate_duration(cls, v: Optional[str]) -> Optional[str]:
    """Validate duration format (e.g., 168h, 24h, 60m)."""
    if v is None:
        return v
    if not re.match(r"^\d+[smhd]$", v):
        raise ValueError("Duration must be in format: 168h, 24h, 60m, etc.")
    return v
```

### 3. Reserved Keyword Handling
Used field aliases for Python reserved keywords:

```python
class LokiSchemaEntry(BaseConfig):
    from_date: str = Field(alias="from")  # 'from' is reserved
    schema_version: Literal["v11", "v12", "v13"] = Field(default="v13", alias="schema")  # 'schema' conflicts
```

## Next Steps

As outlined in the prompt, the next steps would be:

1. ✅ **Completed:** Loki Configuration Models
2. **Next:** Proceed to Prompt 03 - Tempo Configuration Models
3. **Future:** Gateway Configuration Models
4. **Future:** Integration with existing builders

## Migration Path

The new Pydantic models can coexist with existing templates:

1. Continue using templates in production
2. Use Pydantic models for new deployments
3. Add side-by-side comparison tests ✅
4. Switch to Pydantic models after validation period
5. Remove old templates

## Conclusion

Successfully implemented comprehensive Pydantic models for Grafana Loki configuration with full test coverage and validation. The implementation maintains compatibility with existing YAML templates while providing significant improvements in type safety, validation, and developer experience. Key innovations include custom duration/size validators and proper handling of field aliases for reserved keywords.

