# Implementation Plan: Pydantic Refactoring

## Overview

This document provides a detailed, step-by-step implementation plan for refactoring the oculus-operator to use Pydantic for all configuration management.

## Prerequisites

- Python 3.13+
- Pydantic 2.x (already installed)
- PyYAML 6.x (already installed)
- Understanding of Mimir, Loki, Tempo, and Grafana configurations

## Phase 1: Component Configuration Models (Weeks 1-2)

### Step 1.1: Create Base Configuration Infrastructure

**Files to create:**
- `oculus_operator/configs/__init__.py`
- `oculus_operator/configs/base.py`
- `oculus_operator/configs/common.py`

**base.py content:**
```python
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
        extra="forbid",  # Catch typos in config
    )
    
    def to_yaml(self) -> str:
        """Serialize to YAML string."""
        return yaml.dump(
            self.model_dump(exclude_none=True, by_alias=False),
            default_flow_style=False,
            sort_keys=False,
        )
    
    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary."""
        return self.model_dump(exclude_none=True, by_alias=False)
```

### Step 1.2: Create Mimir Configuration Models

**Files to create:**
- `oculus_operator/configs/mimir/__init__.py`
- `oculus_operator/configs/mimir/common.py`
- `oculus_operator/configs/mimir/storage.py`
- `oculus_operator/configs/mimir/distributor.py`
- `oculus_operator/configs/mimir/ingester.py`
- `oculus_operator/configs/mimir/querier.py`
- `oculus_operator/configs/mimir/query_frontend.py`
- `oculus_operator/configs/mimir/store_gateway.py`
- `oculus_operator/configs/mimir/compactor.py`

**Key configuration structures (from Mimir docs):**

```python
# storage.py
class MimirS3Config(BaseConfig):
    endpoint: str = Field(default="${S3_ENDPOINT}")
    bucket_name: str = Field(default="${MIMIR_BUCKET_NAME:-mimir-data}")
    region: str = Field(default="${S3_REGION:-us-east-1}")
    insecure: bool = Field(default=True)

class MimirBlocksStorageConfig(BaseConfig):
    backend: Literal["s3"] = "s3"
    s3: MimirS3Config
    tsdb: MimirTSDBConfig | None = None
    bucket_store: MimirBucketStoreConfig | None = None

# distributor.py
class MimirDistributorFullConfig(BaseConfig):
    target: Literal["distributor"] = "distributor"
    server: MimirServerConfig
    activity_tracker: MimirActivityTrackerConfig
    distributor: MimirDistributorSettings
    multitenancy_enabled: bool = True
    common: MimirCommonConfig
    limits: MimirLimitsConfig
```

### Step 1.3: Create Loki Configuration Models

**Files to create:**
- `oculus_operator/configs/loki/__init__.py`
- `oculus_operator/configs/loki/common.py`
- `oculus_operator/configs/loki/storage.py`
- `oculus_operator/configs/loki/schema.py`
- `oculus_operator/configs/loki/distributor.py`
- `oculus_operator/configs/loki/ingester.py`
- `oculus_operator/configs/loki/querier.py`
- `oculus_operator/configs/loki/query_frontend.py`
- `oculus_operator/configs/loki/compactor.py`

**Key configuration structures (from Loki docs):**

```python
# schema.py
class LokiSchemaConfig(BaseConfig):
    configs: list[LokiSchemaEntry]

class LokiSchemaEntry(BaseConfig):
    from_date: str = Field(alias="from")  # "2020-10-24"
    store: Literal["tsdb"] = "tsdb"
    object_store: Literal["s3"] = "s3"
    schema: Literal["v13"] = "v13"
    index: LokiIndexConfig

# storage.py  
class LokiS3Config(BaseConfig):
    endpoint: str = Field(default="${S3_ENDPOINT}")
    bucketnames: str = Field(default="${LOKI_BUCKET_NAME:-loki-data}")
    region: str = Field(default="${S3_REGION:-us-east-1}")
    s3forcepathstyle: bool = Field(default=True)
    insecure: bool = Field(default=True)
```

