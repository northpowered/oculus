# Prompt 11: Documentation (Final Stage)

## Objective

Create comprehensive documentation for the Pydantic refactoring, including developer guides, API documentation, and migration notes. This is the final stage to ensure all previous work (Prompts 01-10) is properly documented.

## Context

With the implementation complete (Prompts 01-10), we need to document:
1. How to use the new config models for all components (Mimir, Loki, Tempo, Grafana, Traefik, Consul)
2. How to extend with new configurations
3. Migration guide from old templates
4. API reference for all models and renderers

## Documentation Structure

```
operator/
├── docs/
│   ├── PYDANTIC_MIGRATION.md     # Migration guide
│   ├── CONFIG_MODELS.md          # Config models reference
│   ├── RENDERERS.md              # Renderer usage guide
│   └── EXTENDING.md              # How to add new configs
├── README.md                      # Update with new info
└── PROJECT_STRUCTURE.md          # Update structure
```

## Files to Create/Update

### 1. `operator/docs/PYDANTIC_MIGRATION.md`

```markdown
# Pydantic Migration Guide

This guide explains how to migrate from the old f-string template system to the new Pydantic-based configuration system.

## Overview

The oculus-operator has been refactored to use Pydantic models for all configuration generation. This provides:

- **Type Safety**: Full type checking for all configurations
- **Validation**: Automatic validation against component requirements
- **IDE Support**: Autocompletion and inline documentation
- **Cleaner Code**: Declarative configuration instead of f-string templates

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
    ...
    
    @classmethod
    def from_oculus_spec(cls, namespace: str, ...) -> Self:
        return cls(...)
```

## Migration Steps

### Step 1: Update Imports

```python
# Before
from oculus_operator.templates import MimirDistributorConfig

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
# Before (in builders)
def _build_distributor(self, namespace: str, spec: OculusSpec):
    config_template = MimirDistributorConfig()
    config_yaml = config_template.render(namespace, spec)
    ...

# After
def _build_distributor(self, namespace: str, spec: OculusSpec):
    config_yaml = self.renderer.render("distributor")
    ...
```

## Component Mapping

| Old Template | New Renderer Method |
|--------------|---------------------|
| `MimirDistributorConfig` | `MimirRenderer.render("distributor")` |
| `MimirIngesterConfig` | `MimirRenderer.render("ingester")` |
| `MimirQuerierConfig` | `MimirRenderer.render("querier")` |
| `LokiDistributorConfig` | `LokiRenderer.render("distributor")` |
| `TempoDistributorConfig` | `TempoRenderer.render("distributor")` |
| `GrafanaConfig` | `GrafanaRenderer.render("server")` |
| `GrafanaDatasourcesConfig` | `GrafanaRenderer.render("datasources")` |
| `TraefikStaticConfigTemplate` | `TraefikRenderer.render("static")` |
| `TraefikDynamicConfigTemplate` | `TraefikRenderer.render("dynamic")` |
| `ConsulConfig` | `ConsulRenderer.render("server")` |

## Validation Changes

### Before: Manual Validation

```python
# Had to manually check values
if spec.mimir.replicas < 1:
    raise ValueError("replicas must be >= 1")
```

### After: Automatic Validation

```python
# Pydantic validates automatically
class ComponentConfig(BaseModel):
    replicas: int = Field(default=3, ge=1, le=10)
```

## Environment Variables

Environment variable substitution works the same way:

```python
# Both approaches preserve ${VAR} syntax
s3_endpoint = "${S3_ENDPOINT}"
bucket_name = "${MIMIR_BUCKET_NAME:-mimir-data}"
```

## Testing Migration

Run regression tests to ensure output matches:

```bash
pytest tests/test_integration/test_regression.py -v
```

## Rollback

If issues are found, the old templates remain available:

```python
# Feature flag approach (if implemented)
import os
USE_LEGACY_TEMPLATES = os.getenv("OCULUS_USE_LEGACY_TEMPLATES", "false").lower() == "true"

if USE_LEGACY_TEMPLATES:
    from oculus_operator.templates import MimirDistributorConfig
else:
    from oculus_operator.renderers import MimirRenderer
```

## Common Issues

### Issue: Field Name Differences

Some field names changed between CRD (camelCase) and config (snake_case):

```python
# CRD uses camelCase
{"forcePathStyle": True}

# Config uses snake_case
{"force_path_style": True}
```

Solution: Use `model_dump(by_alias=False)` for configs.

### Issue: Optional Fields

Pydantic models use `None` for optional fields:

```python
# Before: missing field
{}

# After: explicit None
{"optional_field": None}
```

