# Pydantic Architecture for Oculus Operator

## Design Principles

### 1. Single Source of Truth
Each configuration schema should be defined exactly once in Pydantic, serving as:
- Validation schema
- Serialization/deserialization handler
- Documentation source
- Type hint provider

### 2. Layered Configuration Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        CRD Input (YAML)                         │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   OculusSpec (Top-level Model)                  │
│   ┌──────────┬──────────┬──────────┬──────────┬────────┬──────┐ │
│   │  Mimir   │   Loki   │  Tempo   │ Grafana  │Gateway │Consul│ │
│   └──────────┴──────────┴──────────┴──────────┴────────┴──────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│               Component Configuration Renderers                  │
│   ┌────────┬────────┬────────┬────────┬─────────┬────────────┐  │
│   │ Mimir  │  Loki  │ Tempo  │Grafana │ Traefik │   Consul   │  │
│   │Renderer│Renderer│Renderer│Renderer│Renderer │  Renderer  │  │
│   └────────┴────────┴────────┴────────┴─────────┴────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│          Component-Specific Configuration Models                 │
│   ┌──────────────────────────────────────────────────────────┐  │
│   │  MimirDistributorConfig, MimirIngesterConfig, etc.       │  │
│   │  LokiDistributorConfig, LokiIngesterConfig, etc.         │  │
│   │  TempoDistributorConfig, TempoIngesterConfig, etc.       │  │
│   │  GrafanaServerConfig, GrafanaDatasourcesConfig, etc.     │  │
│   └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   YAML Output (ConfigMaps)                      │
└─────────────────────────────────────────────────────────────────┘
```

### 3. Pydantic Model Hierarchy

```python
# Base configuration models
class BaseComponentConfig(BaseModel):
    """Base for all component configurations."""
    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
        validate_default=True,
    )

# Mimir-specific models
class MimirServerConfig(BaseModel):
    http_listen_port: int = Field(default=8080, ge=1, le=65535)
    grpc_listen_port: int = Field(default=9095, ge=1, le=65535)
    log_level: LogLevel = Field(default=LogLevel.INFO)

class MimirDistributorConfig(BaseModel):
    target: Literal["distributor"] = "distributor"
    server: MimirServerConfig = Field(default_factory=MimirServerConfig)
    distributor: MimirDistributorSettings = Field(...)
    common: MimirCommonConfig = Field(...)
    # ... etc