### Step 1.4: Create Tempo Configuration Models

**Files to create:**
- `oculus_operator/configs/tempo/__init__.py`
- `oculus_operator/configs/tempo/common.py`
- `oculus_operator/configs/tempo/storage.py`
- `oculus_operator/configs/tempo/distributor.py`
- `oculus_operator/configs/tempo/ingester.py`
- `oculus_operator/configs/tempo/querier.py`
- `oculus_operator/configs/tempo/compactor.py`

**Key configuration structures (from Tempo docs):**

```python
# storage.py
class TempoTraceStorageConfig(BaseConfig):
    backend: Literal["s3"] = "s3"
    s3: TempoS3Config
    pool: TempoPoolConfig
    block: TempoBlockConfig
    wal: TempoWALConfig

# distributor.py
class TempoDistributorConfig(BaseConfig):
    receivers: TempoReceiversConfig
```

### Step 1.5: Create Grafana Configuration Models

**Files to create:**
- `oculus_operator/configs/grafana/__init__.py`
- `oculus_operator/configs/grafana/server.py`
- `oculus_operator/configs/grafana/database.py`
- `oculus_operator/configs/grafana/security.py`
- `oculus_operator/configs/grafana/datasources.py`

## Phase 2: Configuration Renderers (Week 3)

### Step 2.1: Create Renderer Infrastructure

**Files to create:**
- `oculus_operator/renderers/__init__.py`
- `oculus_operator/renderers/base.py`

```python
# base.py
from abc import ABC, abstractmethod
from oculus_operator.models import OculusSpec


class ConfigRenderer(ABC):
    """Base class for configuration renderers."""
    
    def __init__(self, namespace: str, spec: OculusSpec):
        self.namespace = namespace
        self.spec = spec
    
    @abstractmethod
    def render(self, component: str) -> str:
        """Render configuration for a specific component."""
        pass
    
    def get_s3_endpoint(self) -> str:
        if self.spec.storage.s3:
            return self.spec.storage.s3.endpoint
        return ""
    
    def get_bucket_name(self, component: str, default: str) -> str:
        if self.spec.storage.s3 and self.spec.storage.s3.components:
            comp_config = self.spec.storage.s3.components.get(component)
            if comp_config and comp_config.bucket:
                return comp_config.bucket
        return default
```

### Step 2.2: Create Component Renderers

**Files to create:**
- `oculus_operator/renderers/mimir_renderer.py`
- `oculus_operator/renderers/loki_renderer.py`
- `oculus_operator/renderers/tempo_renderer.py`
- `oculus_operator/renderers/grafana_renderer.py`

```python
# mimir_renderer.py
class MimirRenderer(ConfigRenderer):
    def render(self, component: str) -> str:
        match component:
            case "distributor":
                return self._render_distributor()
            case "ingester":
                return self._render_ingester()
            # ... etc
    
    def _render_distributor(self) -> str:
        config = MimirDistributorFullConfig(
            namespace=self.namespace,
            multitenancy_enabled=self.spec.multitenancy.enabled,
            # ... build from spec
        )
        return config.to_yaml()
```

## Phase 3: Builder Integration (Week 4)

### Step 3.1: Update Builders to Use Renderers

**Files to modify:**
- `oculus_operator/builders/mimir_builder.py`
- `oculus_operator/builders/loki_builder.py`
- `oculus_operator/builders/tempo_builder.py`
- `oculus_operator/builders/grafana_builder.py`

**Migration approach:**
```python
# Before (in builders)
from oculus_operator.templates import MimirDistributorConfig as MimirDistributorTemplate

# After
from oculus_operator.renderers import MimirRenderer

class MimirBuilder(BaseComponentBuilder):
    def __init__(self):
        super().__init__('mimir')
        self.renderer = None  # Initialized per build
    
    def build_all(self, namespace: str, spec: OculusSpec) -> list[Any]:
        self.renderer = MimirRenderer(namespace, spec)
        # ... rest of build logic
    
    def _build_distributor(self, namespace: str, spec: OculusSpec) -> list[Any]:
        # New approach using renderer
        config_yaml = self.renderer.render("distributor")
        # ... create ConfigMap
```

