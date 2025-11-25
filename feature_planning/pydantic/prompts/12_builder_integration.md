# Prompt 12: Builder Integration

## Objective

Migrate all component builders from the old f-string template system to the new Pydantic-based renderers. This is the critical step that activates the new configuration system in production.

## Context

The Pydantic refactoring is complete:
- ✅ All config models created (`oculus_operator/configs/`)
- ✅ All renderers created (`oculus_operator/renderers/`)
- ✅ Validators implemented
- ✅ Unit tests passing

**However, builders still use the OLD template system:**

```python
# Current state - OLD system (templates)
from oculus_operator.templates import MimirDistributorConfig, ...
```

This prompt guides the migration to:

```python
# Target state - NEW system (renderers)
from oculus_operator.renderers import MimirRenderer
```

## Prerequisites

- Complete Prompts 01-11 (all config models and renderers)
- Understanding of the builder pattern in `oculus_operator/builders/`
- Familiarity with both old templates and new renderers

## Files to Modify

### 1. `oculus_operator/builders/mimir_builder.py`

**Current imports to replace:**
```python
# OLD - Remove these
from oculus_operator.templates import (
    MimirDistributorConfig,
    MimirIngesterConfig,
    MimirQuerierConfig,
    MimirQueryFrontendConfig,
    MimirStoreGatewayConfig,
    MimirCompactorConfig,
)
```

**New imports:**
```python
# NEW - Add these
from oculus_operator.renderers import MimirRenderer
```

**Migration pattern:**

```python
class MimirBuilder(BaseComponentBuilder):
    def __init__(self):
        super().__init__('mimir')
        self.renderer: Optional[MimirRenderer] = None  # NEW: Add renderer instance
    
    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        if not self.is_enabled(spec):
            return []
        
        # NEW: Initialize renderer once per build
        self.renderer = MimirRenderer(namespace, spec)
        
        resources = []
        resources.extend(self._build_distributor(namespace, spec))
        resources.extend(self._build_ingester(namespace, spec))
        # ... etc
        return resources
    
    def _build_distributor(self, namespace: str, spec: OculusSpec) -> List[Any]:
        # OLD approach:
        # config_template = MimirDistributorConfig()
        # config_yaml = config_template.render(namespace, spec)
        
        # NEW approach:
        config_yaml = self.renderer.render("distributor")
        
        # Rest of the method stays the same (ConfigMap creation, etc.)
        config_map = self._create_config_map(
            namespace=namespace,
            name="mimir-distributor-config",
            data={"config.yaml": config_yaml},
            labels=self._get_labels("distributor"),
        )
        # ...
```

### 2. `oculus_operator/builders/loki_builder.py`

**Replace imports:**
```python
# OLD
from oculus_operator.templates import (
    LokiDistributorConfig,
    LokiIngesterConfig,
    LokiQuerierConfig,
    LokiQueryFrontendConfig,
    LokiCompactorConfig,
)

# NEW
from oculus_operator.renderers import LokiRenderer
```

**Migration pattern:**
```python
class LokiBuilder(BaseComponentBuilder):
    def __init__(self):
        super().__init__('loki')
        self.renderer: Optional[LokiRenderer] = None
    
    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        if not self.is_enabled(spec):
            return []
        
        self.renderer = LokiRenderer(namespace, spec)
        # ... rest of build logic
    
    def _build_distributor(self, namespace: str, spec: OculusSpec) -> List[Any]:
        config_yaml = self.renderer.render("distributor")
        # ... create ConfigMap
```

### 3. `oculus_operator/builders/tempo_builder.py`

**Replace imports:**
```python
# OLD
from oculus_operator.templates import (
    TempoDistributorConfig,
    TempoIngesterConfig,
    TempoQuerierConfig,
    TempoCompactorConfig,
)

# NEW
from oculus_operator.renderers import TempoRenderer
```

