# Prompt 03: Update Component Builder Orchestrator

## Objective

Update the `ComponentBuilder` class to accept and propagate `cluster_name` to all individual builders.

## Context

The `ComponentBuilder` class orchestrates all component builders. It needs to pass the `cluster_name` to each builder so the Oculus labels are correctly generated.

## File to Modify

- `operator/oculus_operator/builders/component_builder.py`

## Requirements

1. Add `Optional` to typing imports

2. Update `build_all()` method:
   - Add `cluster_name: Optional[str] = None` parameter
   - Log cluster name during startup
   - Pass `cluster_name` to all builder `.build_all()` calls

3. Update `build_component()` method:
   - Add `cluster_name: Optional[str] = None` parameter  
   - Pass `cluster_name` to the individual builder

## Code Changes

### Import
```python
from typing import List, Any, Optional
```

### build_all method
```python
def build_all(self, namespace: str, spec: OculusSpec, cluster_name: Optional[str] = None) -> List[Any]:
    """
    Build all resources for all enabled components.

    Args:
        namespace: Kubernetes namespace
        spec: OculusSpec with platform configuration
        cluster_name: Optional cluster name from OculusPlatform CRD metadata.name
    """
    # ... existing code ...
    
    if cluster_name:
        self.logger.info(f"   Cluster name: {cluster_name}")
    
    # Update all builder calls:
    consul_resources = self.builders['consul'].build_all(namespace, spec, cluster_name)
    minio_resources = self.builders['minio'].build_all(namespace, spec, cluster_name)
    # ... etc for all builders
```

### build_component method
```python
def build_component(self, component_name: str, namespace: str, spec: OculusSpec, cluster_name: Optional[str] = None) -> List[Any]:
    # ...
    resources = builder.build_all(namespace, spec, cluster_name)
```

## Testing

1. Call `ComponentBuilder().build_all(namespace, spec, "test-cluster")`
2. Verify all generated resources have `oculus.io/cluster: test-cluster` label

