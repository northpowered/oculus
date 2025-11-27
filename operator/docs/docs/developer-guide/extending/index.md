# Extending the Operator

This guide explains how to extend the Oculus Operator with custom functionality.

## Overview

The Oculus Operator is designed to be extensible. You can:

- **Add new components** - Integrate additional observability tools
- **Custom builders** - Create custom resource generation logic
- **Custom renderers** - Implement custom templating and transformations
- **Custom validators** - Add validation rules
- **Custom controllers** - Create additional controllers

---

## When to Extend vs Configure

### Use Configuration When

- ✅ Adjusting existing component settings
- ✅ Changing resource limits
- ✅ Enabling/disabling features
- ✅ Customizing storage backends
- ✅ Adding annotations/labels

**Example**: Changing Mimir replicas
```yaml
spec:
  mimir:
    replicas: 5
    resources:
      requests:
        cpu: "2"
```

### Extend the Operator When

- ✅ Adding entirely new components (e.g., Alertmanager, Thanos)
- ✅ Implementing custom deployment patterns
- ✅ Integrating with external systems
- ✅ Adding custom validation logic
- ✅ Implementing custom resource transformations

**Example**: Adding Alertmanager component
```python
class AlertmanagerBuilder(BaseComponentBuilder):
    def build_resources(self):
        # Custom builder logic
```

---

## Extension Points

The operator provides several extension points:

### 1. Component Builders

**Purpose**: Generate Kubernetes resources for components  
**Location**: `oculus_operator/builders/`  
**Base Class**: `BaseComponentBuilder`

**Use When**:
- Adding new observability components
- Customizing resource generation
- Implementing complex deployment patterns

**Guide**: [Adding Components](adding-components.md)

### 2. Configuration Generators

**Purpose**: Generate component-specific configuration files  
**Location**: `oculus_operator/configs/`  
**Base Class**: Custom per component

**Use When**:
- Adding configuration for new components
- Implementing custom config generation logic
- Templating configuration files

**Guide**: [Custom Builders](custom-builders.md)

### 3. Renderers

**Purpose**: Apply templates and transformations to resources  
**Location**: `oculus_operator/renderers/`  
**Base Class**: `BaseRenderer`

**Use When**:
- Implementing custom templating
- Applying transformations to resources
- Adding dynamic configuration

**Guide**: [Custom Renderers](custom-renderers.md)

### 4. Validators

**Purpose**: Validate CRD specifications  
**Location**: `oculus_operator/models.py`  
**Framework**: Pydantic validators

**Use When**:
- Adding field validation rules
- Implementing cross-field validation
- Enforcing business logic

**Example**:
```python
@field_validator("replicas")
@classmethod
def validate_replicas(cls, v: int) -> int:
    if v < 1 or v > 10:
        raise ValueError("replicas must be 1-10")
    return v
```

### 5. Handlers

**Purpose**: Handle CRD lifecycle events  
**Location**: `oculus_operator/handlers.py`  
**Framework**: Kopf handlers

**Use When**:
- Adding custom create/update/delete logic
- Implementing custom reconciliation
- Handling special events

**Example**:
```python
@kopf.on.create('oculus.io', 'v1', 'alertmanagers')
async def create_alertmanager(spec, **kwargs):
    # Handle alertmanager creation
```

---

## Architecture for Extensions

### Component Extension Pattern

```mermaid
graph TD
    A[New Component Config] --> B[Component Builder]
    B --> C[Config Generator]
    B --> D[Resource Generators]
    C --> E[ConfigMap]
    D --> F[Deployment]
    D --> G[Service]
    D --> H[Other Resources]
    E --> I[Apply to Cluster]
    F --> I
    G --> I
    H --> I
```

### Extension Workflow

1. **Define Model** - Add Pydantic model for configuration
2. **Create Builder** - Implement builder for resource generation
3. **Create Config Generator** - Generate component configuration
4. **Update CRD** - Add fields to CRD schema
5. **Update Handlers** - Add component to deployment flow
6. **Add Tests** - Unit and integration tests
7. **Update Documentation** - User and developer docs

---

## Quick Start: Adding a Component

Here's a minimal example of adding a new component:

### 1. Define Model

```python
# oculus_operator/models.py

class AlertmanagerConfig(ComponentConfig):
    """Alertmanager configuration."""
    
    replicas: int = Field(default=3, ge=1, le=5)
    version: str = Field(default="0.26.0")
```

