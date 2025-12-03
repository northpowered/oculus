# Agent Prompt: Integrate Self-Monitoring with Operator

## Objective

Integrate the AlloyBuilder with the main operator workflow so self-monitoring resources are deployed as part of the OculusPlatform.

## Context

The Oculus operator uses a ComponentBuilder orchestrator to coordinate building all component resources. You need to integrate the new AlloyBuilder into this workflow, ensuring proper deployment order (after gateway).

## Current State

- AlloyBuilder: `operator/oculus_operator/builders/alloy_builder.py` (created in previous step)
- Operator handler: `operator/oculus_operator/handlers/`
- Image management: `operator/oculus_operator/image_manager.py` (if exists)
- Main deployment logic in operator handlers

## Task

Integrate self-monitoring into the operator deployment workflow.

## Requirements

### 1. Update Image Manager (if exists)

**File**: `operator/oculus_operator/image_manager.py`

Add Alloy image configuration:

```python
# Add to IMAGES dict
IMAGES = {
    # ... existing images ...
    "alloy": "grafana/alloy",
}

# Add to VERSIONS dict
VERSIONS = {
    # ... existing versions ...
    "alloy": "1.4.0",
}
```

### 2. Update Component Builder / Orchestrator

Locate the main component builder or orchestrator class (likely in `operator/oculus_operator/component_builder.py` or similar).

Add AlloyBuilder to the component list:

```python
from oculus_operator.builders.alloy_builder import AlloyBuilder

class ComponentBuilder:
    def __init__(self):
        self.builders = {
            # ... existing builders ...
            "alloy": AlloyBuilder(),
        }

    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        resources = []
        
        # Build in order of dependencies:
        # 1. Storage (MinIO)
        # 2. Service discovery (Consul)
        # 3. Backends (Mimir, Loki, Tempo)
        # 4. Gateway
        # 5. Frontend (Grafana)
        # 6. Self-monitoring (Alloy) - LAST
        
        # ... existing component builds ...
        
        # Self-monitoring (last, depends on gateway)
        if spec.self_monitoring and spec.self_monitoring.enabled:
            logger.info("Building self-monitoring resources")
            resources.extend(
                self.builders["alloy"].build_all(namespace, spec)
            )
        
        return resources
```

### 3. Update Deployment Order

Ensure self-monitoring is deployed after:
1. Gateway (required for data transmission)
2. Mimir (metrics backend)
3. Loki (logs backend)

This is typically handled by the order in `build_all()`.

### 4. Update Status Reporting

If the operator tracks component status, add self-monitoring:

```python
def update_status(self, name: str, namespace: str, spec: OculusSpec):
    status = {
        "phase": "Running",
        "components": {
            # ... existing components ...
            "selfMonitoring": self._get_component_status("self-monitoring", namespace),
        }
    }
    return status

def _get_component_status(self, component: str, namespace: str) -> str:
    # Check deployment status
    try:
        deployment = self.k8s.get_deployment(
            name=f"oculus-{component}",
            namespace=namespace
        )
        if deployment.status.ready_replicas == deployment.spec.replicas:
            return "Running"
        return "Pending"
    except Exception:
        return "NotDeployed"
```

### 5. Update Cleanup Logic

If the operator handles resource cleanup, add self-monitoring:

```python
SELF_MONITORING_RESOURCES = [
    ("ServiceAccount", "oculus-self-monitoring"),
    ("Role", "oculus-self-monitoring"),
    ("RoleBinding", "oculus-self-monitoring"),
    ("ConfigMap", "oculus-self-monitoring-config"),
    ("Deployment", "oculus-self-monitoring"),
    ("Service", "oculus-self-monitoring"),
]

def cleanup_self_monitoring(self, namespace: str):
    """Remove all self-monitoring resources."""
    for kind, name in self.SELF_MONITORING_RESOURCES:
        try:
            self._delete_resource(kind, name, namespace)
            logger.info(f"Deleted {kind}/{name}")
        except Exception as e:
            logger.warning(f"Failed to delete {kind}/{name}: {e}")
```

### 6. Handle Configuration Changes

Implement logic to handle self-monitoring configuration updates:

```python
def handle_self_monitoring_update(
    self, 
    namespace: str, 
    old_spec: OculusSpec, 
    new_spec: OculusSpec
):
    """Handle self-monitoring configuration changes."""
    old_sm = old_spec.self_monitoring
    new_sm = new_spec.self_monitoring
    
    # Case 1: Newly enabled
    if (not old_sm or not old_sm.enabled) and (new_sm and new_sm.enabled):
        logger.info("Self-monitoring enabled, deploying resources")
        resources = self.builders["alloy"].build_all(namespace, new_spec)
        for resource in resources:
            self._apply_resource(resource)
        return
    
    # Case 2: Disabled
    if (old_sm and old_sm.enabled) and (not new_sm or not new_sm.enabled):
        logger.info("Self-monitoring disabled, removing resources")
        self.cleanup_self_monitoring(namespace)
        return
    
    # Case 3: Configuration changed (tenant, interval, etc.)
    if new_sm and new_sm.enabled:
        if self._config_changed(old_sm, new_sm):
            logger.info("Self-monitoring configuration changed, updating")
            resources = self.builders["alloy"].build_all(namespace, new_spec)
            for resource in resources:
                self._apply_resource(resource)

def _config_changed(self, old: SelfMonitoringConfig, new: SelfMonitoringConfig) -> bool:
    """Check if relevant configuration changed."""
    if old is None:
        return True
    return (
        old.tenant != new.tenant or
        old.log_level != new.log_level or
        old.scrape_interval != new.scrape_interval or
        old.version != new.version or
        (old.metrics and new.metrics and old.metrics.enabled != new.metrics.enabled) or
        (old.logs and new.logs and old.logs.enabled != new.logs.enabled)
    )
```

### 7. Update Main Handler

In the main OculusPlatform handler (e.g., `oculus_handler.py`):

```python
@kopf.on.create('oculus.io', 'v1', 'oculusplatforms')
@kopf.on.update('oculus.io', 'v1', 'oculusplatforms')
async def handle_oculus_platform(spec, meta, status, **kwargs):
    namespace = spec.get('namespace', meta['namespace'])
    
    # Parse spec
    oculus_spec = OculusSpec.model_validate(spec)
    
    # Build all components including self-monitoring
    builder = ComponentBuilder()
    resources = builder.build_all(namespace, oculus_spec)
    
    # Apply resources
    for resource in resources:
        await apply_resource(resource)
    
    # Update status
    return {
        "phase": "Running",
        "components": get_component_statuses(namespace),
        "message": f"Deployed {len(resources)} resources"
    }
```

### 8. Add Pod Labels to Other Components

Ensure all Oculus components have the required labels for discovery:

```python
def get_standard_labels(component_name: str) -> Dict[str, str]:
    return {
        "app.kubernetes.io/name": component_name,
        "app.kubernetes.io/component": component_name,
        "app.kubernetes.io/part-of": "oculus",
        "app.kubernetes.io/managed-by": "oculus-operator",
    }

def get_prometheus_annotations(port: int, path: str = "/metrics") -> Dict[str, str]:
    return {
        "prometheus.io/scrape": "true",
        "prometheus.io/port": str(port),
        "prometheus.io/path": path,
    }
```

Update each existing builder to use these labels and annotations.

## Implementation Steps

1. **Locate integration points**
   - Find ComponentBuilder or equivalent
   - Find main handler (kopf handler)
   - Find cleanup logic

2. **Update builders order**
   - Ensure Alloy is built after gateway
   
3. **Add status tracking**
   - Include selfMonitoring in status

4. **Test integration**
   ```bash
   # Apply a test CRD
   kubectl apply -f examples/crd/self-monitoring-basic.yaml
   
   # Check resources created
   kubectl get all -n oculus -l app.kubernetes.io/component=alloy
   
   # Check pod is running
   kubectl get pods -n oculus -l app.kubernetes.io/name=self-monitoring
   ```

## Validation Checklist

- [ ] AlloyBuilder imported in component builder
- [ ] Alloy resources built after gateway
- [ ] Self-monitoring in status reporting
- [ ] Cleanup handles self-monitoring resources
- [ ] Configuration changes trigger updates
- [ ] Enable/disable works correctly
- [ ] Other components have discovery labels
- [ ] Other components have prometheus annotations

## Test Cases

### Test 1: Full Deployment

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-integration
spec:
  namespace: oculus-test
  storage:
    s3:
      endpoint: minio.oculus-test.svc:9000
  gateway:
    enabled: true
  selfMonitoring:
    enabled: true
```

Expected: All resources created including self-monitoring.

### Test 2: Disable Self-Monitoring

```yaml
# Update CRD
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-integration
spec:
  # ...
  selfMonitoring:
    enabled: false
```

Expected: Self-monitoring resources removed.

### Test 3: Change Configuration

```yaml
# Update CRD
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-integration
spec:
  # ...
  selfMonitoring:
    enabled: true
    tenant: "new-tenant"
    scrapeInterval: "15s"
```

Expected: ConfigMap updated, deployment restarted.

## Common Issues and Solutions

### Issue: Self-monitoring deployed before gateway
**Solution**: Ensure build order puts alloy after gateway

### Issue: Targets not discovered
**Solution**: Verify other components have prometheus annotations

### Issue: Remote write fails
**Solution**: Check gateway is running and accessible

### Issue: Old resources not cleaned up
**Solution**: Verify cleanup logic handles all resource types

## Next Steps

After completing this task:
1. Test full deployment flow
2. Verify metrics/logs collection works
3. Proceed to next prompt: `06_tests_prompt.md`

## References

- Kopf framework: https://kopf.readthedocs.io/
- Operator pattern: `operator/oculus_operator/handlers/`
- Existing builders: `operator/oculus_operator/builders/`