Solution: Use `exclude_none=True` when serializing.
```

### 2. `operator/docs/CONFIG_MODELS.md`

```markdown
# Configuration Models Reference

This document provides a reference for all Pydantic configuration models.

## Model Hierarchy

```
BaseConfig
├── MimirServerConfig
├── MimirDistributorFullConfig
├── MimirIngesterFullConfig
├── LokiServerConfig
├── LokiDistributorFullConfig
├── TempoServerConfig
├── TempoDistributorFullConfig
├── GrafanaFullConfig
├── GrafanaDatasourcesConfig
├── TraefikStaticConfig
├── TraefikDynamicConfig
└── ConsulServerConfig
```

## Base Classes

### BaseConfig

All configuration models inherit from `BaseConfig`:

```python
from oculus_operator.configs.base import BaseConfig

class BaseConfig(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
        validate_default=True,
        extra="forbid",
    )
    
    def to_yaml(self) -> str: ...
    def to_dict(self) -> dict: ...
```

### LogLevel

```python
from oculus_operator.configs.base import LogLevel

class LogLevel(str, Enum):
    DEBUG = "debug"
    INFO = "info"
    WARN = "warn"
    ERROR = "error"
```

## Mimir Models

### MimirServerConfig

```python
class MimirServerConfig(BaseConfig):
    http_listen_port: int = 8080
    grpc_listen_port: int = 9095
    log_level: LogLevel = LogLevel.INFO
```

### MimirDistributorFullConfig

```python
class MimirDistributorFullConfig(BaseConfig):
    target: Literal["distributor"] = "distributor"
    server: MimirServerConfig
    activity_tracker: MimirActivityTrackerConfig
    distributor: MimirDistributorSettings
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
    ) -> "MimirDistributorFullConfig": ...
```

## Loki Models

### LokiSchemaEntry

```python
class LokiSchemaEntry(BaseConfig):
    from_date: str = Field(alias="from")  # Date in YYYY-MM-DD format
    store: Literal["tsdb", "boltdb-shipper"] = "tsdb"
    object_store: Literal["s3", "gcs", "azure"] = "s3"
    schema: Literal["v11", "v12", "v13"] = "v13"
    index: LokiIndexConfig
```

## Grafana Models

### GrafanaFullConfig

```python
class GrafanaFullConfig(BaseConfig):
    paths: GrafanaPathsConfig
    server: GrafanaServerConfig
    database: GrafanaDatabaseConfig
    security: GrafanaSecurityConfig
    
    def to_ini(self) -> str:
        """Serialize to INI format for grafana.ini."""
```

### GrafanaDatasourcesConfig

```python
class GrafanaDatasourcesConfig(BaseConfig):
    apiVersion: int = 1
    datasources: List[GrafanaDatasourceConfig]
    
    @classmethod
    def for_namespace(
        cls,
        namespace: str,
        multitenancy_enabled: bool = True,
    ) -> "GrafanaDatasourcesConfig": ...
```

## Traefik Models (Gateway)

### TraefikStaticConfig

```python
class TraefikStaticConfig(BaseConfig):
    entryPoints: Dict[str, TraefikEntryPointConfig]
    providers: TraefikProvidersConfig
    ping: TraefikPingConfig
    log: TraefikLogConfig
    accessLog: Optional[TraefikAccessLogConfig]
    metrics: Optional[TraefikMetricsConfig]
    tls: Optional[TraefikTLSConfig]
    
    @classmethod
    def from_oculus_spec(
        cls,
        enable_metrics: bool = True,
        enable_access_log: bool = True,
        mtls_enabled: bool = False,
        ...
    ) -> "TraefikStaticConfig": ...
```

### TraefikDynamicConfig

```python
class TraefikDynamicConfig(BaseConfig):
    http: TraefikHTTPConfig  # Contains routers, services, middlewares
    
    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        mimir_enabled: bool = True,
        loki_enabled: bool = True,
        tempo_enabled: bool = True,
        default_tenant: str = "default",
        ...
    ) -> "TraefikDynamicConfig": ...
```

## Consul Models

### ConsulServerConfig

```python
class ConsulServerConfig(BaseConfig):
    datacenter: str = "oculus"
    data_dir: str = "/consul/data"
    log_level: str = "INFO"
    server: bool = True
    bootstrap_expect: int = 3
    retry_join: List[str]
    ports: ConsulPortsConfig
    ui_config: ConsulUIConfig
    connect: ConsulConnectConfig
    acl: ConsulACLConfig
    telemetry: Optional[ConsulTelemetryConfig]
    
    def to_json(self) -> str:
        """Serialize to JSON format for Consul config file."""
    
    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        replicas: int = 3,
        datacenter: str = "oculus",
        acl_enabled: bool = False,
        enable_telemetry: bool = True,
    ) -> "ConsulServerConfig": ...
```