## Phase 4: CRD-Model Alignment (Week 5)

### Step 4.1: Audit Current Discrepancies

Compare:
- `helm/oculus-operator/templates/crd.yaml`
- `oculus_operator/models.py`

Document all mismatches in field names, types, and defaults.

### Step 4.2: Create CRD Generation Script

**Files to create:**
- `scripts/generate_crd.py`

```python
"""Generate CRD schema from Pydantic models."""
from oculus_operator.models import OculusSpec, TenantSpec

def generate_openapi_schema(model: type) -> dict:
    """Generate OpenAPI v3 schema from Pydantic model."""
    return model.model_json_schema()

def convert_to_k8s_schema(openapi_schema: dict) -> dict:
    """Convert OpenAPI schema to Kubernetes CRD format."""
    # Transform schema for CRD compatibility
    pass
```

### Step 4.3: Update CRD Template

Modify CRD to match Pydantic models exactly, or generate CRD from models.

## Phase 5: Configuration Validation (Week 6)

### Step 5.1: Add Upstream-Aligned Validators

**Mimir validators:**
```python
class MimirLimitsConfig(BaseConfig):
    ingestion_rate: int = Field(default=10000, ge=0)
    ingestion_burst_size: int = Field(default=20000, ge=0)
    max_global_series_per_user: int = Field(default=150000, ge=0)
    
    @field_validator("ingestion_burst_size")
    @classmethod
    def validate_burst_greater_than_rate(cls, v, info):
        rate = info.data.get("ingestion_rate", 10000)
        if v < rate:
            raise ValueError("ingestion_burst_size must be >= ingestion_rate")
        return v
```

**Loki validators:**
```python
class LokiLimitsConfig(BaseConfig):
    reject_old_samples: bool = True
    reject_old_samples_max_age: str = "168h"
    
    @field_validator("reject_old_samples_max_age")
    @classmethod
    def validate_duration_format(cls, v: str) -> str:
        import re
        if not re.match(r"^\d+[smhd]$", v):
            raise ValueError("Duration must be in format: 168h, 24h, 60m, etc.")
        return v
```

## Phase 6: Testing (Week 7)

### Step 6.1: Unit Tests for Config Models

**Files to create:**
- `tests/test_configs/test_mimir_configs.py`
- `tests/test_configs/test_loki_configs.py`
- `tests/test_configs/test_tempo_configs.py`
- `tests/test_configs/test_grafana_configs.py`

### Step 6.2: Integration Tests for Renderers

**Files to create:**
- `tests/test_renderers/test_mimir_renderer.py`
- `tests/test_renderers/test_loki_renderer.py`
- `tests/test_renderers/test_tempo_renderer.py`
- `tests/test_renderers/test_grafana_renderer.py`

### Step 6.3: Regression Tests

Ensure new renderers produce identical output to old templates.

```python
def test_mimir_distributor_output_matches():
    """Verify new renderer matches old template output."""
    spec = create_test_spec()
    
    # Old approach
    old_template = MimirDistributorConfig()
    old_output = old_template.render("oculus", spec)
    
    # New approach
    renderer = MimirRenderer("oculus", spec)
    new_output = renderer.render("distributor")
    
    # Compare (ignoring whitespace differences)
    assert normalize_yaml(old_output) == normalize_yaml(new_output)
```

## Phase 7: Traefik & Consul Configuration Models (Week 8)

### Step 7.1: Create Traefik Configuration Models

**Files to create:**
- `oculus_operator/configs/traefik/__init__.py`
- `oculus_operator/configs/traefik/static.py`
- `oculus_operator/configs/traefik/dynamic.py`

**Key configuration structures (from Traefik docs):**

