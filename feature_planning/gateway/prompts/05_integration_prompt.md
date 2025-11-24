# Agent Prompt: Integrate Gateway into Operator

## Objective

Integrate the gateway component into the Oculus operator by updating the orchestration layer, image manager, and handler to support gateway deployment alongside other components.

## Context

The gateway builder and templates are now complete. The final step is to integrate the gateway into the operator's main flow so it gets deployed automatically when an OculusPlatform resource is created or updated.

## Current State

- Gateway builder: `operator/src/oculus_operator/builders/gateway_builder.py`
- Component orchestrator: `operator/src/oculus_operator/builders/component_builder.py`
- Image manager: `operator/src/oculus_operator/image_manager.py`
- Oculus handler: `operator/src/oculus_operator/oculus_handler.py`
- Base builder: `operator/src/oculus_operator/builders/base.py`

## Task

Integrate gateway component into the operator's deployment flow.

## Requirements

### 1. Update Image Manager

File: `operator/src/oculus_operator/image_manager.py`

Add gateway image configuration:

```python
IMAGE_REPOS = {
    # ... existing repos ...
    'gateway': 'traefik',  # or 'traefik/traefik' if using Docker Hub directly
}

DEFAULT_VERSIONS = {
    # ... existing versions ...
    'gateway': '3.0',  # or 'v3.0'
}
```

Update `_get_component_config` method:
```python
@classmethod
def _get_component_config(cls, component: str, spec: OculusSpec):
    """Get component config from spec."""
    # ... existing conditions ...
    elif component == 'gateway':
        return spec.gateway
    return None
```

Update `get_all_images` method:
```python
@classmethod
def get_all_images(cls, spec: OculusSpec) -> Dict[str, str]:
    """Get all component images from spec."""
    images = {}
    
    # ... existing components ...
    
    if spec.gateway and spec.gateway.enabled:
        images['gateway'] = cls.get_image('gateway', spec)
    
    return images
```

### 2. Update Component Builder Orchestrator

File: `operator/src/oculus_operator/builders/component_builder.py`

Import gateway builder:
```python
from oculus_operator.builders.gateway_builder import GatewayBuilder
```

Add to builders dict:
```python
def __init__(self):
    """Initialize the component builder orchestrator."""
    self.logger = logging.getLogger(self.__class__.__name__)
    self.builders = {
        'mimir': MimirBuilder(),
        'loki': LokiBuilder(),
        'tempo': TempoBuilder(),
        'grafana': GrafanaBuilder(),
        'consul': ConsulBuilder(),
        'minio': MinIOBuilder(),
        'gateway': GatewayBuilder(),  # Add gateway
    }
```

Update `build_all` method to include gateway in deployment order:
```python
def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
    """
    Build all resources for all enabled components.
    
    Deployment order:
    1. Consul (if needed)
    2. MinIO (if enabled)
    3. Mimir, Loki, Tempo (observability components)
    4. Grafana (visualization)
    5. Gateway (entrypoint) - LAST
    """
    all_resources = []

    # ... existing component building ...

    # Build Gateway last (after all backend components)
    if 'gateway' in self.builders:
        try:
            gateway_resources = self.builders['gateway'].build_all(namespace, spec)
            all_resources.extend(gateway_resources)
            self.logger.info(f"Built {len(gateway_resources)} Gateway resources")
        except Exception as e:
            self.logger.error(f"Error building Gateway resources: {e}", exc_info=True)

    self.logger.info(f"Total resources built: {len(all_resources)}")
    return all_resources
```

### 3. Update Base Component Builder

File: `operator/src/oculus_operator/builders/base.py`

Update `_get_component_config` method to include gateway:
```python
def _get_component_config(self, spec: OculusSpec):
    """Get component config from spec."""
    if self.component_name == 'mimir':
        return spec.mimir
    elif self.component_name == 'loki':
        return spec.loki
    elif self.component_name == 'tempo':
        return spec.tempo
    elif self.component_name == 'grafana':
        return spec.grafana
    elif self.component_name == 'consul':
        return spec.minio if spec.minio else None
    elif self.component_name == 'minio':
        return spec.minio
    elif self.component_name == 'gateway':
        return spec.gateway
    return None
```