### 2. Create Builder

```python
# oculus_operator/builders/alertmanager_builder.py

from .base import BaseComponentBuilder

class AlertmanagerBuilder(BaseComponentBuilder):
    def __init__(self, config: AlertmanagerConfig, namespace: str):
        self.config = config
        self.namespace = namespace
    
    def build_resources(self) -> Dict[str, Any]:
        return {
            'configmap': self.build_configmap(),
            'deployment': self.build_deployment(),
            'service': self.build_service(),
        }
```

### 3. Update CRD

```yaml
# helm/oculus-operator/templates/crd.yaml

alertmanager:
  type: object
  properties:
    enabled:
      type: boolean
      default: false
    replicas:
      type: integer
      minimum: 1
      maximum: 5
      default: 3
```

### 4. Update Handler

```python
# oculus_operator/oculus_handler.py

def deploy_platform(self, spec: OculusSpec):
    # ... existing components ...
    
    if spec.alertmanager and spec.alertmanager.enabled:
        builder = AlertmanagerBuilder(spec.alertmanager, self.namespace)
        resources = builder.build_resources()
        self.apply_resources(resources)
```

---

## Extension Best Practices

### Code Organization

1. **One component per builder file**
2. **Group related configs in subdirectories**
3. **Keep builders stateless**
4. **Use dependency injection**
5. **Follow existing patterns**

### Naming Conventions

```python
# Builder
class ComponentNameBuilder(BaseComponentBuilder)

# Config
class ComponentNameConfig(ComponentConfig)

# File names
component_name_builder.py
component_name_config.py
```

### Error Handling

```python
class MyBuilder(BaseComponentBuilder):
    def build_resources(self) -> Dict[str, Any]:
        try:
            return self._generate_resources()
        except Exception as e:
            logger.error(f"Failed to build resources: {e}")
            raise BuildError(f"Component build failed: {e}")
```

### Testing Strategy

1. **Unit Tests**: Test builders in isolation
2. **Integration Tests**: Test component deployment
3. **E2E Tests**: Test full platform with component

```python
def test_alertmanager_builder():
    config = AlertmanagerConfig(replicas=3)
    builder = AlertmanagerBuilder(config, "test-ns")
    resources = builder.build_resources()
    
    assert 'deployment' in resources
    assert resources['deployment']['spec']['replicas'] == 3
```

---

## Common Extension Patterns

### Pattern 1: Adding Storage Component

**Use Case**: Add Thanos, VictoriaMetrics, etc.

**Steps**:
1. Create config model with storage-specific fields
2. Create builder that generates StatefulSet (not Deployment)
3. Create config generator for storage configuration
4. Add PersistentVolumeClaim generation
5. Update storage section in CRD

### Pattern 2: Adding UI Component

**Use Case**: Add custom dashboard, admin UI

**Steps**:
1. Create config model with UI-specific fields
2. Create builder with Ingress support
3. Generate Deployment + Service + Ingress
4. Add authentication if needed
5. Configure datasource connections

### Pattern 3: Adding Sidecar

**Use Case**: Add log collector, metrics exporter

**Steps**:
1. Modify existing deployment builders
2. Add sidecar container to pod spec
3. Add shared volumes if needed
4. Configure sidecar in component config

### Pattern 4: Adding CRD

**Use Case**: Add new custom resource

**Steps**:
1. Define CRD YAML
2. Create Pydantic model
3. Create Kopf handler
4. Create builder for resources
5. Add to CRD templates

---

## Extension Examples

### Example 1: Simple Component

Add Prometheus Blackbox Exporter:

```python
class BlackboxConfig(ComponentConfig):
    replicas: int = 1
    version: str = "0.24.0"

class BlackboxBuilder(BaseComponentBuilder):
    def build_deployment(self):
        return {
            'apiVersion': 'apps/v1',
            'kind': 'Deployment',
            'metadata': {
                'name': 'blackbox-exporter',
                'namespace': self.namespace,
            },
            'spec': {
                'replicas': self.config.replicas,
                'template': {
                    'spec': {
                        'containers': [{
                            'name': 'blackbox',
                            'image': f'prom/blackbox-exporter:{self.config.version}',
                        }]
                    }
                }
            }
        }
```

### Example 2: Component with Custom Config