```python
# static.py
class TraefikStaticConfig(BaseConfig):
    entryPoints: Dict[str, TraefikEntryPointConfig]
    providers: TraefikProvidersConfig
    ping: TraefikPingConfig
    log: TraefikLogConfig
    accessLog: Optional[TraefikAccessLogConfig]
    metrics: Optional[TraefikMetricsConfig]
    tls: Optional[TraefikTLSConfig]

# dynamic.py
class TraefikDynamicConfig(BaseConfig):
    http: TraefikHTTPConfig  # Contains routers, services, middlewares
```

### Step 7.2: Create Consul Configuration Models

**Files to create:**
- `oculus_operator/configs/consul/__init__.py`
- `oculus_operator/configs/consul/server.py`

**Key configuration structures (from Consul docs):**

```python
# server.py
class ConsulServerConfig(BaseConfig):
    datacenter: str = "oculus"
    data_dir: str = "/consul/data"
    server: bool = True
    bootstrap_expect: int = 3
    retry_join: List[str]
    ports: ConsulPortsConfig
    ui_config: ConsulUIConfig
    connect: ConsulConnectConfig
    acl: ConsulACLConfig
    telemetry: Optional[ConsulTelemetryConfig]
    
    def to_json(self) -> str:
        """Consul uses JSON format for configuration."""
        return json.dumps(self.model_dump(exclude_none=True), indent=2)
```

### Step 7.3: Create Traefik and Consul Renderers

**Files to create:**
- `oculus_operator/renderers/traefik_renderer.py`
- `oculus_operator/renderers/consul_renderer.py`

```python
# traefik_renderer.py
class TraefikRenderer(ConfigRenderer):
    def render(self, component: str) -> str:
        match component:
            case "static":
                return self._render_static()
            case "dynamic":
                return self._render_dynamic()

# consul_renderer.py
class ConsulRenderer(ConfigRenderer):
    def render(self, component: str) -> str:
        match component:
            case "server":
                return self._render_server()
```

### Step 7.4: Update Gateway and Consul Builders

**Files to modify:**
- `oculus_operator/builders/gateway_builder.py`
- `oculus_operator/builders/consul_builder.py` (if exists)

## Phase 8: Documentation (Week 9 - Final Stage)

### Step 8.1: Update Code Documentation

- Add docstrings to all new models
- Update module-level documentation
- Add usage examples

### Step 8.2: Update Project Documentation

**Files to update:**
- `operator/README.md`
- `operator/MANIFEST_GENERATION.md`
- `operator/PROJECT_STRUCTURE.md`

### Step 8.3: Create Migration Guide

**Files to create:**
- `operator/docs/PYDANTIC_MIGRATION.md`

## Rollback Plan

If issues are discovered:

1. **Feature Flag Rollback**: Add environment variable to switch between old/new renderers
2. **Git Revert**: Keep old templates until new system is proven stable
3. **Gradual Rollout**: Enable new system per-component

## Success Criteria

- [ ] All configuration models pass validation tests
- [ ] Rendered configs match old templates exactly (or with documented improvements)
- [ ] All existing tests pass
- [ ] New tests achieve >90% coverage
- [ ] Documentation is complete
- [ ] No regressions in deployed configurations

## Timeline Summary

| Week | Phase | Prompts | Deliverables |
|------|-------|---------|--------------|
| 1-2 | Config Models | 01-04 | Mimir, Loki, Tempo, Grafana config models |
| 3 | Renderers | 05 | All component renderers |
| 4 | Validation | 06 | Upstream-aligned validators |
| 5 | CRD Alignment | 07 | Synchronized CRD and models |
| 6 | Testing | 08 | Full test suite |
| 7 | Gateway & Consul | 09-10 | Traefik and Consul config models |
| 8 | Documentation | 11 | API docs, migration guide |
| 9 | Builder Integration | 12 | Migrate builders to use renderers |
| 10 | Test Fixes | 13 | Fix failing regression tests |
| 11 | Cleanup | 14 | Remove old templates, finalize