**Migration pattern:**
```python
class TempoBuilder(BaseComponentBuilder):
    def __init__(self):
        super().__init__('tempo')
        self.renderer: Optional[TempoRenderer] = None
    
    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        if not self.is_enabled(spec):
            return []
        
        self.renderer = TempoRenderer(namespace, spec)
        # ... rest of build logic
```

### 4. `oculus_operator/builders/grafana_builder.py`

**Replace imports:**
```python
# OLD
from oculus_operator.templates import GrafanaConfig, GrafanaDatasourcesConfig

# NEW
from oculus_operator.renderers import GrafanaRenderer
```

**Migration pattern:**
```python
class GrafanaBuilder(BaseComponentBuilder):
    def __init__(self):
        super().__init__('grafana')
        self.renderer: Optional[GrafanaRenderer] = None
    
    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        if not self.is_enabled(spec):
            return []
        
        self.renderer = GrafanaRenderer(namespace, spec)
        resources = []
        resources.extend(self._build_server(namespace, spec))
        return resources
    
    def _build_server(self, namespace: str, spec: OculusSpec) -> List[Any]:
        # Server config (INI format)
        server_ini = self.renderer.render("server")
        
        # Datasources config (YAML format)
        datasources_yaml = self.renderer.render("datasources")
        
        # Create ConfigMaps
        server_config_map = self._create_config_map(
            namespace=namespace,
            name="grafana-config",
            data={"grafana.ini": server_ini},
            labels=self._get_labels("server"),
        )
        
        datasources_config_map = self._create_config_map(
            namespace=namespace,
            name="grafana-datasources",
            data={"datasources.yaml": datasources_yaml},
            labels=self._get_labels("datasources"),
        )
        # ...
```

### 5. `oculus_operator/builders/gateway_builder.py`

**Replace imports:**
```python
# OLD
from oculus_operator.templates import (
    TraefikStaticConfigTemplate,
    TraefikDynamicConfigTemplate,
)

# NEW
from oculus_operator.renderers import TraefikRenderer
```

**Migration pattern:**
```python
class GatewayBuilder(BaseComponentBuilder):
    def __init__(self):
        super().__init__('gateway')
        self.renderer: Optional[TraefikRenderer] = None
    
    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        if not self.is_enabled(spec):
            return []
        
        self.renderer = TraefikRenderer(namespace, spec)
        resources = []
        resources.extend(self._build_gateway(namespace, spec))
        return resources
    
    def _build_gateway(self, namespace: str, spec: OculusSpec) -> List[Any]:
        # Static config (traefik.yaml)
        static_yaml = self.renderer.render("static")
        
        # Dynamic config (routers, services, middlewares)
        dynamic_yaml = self.renderer.render("dynamic")
        
        # Create ConfigMaps
        static_config_map = self._create_config_map(
            namespace=namespace,
            name="gateway-static-config",
            data={"traefik.yaml": static_yaml},
            labels=self._get_labels("gateway"),
        )
        
        dynamic_config_map = self._create_config_map(
            namespace=namespace,
            name="gateway-dynamic-config",
            data={"dynamic.yaml": dynamic_yaml},
            labels=self._get_labels("gateway"),
        )
        # ...
```

### 6. `oculus_operator/builders/consul_builder.py`

**Replace imports:**
```python
# OLD
from oculus_operator.templates import ConsulConfig

# NEW
from oculus_operator.renderers import ConsulRenderer
```

**Migration pattern:**
```python
class ConsulBuilder(BaseComponentBuilder):
    def __init__(self):
        super().__init__('consul')
        self.renderer: Optional[ConsulRenderer] = None
    
    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        self.renderer = ConsulRenderer(namespace, spec)
        resources = []
        resources.extend(self._build_consul(namespace, spec))
        return resources
    
    def _build_consul(self, namespace: str, spec: OculusSpec) -> List[Any]:
        # Consul uses JSON format
        config_json = self.renderer.render("server")
        
        config_map = self._create_config_map(
            namespace=namespace,
            name="consul-config",
            data={"consul.json": config_json},
            labels=self._get_labels("consul"),
        )
        # ...
```

