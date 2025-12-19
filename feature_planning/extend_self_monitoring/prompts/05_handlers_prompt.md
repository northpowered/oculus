# Prompt 05: Update Handlers to Propagate Cluster Name

## Objective

Update the Kopf handlers and deployment manager to extract and propagate the cluster name from the OculusPlatform CRD.

## Context

The cluster name is available in the OculusPlatform CRD's `metadata.name` field. The Kopf handler receives this as the `name` parameter. We need to pass it through to the component builders.

## Files to Modify

- `operator/oculus_operator/handlers.py`
- `operator/oculus_operator/oculus_handler.py`

## Data Flow

```
OculusPlatform CRD (metadata.name: "oculus-local")
       │
       ▼
handlers.py: oculus_platform_handler(name="oculus-local", ...)
       │
       ▼
oculus_handler.py: deploy_all_resources(..., cluster_name="oculus-local")
       │
       ▼
component_builder.py: build_all(..., cluster_name="oculus-local")
       │
       ▼
All component builders receive cluster_name
```

## Requirements

### oculus_handler.py

1. Update `deploy_all_resources()` signature:
   ```python
   def deploy_all_resources(self, namespace: str, spec: OculusSpec, cluster_name: str = None) -> bool:
   ```

2. Log cluster name during deployment:
   ```python
   if cluster_name:
       logger.info(f"   Cluster name: {cluster_name}")
   ```

3. Pass to ComponentBuilder:
   ```python
   resources = self._component_builder.build_all(namespace, spec, cluster_name)
   ```

### handlers.py

1. In `oculus_platform_handler()`, pass `name` as cluster_name:
   ```python
   # Deploy resources using dynamic generation
   if oculus_spec.use_dynamic_generation:
       logger.info("🔄 Step 3: Using dynamic manifest generation")
       logger.info(f"   Cluster name: {name}")
       # Pass 'name' (from CRD metadata.name) as cluster_name
       if not oculus_manager.deploy_all_resources(
           oculus_spec.namespace, oculus_spec, cluster_name=name
       ):
           # ... error handling
   ```

## Why Use metadata.name?

The `metadata.name` field is:
- Required in Kubernetes objects
- Unique within the namespace where the CRD is deployed
- Meaningful to users (they choose it)
- Example: `oculus-local`, `oculus-prod`, `oculus-staging`

## Testing

1. Create OculusPlatform with `metadata.name: test-cluster`
2. Deploy and verify pods have `oculus.io/cluster: test-cluster` label
3. Verify Alloy config includes cluster name in header and static labels

