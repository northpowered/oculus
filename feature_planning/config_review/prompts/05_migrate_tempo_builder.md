# Prompt 05: Migrate TempoBuilder to Use TempoRenderer

## Objective

Migrate the `TempoBuilder` class to use the Pydantic-based `TempoRenderer` instead of legacy f-string templates for configuration generation.

## Problem Statement

**Current State:**
- `TempoBuilder` imports and uses legacy template classes
- Templates use f-strings for configuration generation
- No type safety or validation

**Current TempoBuilder imports:**
```python
from oculus_operator.templates import (
    TempoDistributorConfig,
    TempoIngesterConfig,
    TempoQuerierConfig,
    TempoCompactorConfig,
)
```

**Target State:**
- Use `TempoRenderer` with Pydantic models
- Type-safe configuration generation
- Consistent with MimirBuilder approach

## Files to Modify

1. `operator/oculus_operator/builders/tempo_builder.py`
2. `operator/tests/test_builders/test_tempo_builder.py` (if exists)

## Implementation Steps

### Step 1: Update Imports

```python
# In operator/oculus_operator/builders/tempo_builder.py

# REMOVE these imports:
# from oculus_operator.templates import (
#     TempoDistributorConfig,
#     TempoIngesterConfig,
#     TempoQuerierConfig,
#     TempoCompactorConfig,
# )

# ADD this import:
from oculus_operator.renderers.tempo_renderer import TempoRenderer
from typing import Optional
```

### Step 2: Add Renderer to Class

```python
class TempoBuilder(BaseComponentBuilder):
    """Builder for Tempo component resources."""

    def __init__(self):
        """Initialize Tempo builder."""
        super().__init__('tempo')
        self.configmap_gen = ConfigMapGenerator()
        self.deployment_gen = DeploymentGenerator()
        self.statefulset_gen = StatefulSetGenerator()
        self.service_gen = ServiceGenerator()
        self.sa_gen = ServiceAccountGenerator()
        self.role_gen = RoleGenerator()
        self.rb_gen = RoleBindingGenerator()
        self.renderer: Optional[TempoRenderer] = None  # ADD THIS
```

### Step 3: Update build_all Method

```python
def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
    """Build all Tempo resources."""
    if not self.is_enabled(spec):
        self.logger.info("Tempo is disabled, skipping resource generation")
        return []

    # Initialize renderer once
    self.renderer = TempoRenderer(namespace, spec)  # ADD THIS

    resources = []
    resources.extend(self._build_rbac(namespace, spec))
    resources.extend(self._build_distributor(namespace, spec))
    resources.extend(self._build_ingester(namespace, spec))
    resources.extend(self._build_querier(namespace, spec))
    resources.extend(self._build_compactor(namespace, spec))

    self.logger.info(f"Built {len(resources)} Tempo resources for namespace {namespace}")
    return resources
```

### Step 4: Update Microservice Build Methods

Replace template usage with renderer:

```python
def _build_distributor(self, namespace: str, spec: OculusSpec) -> List[Any]:
    """Build distributor microservice resources."""
    microservice = "distributor"
    labels = self.get_base_labels(microservice)
    selector = self.get_selector_labels(microservice)

    # BEFORE (template):
    # config_template = TempoDistributorConfig()
    # config_yaml = config_template.render(namespace, spec)

    # AFTER (renderer):
    config_yaml = self.renderer.render("distributor")
    
    configmap = self._build_configmap(
        namespace, 
        f"{self.component_name}-{microservice}-config", 
        labels, 
        config_yaml
    )
    
    deployment = self._build_deployment(
        namespace, 
        f"{self.component_name}-{microservice}", 
        labels, 
        selector, 
        microservice, 
        spec, 
        self.get_replicas(spec)
    )
    
    service = self._build_service(
        namespace, 
        f"{self.component_name}-{microservice}", 
        labels, 
        selector, 
        [
            {"name": "http", "port": 3200, "targetPort": 3200}, 
            {"name": "grpc", "port": 9095, "targetPort": 9095}
        ]
    )

    return [configmap, deployment, service]


def _build_ingester(self, namespace: str, spec: OculusSpec) -> List[Any]:
    """Build ingester microservice resources."""
    microservice = "ingester"
    labels = self.get_base_labels(microservice)
    selector = self.get_selector_labels(microservice)

    # Use renderer instead of template
    config_yaml = self.renderer.render("ingester")
    
    configmap = self._build_configmap(
        namespace, 
        f"{self.component_name}-{microservice}-config", 
        labels, 
        config_yaml
    )
    
    statefulset = self._build_statefulset(
        namespace, 
        f"{self.component_name}-{microservice}", 
        labels, 
        selector, 
        microservice, 
        spec, 
        self.get_replicas(spec)
    )
    
    service = self._build_service(
        namespace, 
        f"{self.component_name}-{microservice}", 
        labels, 
        selector, 
        [
            {"name": "http", "port": 3200, "targetPort": 3200}, 
            {"name": "grpc", "port": 9095, "targetPort": 9095}
        ]
    )

    return [configmap, statefulset, service]


def _build_querier(self, namespace: str, spec: OculusSpec) -> List[Any]:
    """Build querier microservice resources."""
    microservice = "querier"
    labels = self.get_base_labels(microservice)
    selector = self.get_selector_labels(microservice)

    # Use renderer instead of template
    config_yaml = self.renderer.render("querier")
    
    configmap = self._build_configmap(
        namespace, 
        f"{self.component_name}-{microservice}-config", 
        labels, 
        config_yaml
    )
    
    deployment = self._build_deployment(
        namespace, 
        f"{self.component_name}-{microservice}", 
        labels, 
        selector, 
        microservice, 
        spec, 
        self.get_replicas(spec)
    )
    
    service = self._build_service(
        namespace, 
        f"{self.component_name}-{microservice}", 
        labels, 
        selector, 
        [
            {"name": "http", "port": 3200, "targetPort": 3200}, 
            {"name": "grpc", "port": 9095, "targetPort": 9095}
        ]
    )

    return [configmap, deployment, service]


def _build_compactor(self, namespace: str, spec: OculusSpec) -> List[Any]:
    """Build compactor microservice resources."""
    microservice = "compactor"
    labels = self.get_base_labels(microservice)
    selector = self.get_selector_labels(microservice)

    # Use renderer instead of template
    config_yaml = self.renderer.render("compactor")
    
    configmap = self._build_configmap(
        namespace, 
        f"{self.component_name}-{microservice}-config", 
        labels, 
        config_yaml
    )
    
    statefulset = self._build_statefulset(
        namespace, 
        f"{self.component_name}-{microservice}", 
        labels, 
        selector, 
        microservice, 
        spec, 
        self.get_replicas(spec)
    )
    
    service = self._build_service(
        namespace, 
        f"{self.component_name}-{microservice}", 
        labels, 
        selector, 
        [
            {"name": "http", "port": 3200, "targetPort": 3200}, 
            {"name": "grpc", "port": 9095, "targetPort": 9095}
        ]
    )

    return [configmap, statefulset, service]
```