## Step-by-Step Migration Process

### Step 1: Create Feature Branch
```bash
git checkout -b feature/pydantic-builder-integration
```

### Step 2: Migrate One Builder at a Time

Start with the simplest builder (e.g., `consul_builder.py`) to validate the pattern:

1. Update imports
2. Add renderer instance variable
3. Initialize renderer in `build_all()`
4. Replace template calls with renderer calls
5. Run tests
6. Verify generated configs match expected output

### Step 3: Run Regression Tests

After each builder migration:
```bash
pytest tests/test_integration/test_regression.py -v -k "mimir"
pytest tests/test_integration/test_regression.py -v -k "loki"
# ... etc
```

### Step 4: Verify Generated Configs

Create a simple validation script:
```python
# scripts/validate_config_migration.py
from oculus_operator.builders import MimirBuilder
from oculus_operator.models import OculusSpec

# Create test spec
spec = OculusSpec.model_validate({
    "namespace": "oculus",
    "storage": {"s3": {"endpoint": "http://minio:9000"}},
    # ... minimal required fields
})

# Build resources
builder = MimirBuilder()
resources = builder.build_all("oculus", spec)

# Extract and validate ConfigMaps
for resource in resources:
    if hasattr(resource, 'data'):
        for filename, content in resource.data.items():
            print(f"=== {filename} ===")
            print(content[:500])  # First 500 chars
            print()
```

## Validation Checklist

For each builder, verify:

- [ ] Imports updated from templates to renderers
- [ ] Renderer instance added to class
- [ ] Renderer initialized in `build_all()`
- [ ] All template calls replaced with renderer calls
- [ ] ConfigMap data keys unchanged (e.g., "config.yaml", "grafana.ini")
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] Generated configs are valid YAML/JSON/INI

## Component-Specific Notes

### Mimir
- 6 microservices: distributor, ingester, querier, query-frontend, store-gateway, compactor
- All use YAML format
- Renderer components: `"distributor"`, `"ingester"`, `"querier"`, `"query_frontend"`, `"store_gateway"`, `"compactor"`

### Loki
- 5 microservices: distributor, ingester, querier, query-frontend, compactor
- All use YAML format
- Renderer components: `"distributor"`, `"ingester"`, `"querier"`, `"query_frontend"`, `"compactor"`

### Tempo
- 4 microservices: distributor, ingester, querier, compactor
- All use YAML format
- Renderer components: `"distributor"`, `"ingester"`, `"querier"`, `"compactor"`

### Grafana
- 2 config types: server (INI), datasources (YAML)
- Renderer components: `"server"`, `"datasources"`

### Gateway (Traefik)
- 2 config types: static (YAML), dynamic (YAML)
- Renderer components: `"static"`, `"dynamic"`

### Consul
- 1 config type: server (JSON)
- Renderer component: `"server"`

## Expected Outcome

After completing this prompt:
- All 6 builders use the new Pydantic renderer system
- Old template imports removed from builders
- All existing tests pass
- Generated configs are functionally equivalent

## Rollback Strategy

If issues are discovered:

1. **Quick rollback**: Revert to template imports
2. **Feature flag** (optional):
```python
import os
USE_PYDANTIC_RENDERERS = os.getenv("OCULUS_USE_PYDANTIC_RENDERERS", "true").lower() == "true"

if USE_PYDANTIC_RENDERERS:
    from oculus_operator.renderers import MimirRenderer
else:
    from oculus_operator.templates import MimirDistributorConfig
```

## Next Steps

After completing this task:
1. Run full test suite: `pytest tests/ -v`
2. Proceed to Prompt 13: Fix Failing Tests
3. Proceed to Prompt 14: Cleanup (remove old templates)

