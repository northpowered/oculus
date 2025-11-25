# Prompt 05: Template Refactoring to Renderers

## Objective

Create renderer classes that use Pydantic models from Prompts 01-04 to replace the existing f-string templates.

## Context

The current template system in `oculus_operator/templates/` uses f-strings to generate YAML configurations. We will create a new renderer system that:
1. Uses Pydantic models for type-safe configuration
2. Provides cleaner serialization
3. Maintains backward compatibility during migration

## Prerequisites

- Complete Prompts 01-04 (all config models)
- Review current `oculus_operator/templates/` for all template classes

## Files to Create

### 1. `oculus_operator/renderers/__init__.py`

```python
"""Configuration renderers for observability components."""

from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.renderers.mimir_renderer import MimirRenderer
from oculus_operator.renderers.loki_renderer import LokiRenderer
from oculus_operator.renderers.tempo_renderer import TempoRenderer
from oculus_operator.renderers.grafana_renderer import GrafanaRenderer

__all__ = [
    "ConfigRenderer",
    "MimirRenderer",
    "LokiRenderer",
    "TempoRenderer",
    "GrafanaRenderer",
]
```

### 2. `oculus_operator/renderers/base.py`

```python
"""Base renderer class for configuration generation."""

from abc import ABC, abstractmethod
from typing import Optional
from oculus_operator.models import OculusSpec


class ConfigRenderer(ABC):
    """Base class for configuration renderers.
    
    Renderers generate component-specific configuration YAML/INI
    from the OculusSpec CRD specification.
    """
    
    def __init__(self, namespace: str, spec: OculusSpec):
        """
        Initialize renderer.
        
        Args:
            namespace: Kubernetes namespace
            spec: OculusSpec with platform configuration
        """
        self.namespace = namespace
        self.spec = spec
    
    @abstractmethod
    def render(self, component: str) -> str:
        """
        Render configuration for a specific component.
        
        Args:
            component: Component/microservice name (e.g., 'distributor', 'ingester')
        
        Returns:
            Configuration as YAML or INI string
        """
        pass
    
    # Helper methods for extracting values from spec
    
    def get_s3_endpoint(self) -> str:
        """Get S3 endpoint from spec."""
        if self.spec.storage.s3:
            return self.spec.storage.s3.endpoint
        return "${S3_ENDPOINT}"
    
    def get_s3_region(self) -> str:
        """Get S3 region from spec."""
        if self.spec.storage.s3:
            return self.spec.storage.s3.region
        return "${S3_REGION:-us-east-1}"
    
    def get_s3_force_path_style(self) -> bool:
        """Get S3 force path style setting."""
        if self.spec.storage.s3:
            return self.spec.storage.s3.force_path_style
        return False
    
    def get_bucket_name(self, component: str, default: str) -> str:
        """Get component-specific bucket name."""
        if self.spec.storage.s3 and self.spec.storage.s3.components:
            comp_config = self.spec.storage.s3.components.get(component)
            if comp_config and comp_config.bucket:
                return comp_config.bucket
        return f"${{{component.upper()}_BUCKET_NAME:-{default}}}"
    
    def get_multitenancy_enabled(self) -> bool:
        """Get multitenancy enabled setting."""
        return self.spec.multitenancy.enabled
    
    def get_auth_enabled(self) -> bool:
        """Get auth enabled setting."""
        return self.spec.multitenancy.auth_enabled
    
    def get_consul_host(self) -> str:
        """Get Consul host for the namespace."""
        return f"consul.{self.namespace}.svc.cluster.local:8500"
```

### 3. `oculus_operator/renderers/mimir_renderer.py`

```python
"""Mimir configuration renderer."""

from typing import Literal
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.configs.mimir import (
    MimirDistributorFullConfig,
    MimirIngesterFullConfig,
    MimirQuerierFullConfig,
    MimirQueryFrontendFullConfig,
    MimirStoreGatewayFullConfig,
    MimirCompactorFullConfig,
)


MimirComponent = Literal[
    "distributor",
    "ingester",
    "querier",
    "query-frontend",
    "store-gateway",
    "compactor",
]


class MimirRenderer(ConfigRenderer):
    """Renderer for Mimir component configurations."""
    
    def render(self, component: MimirComponent) -> str:
        """
        Render configuration for a Mimir microservice.
        
        Args:
            component: Mimir microservice name
        
        Returns:
            Mimir configuration YAML
        """
        match component:
            case "distributor":
                return self._render_distributor()
            case "ingester":
                return self._render_ingester()
            case "querier":
                return self._render_querier()
            case "query-frontend":
                return self._render_query_frontend()
            case "store-gateway":
                return self._render_store_gateway()
            case "compactor":
                return self._render_compactor()
            case _:
                raise ValueError(f"Unknown Mimir component: {component}")
    
    def _render_distributor(self) -> str:
        """Render distributor configuration."""
        config = MimirDistributorFullConfig.from_oculus_spec(
            namespace=self.namespace,
            multitenancy_enabled=self.get_multitenancy_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("mimir", "mimir-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()
    
    def _render_ingester(self) -> str:
        """Render ingester configuration."""
        config = MimirIngesterFullConfig.from_oculus_spec(
            namespace=self.namespace,
            multitenancy_enabled=self.get_multitenancy_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("mimir", "mimir-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()
    
    def _render_querier(self) -> str:
        """Render querier configuration."""
        config = MimirQuerierFullConfig.from_oculus_spec(
            namespace=self.namespace,
            multitenancy_enabled=self.get_multitenancy_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("mimir", "mimir-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()
    
    def _render_query_frontend(self) -> str:
        """Render query-frontend configuration."""
        config = MimirQueryFrontendFullConfig.from_oculus_spec(
            namespace=self.namespace,
            multitenancy_enabled=self.get_multitenancy_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("mimir", "mimir-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()
    
    def _render_store_gateway(self) -> str:
        """Render store-gateway configuration."""
        config = MimirStoreGatewayFullConfig.from_oculus_spec(
            namespace=self.namespace,
            multitenancy_enabled=self.get_multitenancy_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("mimir", "mimir-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()
    
    def _render_compactor(self) -> str:
        """Render compactor configuration."""
        config = MimirCompactorFullConfig.from_oculus_spec(
            namespace=self.namespace,
            multitenancy_enabled=self.get_multitenancy_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("mimir", "mimir-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()
```