### 4. Update Oculus Handler (Optional Enhancement)

File: `operator/src/oculus_operator/oculus_handler.py`

Add gateway to component status tracking in `deploy_platform` method:

```python
def deploy_platform(self, namespace: str, spec: OculusSpec) -> OculusStatus:
    """Deploy complete Oculus platform."""
    status = OculusStatus(phase="Deploying")
    
    try:
        # ... existing deployment logic ...
        
        # Track gateway status
        if spec.gateway and spec.gateway.enabled:
            status.components['gateway'] = 'Deployed'
        
        # ... rest of deployment logic ...
        
    except Exception as e:
        # ... error handling ...
        if spec.gateway and spec.gateway.enabled:
            status.components['gateway'] = f'Error: {str(e)}'
```

### 5. Update HPA Manager (If Used)

File: `operator/src/oculus_operator/hpa_manager.py`

Ensure gateway is included in HPA management:

```python
def create_or_update_hpa(self, namespace: str, spec: OculusSpec, component: str) -> bool:
    """Create or update HPA for component."""
    # ... existing logic ...
    
    # Get component config
    if component == 'gateway':
        component_config = spec.gateway
    # ... other components ...
```

### 6. Update __init__.py Files

Ensure gateway builder and templates can be imported:

`operator/src/oculus_operator/builders/__init__.py`:
```python
from .gateway_builder import GatewayBuilder

__all__ = [
    # ... existing exports ...
    'GatewayBuilder',
]
```

`operator/src/oculus_operator/templates/__init__.py`:
```python
from .gateway_config import TraefikStaticConfigTemplate, TraefikDynamicConfigTemplate

__all__ = [
    # ... existing exports ...
    'TraefikStaticConfigTemplate',
    'TraefikDynamicConfigTemplate',
]
```

## Implementation Steps

### Step 1: Update ImageManager

1. Open `operator/src/oculus_operator/image_manager.py`
2. Add 'gateway': 'traefik' to IMAGE_REPOS
3. Add 'gateway': '3.0' to DEFAULT_VERSIONS
4. Update _get_component_config method
5. Update get_all_images method

### Step 2: Update ComponentBuilder

1. Open `operator/src/oculus_operator/builders/component_builder.py`
2. Add import for GatewayBuilder
3. Add gateway to builders dict in __init__
4. Add gateway building in build_all method (at the end)
5. Update docstring to mention gateway

### Step 3: Update BaseComponentBuilder

1. Open `operator/src/oculus_operator/builders/base.py`
2. Add gateway case in _get_component_config method

### Step 4: Update Handler (Optional)

1. Open `operator/src/oculus_operator/oculus_handler.py`
2. Add gateway status tracking in deploy_platform
3. Add gateway component checking

### Step 5: Update __init__ Files

1. Update `builders/__init__.py`
2. Update `templates/__init__.py`

### Step 6: Test Integration

Create integration test script:

```python
# test_gateway_integration.py
from oculus_operator.models import OculusSpec
from oculus_operator.builders.component_builder import ComponentBuilder

# Test 1: Gateway enabled (default)
spec = OculusSpec(
    namespace='test',
    storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
)

builder = ComponentBuilder()
resources = builder.build_all('test', spec)

gateway_resources = [r for r in resources if 'gateway' in r.metadata.name.lower()]
print(f"✓ Gateway enabled: Generated {len(gateway_resources)} gateway resources")

# Test 2: Gateway disabled
spec_no_gateway = OculusSpec(
    namespace='test',
    storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
    gateway={'enabled': False}
)

resources_no_gateway = builder.build_all('test', spec_no_gateway)
gateway_resources_2 = [r for r in resources_no_gateway if 'gateway' in r.metadata.name.lower()]
print(f"✓ Gateway disabled: Generated {len(gateway_resources_2)} gateway resources (should be 0)")

# Test 3: Image manager
from oculus_operator.image_manager import ImageManager

gateway_image = ImageManager.get_image('gateway', spec)
print(f"✓ Gateway image: {gateway_image}")

gateway_version = ImageManager.get_version('gateway', spec)
print(f"✓ Gateway version: {gateway_version}")

# Test 4: Check build order
print("\n✓ Component build order:")
for i, r in enumerate(resources):
    component = r.metadata.labels.get('component', 'unknown')
    print(f"  {i+1}. {r.kind}: {r.metadata.name} (component: {component})")
```