## Validation

### Field Validators

```python
@field_validator("ingestion_burst_size")
@classmethod
def burst_must_be_gte_rate(cls, v: int, info) -> int:
    rate = info.data.get("ingestion_rate", 10000)
    if v < rate:
        raise ValueError(f"burst must be >= rate")
    return v
```

### Model Validators

```python
@model_validator(mode="after")
def validate_heartbeat(self) -> Self:
    if self.timeout <= self.period:
        raise ValueError("timeout must be > period")
    return self
```

## Serialization

### To YAML

```python
config = MimirDistributorFullConfig.from_oculus_spec(...)
yaml_string = config.to_yaml()
```

### To Dictionary

```python
config = MimirDistributorFullConfig.from_oculus_spec(...)
data = config.to_dict()  # Excludes None values
```

### To INI (Grafana only)

```python
config = GrafanaFullConfig.from_oculus_spec(...)
ini_string = config.to_ini()
```

### To JSON (Consul only)

```python
config = ConsulServerConfig.from_oculus_spec(...)
json_string = config.to_json()
```
```

### 3. `operator/docs/RENDERERS.md`

```markdown
# Renderer Usage Guide

Renderers generate component-specific configuration from OculusSpec.

## Available Renderers

- `MimirRenderer` - Grafana Mimir configurations
- `LokiRenderer` - Grafana Loki configurations
- `TempoRenderer` - Grafana Tempo configurations
- `GrafanaRenderer` - Grafana server and datasource configurations
- `TraefikRenderer` - Traefik Gateway configurations (static and dynamic)
- `ConsulRenderer` - HashiCorp Consul configurations

## Basic Usage

```python
from oculus_operator.renderers import MimirRenderer
from oculus_operator.models import OculusSpec

# Parse CRD spec
spec = OculusSpec.model_validate(crd_data)

# Create renderer
renderer = MimirRenderer(namespace="oculus", spec=spec)

# Render specific component
yaml_config = renderer.render("distributor")
```

## Component Names

### Mimir Components

- `distributor`
- `ingester`
- `querier`
- `query-frontend`
- `store-gateway`
- `compactor`

### Loki Components

- `distributor`
- `ingester`
- `querier`
- `query-frontend`
- `compactor`

### Tempo Components

- `distributor`
- `ingester`
- `querier`
- `compactor`

### Grafana Components

- `server` - Returns INI format for grafana.ini
- `datasources` - Returns YAML for datasources provisioning

### Traefik (Gateway) Components

- `static` - Returns YAML for traefik.yaml (entrypoints, providers, TLS)
- `dynamic` - Returns YAML for dynamic config (routers, services, middlewares)

### Consul Components

- `server` - Returns JSON for consul.json

## Integration with Builders

```python
class MimirBuilder(BaseComponentBuilder):
    def __init__(self):
        super().__init__('mimir')
        self.renderer: Optional[MimirRenderer] = None
    
    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        self.renderer = MimirRenderer(namespace, spec)
        resources = []
        resources.extend(self._build_distributor(namespace, spec))
        return resources
    
    def _build_distributor(self, namespace: str, spec: OculusSpec) -> List[Any]:
        config_yaml = self.renderer.render("distributor")
        # Create ConfigMap with config_yaml
        ...
```

## Gateway (Traefik) Example

```python
from oculus_operator.renderers import TraefikRenderer
from oculus_operator.models import OculusSpec

spec = OculusSpec.model_validate(crd_data)
renderer = TraefikRenderer(namespace="oculus", spec=spec)

# Generate static configuration
static_config = renderer.render("static")

# Generate dynamic configuration (routers, services, middlewares)
dynamic_config = renderer.render("dynamic")
```

## Consul Example

```python
from oculus_operator.renderers import ConsulRenderer
from oculus_operator.models import OculusSpec

spec = OculusSpec.model_validate(crd_data)
renderer = ConsulRenderer(namespace="oculus", spec=spec)

# Generate Consul server configuration (JSON format)
consul_config = renderer.render("server")
```

## Customization

### Extending Renderers

```python
class CustomMimirRenderer(MimirRenderer):
    def _render_distributor(self) -> str:
        config = super()._render_distributor()
        # Add custom modifications
        return config
```

### Custom Components

```python
def render_custom_component(self) -> str:
    from oculus_operator.configs.mimir import CustomConfig
    config = CustomConfig(...)
    return config.to_yaml()
```
```

### 4. Update `operator/README.md`

Add a new section:

```markdown
## Configuration System