### 4. `oculus_operator/renderers/loki_renderer.py`

```python
"""Loki configuration renderer."""

from typing import Literal
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.configs.loki import (
    LokiDistributorFullConfig,
    LokiIngesterFullConfig,
    LokiQuerierFullConfig,
    LokiQueryFrontendFullConfig,
    LokiCompactorFullConfig,
)


LokiComponent = Literal[
    "distributor",
    "ingester",
    "querier",
    "query-frontend",
    "compactor",
]


class LokiRenderer(ConfigRenderer):
    """Renderer for Loki component configurations."""
    
    def render(self, component: LokiComponent) -> str:
        """Render configuration for a Loki microservice."""
        match component:
            case "distributor":
                return self._render_distributor()
            case "ingester":
                return self._render_ingester()
            case "querier":
                return self._render_querier()
            case "query-frontend":
                return self._render_query_frontend()
            case "compactor":
                return self._render_compactor()
            case _:
                raise ValueError(f"Unknown Loki component: {component}")
    
    def _render_distributor(self) -> str:
        config = LokiDistributorFullConfig.from_oculus_spec(
            namespace=self.namespace,
            auth_enabled=self.get_auth_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("loki", "loki-data"),
            s3_region=self.get_s3_region(),
            s3_force_path_style=self.get_s3_force_path_style(),
        )
        return config.to_yaml()
    
    def _render_ingester(self) -> str:
        config = LokiIngesterFullConfig.from_oculus_spec(
            namespace=self.namespace,
            auth_enabled=self.get_auth_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("loki", "loki-data"),
            s3_region=self.get_s3_region(),
            s3_force_path_style=self.get_s3_force_path_style(),
        )
        return config.to_yaml()
    
    def _render_querier(self) -> str:
        config = LokiQuerierFullConfig.from_oculus_spec(
            namespace=self.namespace,
            auth_enabled=self.get_auth_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("loki", "loki-data"),
            s3_region=self.get_s3_region(),
            s3_force_path_style=self.get_s3_force_path_style(),
        )
        return config.to_yaml()
    
    def _render_query_frontend(self) -> str:
        config = LokiQueryFrontendFullConfig.from_oculus_spec(
            namespace=self.namespace,
            auth_enabled=self.get_auth_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("loki", "loki-data"),
            s3_region=self.get_s3_region(),
            s3_force_path_style=self.get_s3_force_path_style(),
        )
        return config.to_yaml()
    
    def _render_compactor(self) -> str:
        config = LokiCompactorFullConfig.from_oculus_spec(
            namespace=self.namespace,
            auth_enabled=self.get_auth_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("loki", "loki-data"),
            s3_region=self.get_s3_region(),
            s3_force_path_style=self.get_s3_force_path_style(),
        )
        return config.to_yaml()
```

### 5. `oculus_operator/renderers/tempo_renderer.py`

```python
"""Tempo configuration renderer."""

from typing import Literal
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.configs.tempo import (
    TempoDistributorFullConfig,
    TempoIngesterFullConfig,
    TempoQuerierFullConfig,
    TempoCompactorFullConfig,
)


TempoComponent = Literal[
    "distributor",
    "ingester",
    "querier",
    "compactor",
]


class TempoRenderer(ConfigRenderer):
    """Renderer for Tempo component configurations."""
    
    def render(self, component: TempoComponent) -> str:
        """Render configuration for a Tempo microservice."""
        match component:
            case "distributor":
                return self._render_distributor()
            case "ingester":
                return self._render_ingester()
            case "querier":
                return self._render_querier()
            case "compactor":
                return self._render_compactor()
            case _:
                raise ValueError(f"Unknown Tempo component: {component}")
    
    def _render_distributor(self) -> str:
        config = TempoDistributorFullConfig.from_oculus_spec(
            namespace=self.namespace,
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("tempo", "tempo-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()
    
    def _render_ingester(self) -> str:
        config = TempoIngesterFullConfig.from_oculus_spec(
            namespace=self.namespace,
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("tempo", "tempo-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()
    
    def _render_querier(self) -> str:
        config = TempoQuerierFullConfig.from_oculus_spec(
            namespace=self.namespace,
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("tempo", "tempo-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()
    
    def _render_compactor(self) -> str:
        config = TempoCompactorFullConfig.from_oculus_spec(
            namespace=self.namespace,
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("tempo", "tempo-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()
```