### Step 5: Verify TempoRenderer Exists and Works

Check that `TempoRenderer` is properly implemented:

```python
# In operator/oculus_operator/renderers/tempo_renderer.py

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
            case "metrics-generator":
                return self._render_metrics_generator()
            case _:
                raise ValueError(f"Unknown Tempo component: {component}")
```

### Step 6: Update Tests

```python
# In tests/test_builders/test_tempo_builder.py

import pytest
from unittest.mock import MagicMock
from oculus_operator.builders.tempo_builder import TempoBuilder
from oculus_operator.models import OculusSpec

class TestTempoBuilder:
    """Test TempoBuilder uses renderer correctly."""
    
    def test_uses_tempo_renderer(self):
        """Test that TempoBuilder uses TempoRenderer instead of templates."""
        builder = TempoBuilder()
        spec = MagicMock(spec=OculusSpec)
        spec.tempo.enabled = True
        
        # Build all resources
        resources = builder.build_all("test-ns", spec)
        
        # Verify renderer was initialized
        assert builder.renderer is not None
        
        # Verify resources were generated
        assert len(resources) > 0
    
    def test_distributor_config_generation(self):
        """Test distributor config is generated via renderer."""
        builder = TempoBuilder()
        spec = MagicMock(spec=OculusSpec)
        spec.tempo.enabled = True
        
        resources = builder.build_all("test-ns", spec)
        
        # Find distributor configmap
        configmaps = [r for r in resources if hasattr(r, 'data')]
        distributor_cm = next(
            (cm for cm in configmaps if 'distributor' in cm.metadata.name), 
            None
        )
        
        assert distributor_cm is not None
        assert 'tempo.yaml' in distributor_cm.data
```

## Validation

1. Run tests: `pytest tests/test_builders/test_tempo_builder.py -v`
2. Run Tempo config tests: `pytest tests/test_configs/test_tempo_configs.py -v`
3. Run renderer tests: `pytest tests/test_renderers/test_tempo_renderer.py -v`
4. Deploy and verify all Tempo pods start correctly

## Migration Checklist

- [ ] Update imports in `tempo_builder.py`
- [ ] Add `renderer` instance variable
- [ ] Initialize renderer in `build_all()`
- [ ] Update `_build_distributor()` to use renderer
- [ ] Update `_build_ingester()` to use renderer
- [ ] Update `_build_querier()` to use renderer
- [ ] Update `_build_compactor()` to use renderer
- [ ] Update/add tests
- [ ] Verify deployment works

## Note on Tempo (Currently Working)

Tempo pods are currently running (with some restarts). This migration is for consistency and maintainability, not to fix immediate errors. However, migrating ensures:
- Type-safe configuration
- Easier debugging
- Consistent codebase
- Future-proof for Tempo upgrades

## References

- [MimirBuilder as reference](../../../operator/oculus_operator/builders/mimir_builder.py)
- [TempoRenderer](../../../operator/oculus_operator/renderers/tempo_renderer.py)
- [Tempo Configuration Models](../../../operator/oculus_operator/configs/tempo/)