The operator uses Pydantic models for type-safe configuration generation:

### Architecture

```
OculusSpec (CRD) → Pydantic Models → Renderers → YAML/INI/JSON Configs → ConfigMaps
```

### Key Components

- **`configs/`** - Pydantic models for component configurations
  - `mimir/` - Mimir configuration models
  - `loki/` - Loki configuration models
  - `tempo/` - Tempo configuration models
  - `grafana/` - Grafana configuration models
  - `traefik/` - Traefik (Gateway) configuration models
  - `consul/` - Consul configuration models
- **`renderers/`** - Classes that generate configs from OculusSpec
- **`models.py`** - CRD specification models

### Documentation

- [Migration Guide](docs/PYDANTIC_MIGRATION.md)
- [Config Models Reference](docs/CONFIG_MODELS.md)
- [Renderer Usage](docs/RENDERERS.md)
- [Extending Configs](docs/EXTENDING.md)

### Example

```python
from oculus_operator.renderers import MimirRenderer, TraefikRenderer, ConsulRenderer
from oculus_operator.models import OculusSpec

spec = OculusSpec.model_validate(crd_data["spec"])

# Generate Mimir configuration
mimir_renderer = MimirRenderer("oculus", spec)
distributor_config = mimir_renderer.render("distributor")

# Generate Gateway (Traefik) configuration
traefik_renderer = TraefikRenderer("oculus", spec)
static_config = traefik_renderer.render("static")
dynamic_config = traefik_renderer.render("dynamic")

# Generate Consul configuration
consul_renderer = ConsulRenderer("oculus", spec)
consul_config = consul_renderer.render("server")
```
```

### 5. Update `operator/PROJECT_STRUCTURE.md`

Add the new directories:

```markdown
## Directory Structure (Updated)

```
operator/
├── oculus_operator/
│   ├── configs/              # NEW: Pydantic config models
│   │   ├── base.py           # Base classes
│   │   ├── validators.py     # Shared validators
│   │   ├── mimir/            # Mimir configs
│   │   ├── loki/             # Loki configs
│   │   ├── tempo/            # Tempo configs
│   │   ├── grafana/          # Grafana configs
│   │   ├── traefik/          # Traefik (Gateway) configs
│   │   └── consul/           # Consul configs
│   ├── renderers/            # NEW: Config renderers
│   │   ├── base.py
│   │   ├── mimir_renderer.py
│   │   ├── loki_renderer.py
│   │   ├── tempo_renderer.py
│   │   ├── grafana_renderer.py
│   │   ├── traefik_renderer.py
│   │   └── consul_renderer.py
│   ├── templates/            # DEPRECATED: Old f-string templates
│   ├── builders/             # Component resource builders
│   ├── generators/           # K8s resource generators
│   ├── k8s_models/           # K8s resource Pydantic models
│   └── models.py             # CRD spec models
├── docs/
│   ├── PYDANTIC_MIGRATION.md
│   ├── CONFIG_MODELS.md
│   ├── RENDERERS.md
│   └── EXTENDING.md
└── tests/
    ├── test_configs/         # Config model tests
    ├── test_renderers/       # Renderer tests
    └── test_integration/     # Integration tests
```
```

## Code Documentation

Ensure all new code has proper docstrings:

```python
class MimirDistributorFullConfig(BaseConfig):
    """Complete Mimir Distributor configuration.
    
    This model represents the full configuration file for a Mimir
    distributor component, including server settings, ring configuration,
    storage settings, and limits.
    
    Example:
        >>> config = MimirDistributorFullConfig.from_oculus_spec(
        ...     namespace="oculus",
        ...     multitenancy_enabled=True,
        ...     s3_endpoint="http://minio:9000",
        ...     bucket_name="mimir-data",
        ...     s3_region="us-east-1",
        ... )
        >>> print(config.to_yaml())
    
    Attributes:
        target: Always "distributor" for this config type.
        server: Server configuration (ports, log level).
        distributor: Distributor-specific settings.
        multitenancy_enabled: Whether multi-tenancy is enabled.
        common: Common storage configuration.
        limits: Rate and series limits.
    
    See Also:
        - MimirIngesterFullConfig: For ingester configuration
        - MimirRenderer: For generating configs from OculusSpec
    """
```

## Expected Outcome

- Complete migration documentation
- API reference for all models (including Traefik and Consul)
- Usage examples for developers
- Updated project documentation

## Final Verification

```bash
# Check all docs are valid markdown
find operator/docs -name "*.md" -exec markdownlint {} \;

# Generate API docs (if using sphinx/mkdocs)
cd operator && make docs

# Verify README renders correctly
cat operator/README.md | grip -
```