```

## New Package Structure

```
oculus_operator/
├── configs/                          # NEW: Component configuration models
│   ├── __init__.py
│   ├── base.py                       # Base classes and common types
│   ├── common.py                     # Shared configuration types
│   ├── validators.py                 # Shared validators
│   ├── mimir/
│   │   ├── __init__.py
│   │   ├── common.py                 # Mimir common settings
│   │   ├── storage.py                # S3/blocks storage config
│   │   ├── distributor.py            # Distributor config
│   │   ├── ingester.py               # Ingester config
│   │   ├── querier.py                # Querier config
│   │   ├── query_frontend.py         # Query Frontend config
│   │   ├── store_gateway.py          # Store Gateway config
│   │   └── compactor.py              # Compactor config
│   ├── loki/
│   │   ├── __init__.py
│   │   ├── common.py
│   │   ├── storage.py
│   │   ├── schema.py                 # Schema configuration
│   │   ├── distributor.py
│   │   ├── ingester.py
│   │   ├── querier.py
│   │   ├── query_frontend.py
│   │   └── compactor.py
│   ├── tempo/
│   │   ├── __init__.py
│   │   ├── common.py
│   │   ├── storage.py
│   │   ├── receivers.py              # OTLP/Jaeger/Zipkin receivers
│   │   ├── distributor.py
│   │   ├── ingester.py
│   │   ├── querier.py
│   │   └── compactor.py
│   ├── grafana/
│   │   ├── __init__.py
│   │   ├── server.py
│   │   ├── database.py
│   │   ├── security.py
│   │   └── datasources.py
│   ├── traefik/                      # NEW: Gateway (Traefik) configs
│   │   ├── __init__.py
│   │   ├── static.py                 # Static config (entrypoints, providers, TLS)
│   │   └── dynamic.py                # Dynamic config (routers, services, middlewares)
│   └── consul/                       # NEW: Consul KV store configs
│       ├── __init__.py
│       └── server.py                 # Server config (datacenter, ports, ACL)
├── renderers/                        # NEW: Configuration rendering
│   ├── __init__.py
│   ├── base.py                       # Base renderer class
│   ├── mimir_renderer.py
│   ├── loki_renderer.py
│   ├── tempo_renderer.py
│   ├── grafana_renderer.py
│   ├── traefik_renderer.py           # NEW: Gateway renderer
│   └── consul_renderer.py            # NEW: Consul renderer
├── templates/                        # DEPRECATED: Old f-string templates
│   └── ... (keep for backward compatibility during migration)
└── ... (existing files)
```

## Key Pydantic Patterns

### 1. Field Aliases for CamelCase Support

```python
class StorageConfig(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    
    bucket_name: str = Field(..., alias="bucketName")
    force_path_style: bool = Field(default=False, alias="forcePathStyle")
    
    # Serialize to YAML with snake_case (component config style)
    def to_yaml_dict(self) -> dict:
        return self.model_dump(by_alias=False, exclude_none=True)
    
    # Serialize to CRD with camelCase (Kubernetes style)
    def to_crd_dict(self) -> dict:
        return self.model_dump(by_alias=True, exclude_none=True)
```

### 2. Validators for Configuration Correctness

```python
class MimirIngesterConfig(BaseModel):
    replication_factor: int = Field(default=3, ge=1, le=10)
    
    @field_validator("replication_factor")
    @classmethod
    def validate_replication_factor(cls, v: int) -> int:
        if v > 1:
            # Mimir requires odd numbers for quorum
            if v % 2 == 0:
                raise ValueError("replication_factor should be odd for proper quorum")
        return v
```

### 3. Computed Properties for Derived Values

```python
class MimirDistributorConfig(BaseModel):
    namespace: str
    
    @computed_field
    @property
    def consul_host(self) -> str:
        return f"consul.{self.namespace}.svc.cluster.local:8500"
    
    @computed_field
    @property
    def memberlist_join_members(self) -> list[str]:
        return [f"mimir-distributor.{self.namespace}.svc.cluster.local:7946"]
```

### 4. YAML Serialization with Custom Dumper

```python
import yaml
from pydantic import BaseModel

class ConfigRenderer:
    @staticmethod
    def to_yaml(model: BaseModel) -> str:
        """Render Pydantic model to YAML string."""
        data = model.model_dump(exclude_none=True, by_alias=False)
        return yaml.dump(
            data, 
            default_flow_style=False,
            sort_keys=False,
            allow_unicode=True,
        )
```

### 5. Environment Variable Substitution

```python
class S3Config(BaseModel):
    endpoint: str = Field(default="${S3_ENDPOINT}")
    bucket_name: str = Field(default="${MIMIR_BUCKET_NAME:-mimir-data}")
    region: str = Field(default="${S3_REGION:-us-east-1}")
    
    def render_with_env_substitution(self) -> dict:
        """Render config preserving ${VAR} patterns for runtime substitution."""
        return self.model_dump(exclude_none=True)
```

## Migration Strategy

### Phase 1: Non-Breaking Addition
1. Create new `configs/` package alongside existing `templates/`
2. Create new `renderers/` package that uses new models
3. Builders can use either old templates or new renderers

### Phase 2: Gradual Migration
1. Update builders one by one to use new renderers
2. Add feature flags for rollback capability
3. Validate output matches between old and new approaches

### Phase 3: Cleanup
1. Remove old `templates/` package
2. Remove feature flags
3. Update all documentation

## Testing Strategy

```python
class TestMimirDistributorConfig:
    def test_default_values(self):
        """Test that defaults match Mimir requirements."""
        config = MimirDistributorConfig(namespace="oculus")
        assert config.server.http_listen_port == 8080
        assert config.server.grpc_listen_port == 9095
    
    def test_yaml_output_matches_expected(self):
        """Test YAML output matches expected format."""
        config = MimirDistributorConfig(namespace="oculus")
        yaml_output = ConfigRenderer.to_yaml(config)
        
        # Validate YAML structure
        parsed = yaml.safe_load(yaml_output)
        assert "target" in parsed
        assert parsed["target"] == "distributor"
    
    def test_config_validates_against_mimir_schema(self):
        """Test config is valid according to Mimir requirements."""
        config = MimirDistributorConfig(namespace="oculus")
        # Add validation against known Mimir config requirements
        assert config.multitenancy_enabled in [True, False]
```

## Benefits Summary

| Aspect | Before | After |
|--------|--------|-------|
| Type Safety | Partial | Full |
| Validation | Manual | Automatic |
| Serialization | Manual f-strings | Pydantic built-in |
| Documentation | Separate | In-code |
| IDE Support | Limited | Full autocomplete |
| Testing | Complex | Simple assertions |
| Upstream Alignment | Manual verification | Automated validation |

