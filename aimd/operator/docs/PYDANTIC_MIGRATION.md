# Pydantic Migration Guide

This guide explains how to migrate from the old f-string template system to the new Pydantic-based configuration system.

## Overview

The oculus-operator has been refactored to use Pydantic models for all configuration generation. This provides:

- **Type Safety**: Full type checking for all configurations
- **Validation**: Automatic validation against component requirements
- **IDE Support**: Autocompletion and inline documentation
- **Cleaner Code**: Declarative configuration instead of f-string templates
- **Testing**: Comprehensive unit tests for all configurations

## Before and After

### Old Approach (Templates)

```python
# Old: templates/mimir_config.py
class MimirDistributorConfig(ConfigTemplate):
    def render(self, namespace: str, spec: OculusSpec) -> str:
        config = f"""target: distributor

server:
  http_listen_port: 8080
  grpc_listen_port: 9095
  log_level: {spec.log_level or 'info'}

distributor:
  ring:
    kvstore:
      store: consul
      consul:
        host: consul.{namespace}.svc.cluster.local:8500
...
"""
        return config
```

### New Approach (Pydantic Models)

```python
# New: configs/mimir/distributor.py
class MimirDistributorFullConfig(BaseConfig):
    target: Literal["distributor"] = "distributor"
    server: MimirServerConfig = Field(default_factory=MimirServerConfig)
    distributor: MimirDistributorSettings = Field(
        default_factory=MimirDistributorSettings
    )
    multitenancy_enabled: bool = True
    common: MimirCommonConfig
    limits: MimirLimitsConfig
    
    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        multitenancy_enabled: bool,
        s3_endpoint: str,
        bucket_name: str,
        s3_region: str,
    ) -> "MimirDistributorFullConfig":
        return cls(
            multitenancy_enabled=multitenancy_enabled,
            common=MimirCommonConfig.from_oculus_spec(
                namespace=namespace,
                s3_endpoint=s3_endpoint,
                bucket_name=bucket_name,
                s3_region=s3_region,
            ),
            limits=MimirLimitsConfig(),
        )
```

## Migration Steps

### Step 1: Update Imports

```python
# Before
from oculus_operator.templates.mimir_config import (
    MimirDistributorConfig
)

# After
from oculus_operator.renderers import MimirRenderer
```

### Step 2: Update Configuration Generation

```python
# Before
template = MimirDistributorConfig()
yaml_config = template.render(namespace, spec)

# After
renderer = MimirRenderer(namespace, spec)
yaml_config = renderer.render("distributor")
```

### Step 3: Update Builders

```python
# Before (in builders/mimir_builder.py)
def _build_distributor(self, namespace: str, spec: OculusSpec):
    config_template = MimirDistributorConfig()
    config_yaml = config_template.render(namespace, spec)
    configmap = self._create_configmap(
        name="mimir-distributor-config",
        namespace=namespace,
        data={"mimir.yaml": config_yaml}
    )
    ...

# After
def _build_distributor(self, namespace: str, spec: OculusSpec):
    # Renderer is initialized in build_all()
    config_yaml = self.renderer.render("distributor")
    configmap = self._create_configmap(
        name="mimir-distributor-config",
        namespace=namespace,
        data={"mimir.yaml": config_yaml}
    )
    ...
```

## Component Mapping

| Old Template | New Renderer Method | Output Format |
|--------------|---------------------|---------------|
| `MimirDistributorConfig` | `MimirRenderer.render("distributor")` | YAML |
| `MimirIngesterConfig` | `MimirRenderer.render("ingester")` | YAML |
| `MimirQuerierConfig` | `MimirRenderer.render("querier")` | YAML |
| `MimirQueryFrontendConfig` | `MimirRenderer.render("query-frontend")` | YAML |
| `MimirStoreGatewayConfig` | `MimirRenderer.render("store-gateway")` | YAML |
| `MimirCompactorConfig` | `MimirRenderer.render("compactor")` | YAML |
| `LokiDistributorConfig` | `LokiRenderer.render("distributor")` | YAML |
| `LokiIngesterConfig` | `LokiRenderer.render("ingester")` | YAML |
| `LokiQuerierConfig` | `LokiRenderer.render("querier")` | YAML |
| `LokiQueryFrontendConfig` | `LokiRenderer.render("query-frontend")` | YAML |
| `LokiCompactorConfig` | `LokiRenderer.render("compactor")` | YAML |
| `TempoDistributorConfig` | `TempoRenderer.render("distributor")` | YAML |
| `TempoIngesterConfig` | `TempoRenderer.render("ingester")` | YAML |
| `TempoQuerierConfig` | `TempoRenderer.render("querier")` | YAML |
| `TempoCompactorConfig` | `TempoRenderer.render("compactor")` | YAML |
| `GrafanaConfig` | `GrafanaRenderer.render("server")` | INI |
| `GrafanaDatasourcesConfig` | `GrafanaRenderer.render("datasources")` | YAML |
| `TraefikStaticConfig` | `TraefikRenderer.render("static")` | YAML |
| `TraefikDynamicConfig` | `TraefikRenderer.render("dynamic")` | YAML |
| `ConsulConfig` | `ConsulRenderer.render("server")` | JSON |

## Validation Changes

### Before: Manual Validation