Add Alertmanager with custom configuration:

```python
def generate_alertmanager_config(receivers: List[str]) -> Dict:
    return {
        'global': {
            'resolve_timeout': '5m',
        },
        'route': {
            'receiver': 'default',
        },
        'receivers': [
            {'name': receiver} for receiver in receivers
        ]
    }
```

### Example 3: Component with Dependencies

Add component that depends on another:

```python
class AlertmanagerBuilder(BaseComponentBuilder):
    def __init__(self, config, namespace, mimir_endpoint):
        self.config = config
        self.namespace = namespace
        self.mimir_endpoint = mimir_endpoint  # Dependency
    
    def build_configmap(self):
        config = {
            'alertmanager': {
                'external_url': f'http://alertmanager.{self.namespace}',
            },
            'mimir_endpoint': self.mimir_endpoint,  # Use dependency
        }
        return self.generate_configmap(config)
```

---

## Testing Extensions

### Unit Testing

```python
import pytest
from oculus_operator.builders.alertmanager_builder import AlertmanagerBuilder
from oculus_operator.models import AlertmanagerConfig

def test_alertmanager_builder():
    config = AlertmanagerConfig(replicas=3, version="0.26.0")
    builder = AlertmanagerBuilder(config, "test-ns")
    
    resources = builder.build_resources()
    
    assert 'deployment' in resources
    assert 'service' in resources
    assert resources['deployment']['spec']['replicas'] == 3
```

### Integration Testing

```python
@pytest.mark.integration
async def test_alertmanager_deployment(k8s_client):
    spec = OculusSpec(
        namespace="test",
        alertmanager=AlertmanagerConfig(enabled=True, replicas=2)
    )
    
    handler = OculusDeploymentManager(spec)
    await handler.deploy_platform()
    
    # Verify deployment exists
    deployment = k8s_client.get_deployment("alertmanager", "test")
    assert deployment.spec.replicas == 2
```

---

## Debugging Extensions

### Enable Debug Logging

```python
import logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class MyBuilder(BaseComponentBuilder):
    def build_resources(self):
        logger.debug(f"Building resources for {self.config}")
        resources = self._generate()
        logger.debug(f"Generated: {resources.keys()}")
        return resources
```

### Dry-Run Mode

```python
def apply_resources(self, resources, dry_run=False):
    for name, resource in resources.items():
        if dry_run:
            print(f"Would create: {resource['kind']} {resource['metadata']['name']}")
        else:
            self.k8s_client.create(resource)
```

### Resource Inspection

```bash
# Check generated resources
kubectl get all -n test-namespace

# Describe resources
kubectl describe deployment alertmanager -n test-namespace

# Check logs
kubectl logs -n test-namespace deployment/alertmanager
```

---

## Contributing Extensions

### Contribution Process

1. **Discuss**: Open GitHub issue to discuss the extension
2. **Design**: Document design and API changes
3. **Implement**: Write code following project standards
4. **Test**: Add comprehensive tests
5. **Document**: Update user and developer documentation
6. **Submit**: Create pull request

### Code Review Checklist

- [ ] Follows existing code patterns
- [ ] Includes unit tests
- [ ] Includes integration tests
- [ ] Updates CRD if needed
- [ ] Updates API reference
- [ ] Updates user guide
- [ ] Adds component documentation
- [ ] No breaking changes to existing API

---

## Resources

### Extension Guides

- [Adding Components](adding-components.md) - Complete guide to adding new components
- [Custom Builders](custom-builders.md) - Creating custom resource builders
- [Custom Renderers](custom-renderers.md) - Implementing custom renderers

### Reference Documentation

- [Project Structure](../project-structure.md) - Code organization
- [CRD Specification](../crd-specification.md) - CRD schema details
- [API Reference](../../api-reference/index.md) - User-facing API

### External Resources

- [Kopf Documentation](https://kopf.readthedocs.io/) - Kubernetes operator framework
- [Pydantic Documentation](https://docs.pydantic.dev/) - Data validation
- [Kubernetes API](https://kubernetes.io/docs/reference/) - Kubernetes resources

---

## Next Steps

- [Add a New Component](adding-components.md) - Step-by-step guide
- [Create Custom Builder](custom-builders.md) - Builder implementation
- [Implement Custom Renderer](custom-renderers.md) - Renderer patterns