## Validation Checklist

- [ ] ImageManager includes gateway image config
- [ ] ComponentBuilder imports GatewayBuilder
- [ ] Gateway added to builders dict
- [ ] Gateway built in correct order (last)
- [ ] BaseComponentBuilder recognizes gateway
- [ ] __init__.py files updated
- [ ] Integration test script runs successfully
- [ ] Gateway resources generated when enabled
- [ ] No gateway resources when disabled
- [ ] Build order is correct (gateway last)
- [ ] No import errors
- [ ] No runtime errors

## Testing Commands

```bash
# Test imports
cd operator/src
python3 -c "from oculus_operator.builders.component_builder import ComponentBuilder; b = ComponentBuilder(); print('✓ Import OK')"

# Test gateway in builders
python3 -c "from oculus_operator.builders.component_builder import ComponentBuilder; b = ComponentBuilder(); print('✓ Gateway builder loaded' if 'gateway' in b.builders else '✗ Gateway not found')"

# Test image manager
python3 -c "from oculus_operator.image_manager import ImageManager; from oculus_operator.models import OculusSpec; spec = OculusSpec(storage={'s3': {'endpoint': 'http://test:9000', 'bucketName': 'test'}}); print(ImageManager.get_image('gateway', spec))"

# Run full integration test
cd operator/src
python3 test_gateway_integration.py

# Test with real operator (if environment available)
cd operator
python3 -m oculus_operator.main
```

## Common Issues and Solutions

### Issue: Import error for GatewayBuilder
**Solution**: Check gateway_builder.py exists and is in correct location

### Issue: Gateway not in build order
**Solution**: Verify gateway code in build_all() is not commented out

### Issue: Wrong image being used
**Solution**: Check IMAGE_REPOS uses correct registry path

### Issue: Gateway deployed before backends
**Solution**: Ensure gateway is built after mimir/loki/tempo in build_all()

### Issue: Circular import
**Solution**: Check import order in __init__.py files

## Expected Output

Integration test output:
```
✓ Gateway enabled: Generated 9 gateway resources
✓ Gateway disabled: Generated 0 gateway resources
✓ Gateway image: traefik:3.0
✓ Gateway version: 3.0

✓ Component build order:
  1. ServiceAccount: consul (component: consul)
  2. Service: consul (component: consul)
  ...
  45. ServiceAccount: oculus-gateway (component: gateway)
  46. Role: oculus-gateway (component: gateway)
  47. RoleBinding: oculus-gateway (component: gateway)
  48. ConfigMap: oculus-gateway-static-config (component: gateway)
  49. ConfigMap: oculus-gateway-dynamic-config (component: gateway)
  50. Deployment: oculus-gateway (component: gateway)
  51. Service: oculus-gateway (component: gateway)
  52. Service: oculus-gateway-metrics (component: gateway)
  53. Ingress: oculus-gateway (component: gateway)
```

## Deployment Order Verification

The correct deployment order should be:
1. Consul (needed for service discovery)
2. MinIO (if enabled, for object storage)
3. Mimir, Loki, Tempo (observability backends)
4. Grafana (visualization)
5. **Gateway (last, as entrypoint to backends)**

This order ensures all backend services are ready before gateway starts routing traffic.

## Next Steps

After completing this task:
1. Deploy to test cluster
2. Verify all resources created
3. Test routing through gateway
4. Proceed to next prompt: `06_tests_prompt.md`

## References

- Component builder: `operator/src/oculus_operator/builders/component_builder.py`
- Image manager: `operator/src/oculus_operator/image_manager.py`
- Handler: `operator/src/oculus_operator/oculus_handler.py`
- Integration architecture: `feature_planning/gateway/ARCHITECTURE.md`