```python
# Had to manually check values in templates
def render(self, namespace: str, spec: OculusSpec) -> str:
    if spec.mimir.replicas < 1:
        raise ValueError("replicas must be >= 1")
    if spec.mimir.ingestion_rate > spec.mimir.ingestion_burst_size:
        raise ValueError("burst must be >= rate")
    # ... more manual checks
```

### After: Automatic Validation

```python
# Pydantic validates automatically
class MimirLimitsConfig(BaseConfig):
    ingestion_rate: int = Field(default=10000, ge=1)
    ingestion_burst_size: int = Field(default=200000, ge=1)
    
    @field_validator("ingestion_burst_size")
    @classmethod
    def burst_must_be_gte_rate(cls, v: int, info) -> int:
        rate = info.data.get("ingestion_rate", 10000)
        if v < rate:
            raise ValueError(
                f"ingestion_burst_size ({v}) must be >= "
                f"ingestion_rate ({rate})"
            )
        return v
```

## Environment Variables

Environment variable substitution works the same way:

```python
# Both approaches preserve ${VAR} syntax
s3_endpoint = "${S3_ENDPOINT}"
bucket_name = "${MIMIR_BUCKET_NAME:-mimir-data}"
consul_host = "consul.${NAMESPACE}.svc.cluster.local:8500"
```

Pydantic models maintain these as strings, so they work identically.

## Output Format Differences

### YAML (Mimir, Loki, Tempo, Traefik)

Output format is identical:

```yaml
# Before and After - same output
target: distributor
server:
  http_listen_port: 8080
  grpc_listen_port: 9095
  log_level: info
```

### INI (Grafana)

Grafana uses INI format, now with dedicated `to_ini()` method:

```ini
[paths]
data = /var/lib/grafana
logs = /var/log/grafana

[server]
http_port = 3000
domain = grafana.example.com
```

### JSON (Consul)

Consul uses JSON format:

```json
{
  "datacenter": "oculus",
  "server": true,
  "bootstrap_expect": 3,
  "retry_join": [
    "consul-0.consul-headless.oculus.svc.cluster.local"
  ]
}
```

## Testing Migration

Run regression tests to ensure output matches:

```bash
# Test all configurations
cd operator
uv run pytest tests/test_configs/ -v

# Test all renderers
uv run pytest tests/test_renderers/ -v

# Integration tests
uv run pytest tests/test_integration/ -v

# Specific component
uv run pytest tests/test_configs/test_mimir_configs.py -v
```

## Common Issues

### Issue 1: Field Name Differences

Some field names changed between CRD (camelCase) and config (snake_case):

```python
# CRD uses camelCase
spec = {"forcePathStyle": True, "multitenancyEnabled": True}

# Config models use snake_case
config = S3Config(
    force_path_style=True
)
```

**Solution**: Pydantic handles this automatically with `populate_by_name=True`.

### Issue 2: Optional Fields

Pydantic models use `None` for optional fields:

```python
# Before: missing field
config = {}

# After: explicit None
config = {"optional_field": None}
```

**Solution**: Use `exclude_none=True` when serializing:

```python
config.model_dump(exclude_none=True)
config.to_yaml()  # Already excludes None by default
```

### Issue 3: Validation Errors

Pydantic validates all fields:

```python
# This will raise ValidationError
config = MimirLimitsConfig(
    ingestion_rate=10000,
    ingestion_burst_size=5000  # ERROR: must be >= rate
)
```

**Solution**: Fix the values or adjust validators as needed.

### Issue 4: Import Changes

```python
# Before
from oculus_operator.templates import (
    MimirDistributorConfig,
    LokiDistributorConfig
)

# After
from oculus_operator.renderers import (
    MimirRenderer,
    LokiRenderer
)
```

## Rollback Plan

If issues are encountered, old templates are still available:

```python
# Feature flag approach (if needed)
import os
USE_LEGACY_TEMPLATES = os.getenv(
    "OCULUS_USE_LEGACY_TEMPLATES",
    "false"
).lower() == "true"

if USE_LEGACY_TEMPLATES:
    from oculus_operator.templates.mimir_config import (
        MimirDistributorConfig
    )
    config = MimirDistributorConfig().render(namespace, spec)
else:
    from oculus_operator.renderers import MimirRenderer
    renderer = MimirRenderer(namespace, spec)
    config = renderer.render("distributor")
```

## Benefits Summary

1. **Type Safety**: Catch errors at development time
2. **IDE Support**: Autocomplete, type hints, inline docs
3. **Validation**: Automatic field validation
4. **Testing**: Comprehensive unit test coverage (204+ tests)
5. **Maintainability**: Easier to understand and modify
6. **Documentation**: Self-documenting models with docstrings
7. **Consistency**: Same patterns across all components

## Next Steps

1. Review [Config Models Reference](CONFIG_MODELS.md) for API details
2. Read [Renderer Usage Guide](RENDERERS.md) for usage patterns
3. Check [Extending Guide](EXTENDING.md) to add new configurations
4. Run tests to verify migration: `pytest tests/`

## Support

For questions or issues:
- Check existing tests in `tests/test_configs/` for examples
- Review implementation summaries in `feature_planning/pydantic/`
- Refer to component-specific summaries (e.g., `MIMIR_CONFIG_IMPLEMENTATION_SUMMARY.md`)