### 6. `oculus_operator/renderers/grafana_renderer.py`

```python
"""Grafana configuration renderer."""

from typing import Literal, Optional
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.configs.grafana import (
    GrafanaFullConfig,
    GrafanaDatasourcesConfig,
)


GrafanaComponent = Literal["server", "datasources"]


class GrafanaRenderer(ConfigRenderer):
    """Renderer for Grafana configurations."""
    
    def render(self, component: GrafanaComponent) -> str:
        """Render Grafana configuration."""
        match component:
            case "server":
                return self._render_server()
            case "datasources":
                return self._render_datasources()
            case _:
                raise ValueError(f"Unknown Grafana component: {component}")
    
    def _get_domain(self) -> Optional[str]:
        """Get Grafana domain from ingress config."""
        if self.spec.grafana and self.spec.grafana.ingress:
            return self.spec.grafana.ingress.host
        return None
    
    def _get_subpath(self) -> Optional[str]:
        """Get Grafana subpath from ingress config."""
        if self.spec.grafana and self.spec.grafana.ingress:
            return self.spec.grafana.ingress.path_prefix or None
        return None
    
    def _render_server(self) -> str:
        """Render grafana.ini configuration."""
        config = GrafanaFullConfig.from_oculus_spec(
            namespace=self.namespace,
            domain=self._get_domain(),
            subpath=self._get_subpath(),
        )
        return config.to_ini()
    
    def _render_datasources(self) -> str:
        """Render datasources.yaml configuration."""
        config = GrafanaDatasourcesConfig.for_namespace(
            namespace=self.namespace,
            multitenancy_enabled=self.get_multitenancy_enabled(),
            default_tenant=self.spec.multitenancy.default_tenant,
        )
        return config.to_yaml()
```

## Update Builders to Use Renderers

### Modify `oculus_operator/builders/mimir_builder.py`

```python
# Add import
from oculus_operator.renderers import MimirRenderer

class MimirBuilder(BaseComponentBuilder):
    def __init__(self):
        super().__init__('mimir')
        self.renderer: Optional[MimirRenderer] = None
        # ... other initializations
    
    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        # Initialize renderer
        self.renderer = MimirRenderer(namespace, spec)
        # ... rest of build logic
    
    def _build_distributor(self, namespace: str, spec: OculusSpec) -> List[Any]:
        # Use renderer instead of template
        config_yaml = self.renderer.render("distributor")
        configmap = self._build_configmap(
            namespace, 
            f"{self.component_name}-distributor-config",
            labels,
            config_yaml
        )
        # ... rest of method
```

## Validation Steps

1. **Regression Testing**:

```python
def test_renderer_output_matches_template():
    """Ensure new renderer produces same output as old template."""
    spec = create_test_spec()
    namespace = "oculus"
    
    # Old approach
    from oculus_operator.templates import MimirDistributorConfig
    old_template = MimirDistributorConfig()
    old_output = old_template.render(namespace, spec)
    
    # New approach
    from oculus_operator.renderers import MimirRenderer
    renderer = MimirRenderer(namespace, spec)
    new_output = renderer.render("distributor")
    
    # Normalize and compare
    import yaml
    old_parsed = yaml.safe_load(old_output)
    new_parsed = yaml.safe_load(new_output)
    
    # Compare key fields
    assert old_parsed["target"] == new_parsed["target"]
    assert old_parsed["multitenancy_enabled"] == new_parsed["multitenancy_enabled"]
```

2. **Integration Testing**:

```python
def test_full_builder_with_renderer():
    """Test that builder works with new renderer."""
    spec = create_test_spec()
    builder = MimirBuilder()
    resources = builder.build_all("oculus", spec)
    
    # Find distributor ConfigMap
    configmaps = [r for r in resources if r.kind == "ConfigMap"]
    distributor_cm = next(
        cm for cm in configmaps 
        if "distributor-config" in cm.metadata.name
    )
    
    # Verify config content
    config_yaml = distributor_cm.data["mimir.yaml"]
    config = yaml.safe_load(config_yaml)
    assert config["target"] == "distributor"
```

## Migration Strategy

1. **Phase 1**: Add renderers alongside templates (no code changes to builders)
2. **Phase 2**: Add feature flag to switch between template/renderer
3. **Phase 3**: Update builders to use renderers by default
4. **Phase 4**: Remove old templates after validation period

## Expected Outcome

- Clean renderer classes for all components
- Type-safe configuration generation
- Backward-compatible migration path
- Regression tests passing

## Next Steps

After completing this task:
1. Run all tests: `pytest tests/test_renderers/`
2. Proceed to Prompt 06: Validation Enhancement

