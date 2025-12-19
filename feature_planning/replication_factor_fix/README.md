# Replication Factor Fix - README

## Overview

This feature implements dynamic replication factor configuration for Loki and Mimir components, replacing hardcoded `replication_factor=1` values with values derived from the CRD's replica count.

## Problem

Previously, all Loki and Mimir microservices were configured with `replication_factor=1` regardless of the actual number of replicas deployed. This caused:

- **No data redundancy**: With RF=1, data loss occurs if any single instance fails
- **Incorrect ring behavior**: Ring expects RF to match actual replication
- **High availability issues**: Cannot tolerate failures even with multiple replicas

## Solution

Replication factor is now dynamically set based on the `replicas` field in the OculusPlatform CRD:

```yaml
spec:
  loki:
    replicas: 3  # → replication_factor: 3
  mimir:
    replicas: 5  # → replication_factor: 5
```

## Implementation Summary

### Files Modified: 13 total

#### Configuration Models (9 files)
- `operator/oculus_operator/configs/loki/distributor.py`
- `operator/oculus_operator/configs/loki/ingester.py`
- `operator/oculus_operator/configs/loki/querier.py`
- `operator/oculus_operator/configs/loki/query_frontend.py`
- `operator/oculus_operator/configs/loki/compactor.py`
- `operator/oculus_operator/configs/mimir/ingester.py`
- `operator/oculus_operator/configs/mimir/distributor.py`
- `operator/oculus_operator/configs/mimir/querier.py`
- `operator/oculus_operator/configs/mimir/common.py`

#### Renderers (3 files)
- `operator/oculus_operator/renderers/base.py`
- `operator/oculus_operator/renderers/loki_renderer.py`
- `operator/oculus_operator/renderers/mimir_renderer.py`

#### Tests (1 file)
- `operator/tests/test_configs/test_mimir_configs.py`

## Changes Made

### 1. Configuration Models

Added `replicas: int = 3` parameter to all `from_oculus_spec()` methods:

```python
@classmethod
def from_oculus_spec(
    cls,
    namespace: str,
    # ... other params ...
    replicas: int = 3,  # NEW
) -> "ConfigFullConfig":
    return cls(
        # ...
        replication_factor=replicas,  # Changed from hardcoded 1
    )
```

### 2. Base Renderer

Added helper method to extract replica count from CRD spec:

```python
def get_component_replicas(self, component: str) -> int:
    """Get replica count for a component."""
    component_map = {
        'loki': self.spec.loki,
        'mimir': self.spec.mimir,
        'tempo': self.spec.tempo,
    }
    config = component_map.get(component)
    if config and hasattr(config, 'replicas'):
        return config.replicas
    return 3  # Default
```

### 3. Component Renderers

Updated all render methods to pass replicas parameter:

```python
def _render_distributor(self) -> str:
    config = LokiDistributorFullConfig.from_oculus_spec(
        namespace=self.namespace,
        # ... other params ...
        replicas=self.get_component_replicas("loki"),  # NEW
    )
    return config.to_yaml()
```

### 4. Tests

Updated test assertions to expect default RF=3 instead of RF=1.

## Usage

### Default Behavior (replicas=3)

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-test
spec:
  namespace: oculus-test
  loki:
    enabled: true
    # replicas: 3 is default
  mimir:
    enabled: true
    # replicas: 3 is default
```

Result: `replication_factor: 3` in all configs

### Development (replicas=1)

```yaml
spec:
  loki:
    enabled: true
    replicas: 1  # Single instance
  mimir:
    enabled: true
    replicas: 1
```

Result: `replication_factor: 1` in all configs

### Production HA (replicas=5)

```yaml
spec:
  loki:
    enabled: true
    replicas: 5  # High availability
  mimir:
    enabled: true
    replicas: 5
```

Result: `replication_factor: 5` in all configs

## Verification

### Check Generated Configs

```bash
# Apply CRD
kubectl apply -f examples/tests/oculus-platform.yaml

# Check Loki replication factor
kubectl get configmap -n oculus-test loki-ingester-config -o yaml | grep replication_factor

# Check Mimir replication factor
kubectl get configmap -n oculus-test mimir-ingester-config -o yaml | grep replication_factor
```

### Verify Ring Membership

```bash
# Check Loki ring
kubectl exec -n oculus-test loki-ingester-0 -- \
  wget -q -O- http://localhost:3100/ring

# Check Mimir ring
kubectl exec -n oculus-test mimir-ingester-0 -- \
  wget -q -O- http://localhost:8080/ingester/ring
```

Expected: Number of instances in ring should match replica count.

## Testing

Run unit tests:

```bash
# All config tests
pytest operator/tests/test_configs/ -v

# Specific components
pytest operator/tests/test_configs/test_loki_configs.py -v
pytest operator/tests/test_configs/test_mimir_configs.py -v
```

Run integration tests:

```bash
# Deploy with different replica counts
kubectl apply -f examples/tests/oculus-platform.yaml

# Verify configs
./scripts/verify-replication-factor.sh
```

## Migration Guide

### For Existing Deployments

1. **Update operator**: Deploy new operator version
2. **Update CRD**: Apply updated OculusPlatform CRD
3. **Set replicas**: Explicitly set `replicas` field if different from 3
4. **Rolling update**: Pods will restart with new configuration

### Backward Compatibility

- **Default value**: Default RF=3 matches previous production recommendations
- **Single replica**: Setting `replicas: 1` maintains dev/test behavior
- **No data loss**: RF changes don't affect existing data

## Important Considerations

### Replication Factor vs Replicas

- **RF ≤ Replicas**: Replication factor should not exceed replica count
- **Current implementation**: RF = Replicas (1:1 mapping)
- **Future enhancement**: Consider RF = min(Replicas, 3) or configurable RF multiplier

### Ring Resharding

Changing replication factor on an existing deployment:
- Triggers ring resharding
- May cause temporary performance impact
- Data remains available during transition

### Production Recommendations

- **Minimum RF**: Use RF ≥ 3 for production
- **Odd numbers**: Prefer odd replica counts (3, 5, 7) for quorum
- **Resource planning**: RF affects storage and network requirements

## Troubleshooting

### Issue: Configs still show RF=1

**Cause**: Operator hasn't reconciled after update

**Solution**:
```bash
# Force reconciliation
kubectl delete pod -n oculus-operator -l app=oculus-operator
```

### Issue: Ring shows wrong member count

**Cause**: Pods haven't restarted with new config

**Solution**:
```bash
# Rolling restart
kubectl rollout restart statefulset/loki-ingester -n oculus-test
kubectl rollout restart statefulset/mimir-ingester -n oculus-test
```

### Issue: Data not replicating

**Cause**: RF changed but ring not updated

**Solution**:
```bash
# Check ring status
kubectl exec -n oculus-test loki-ingester-0 -- wget -q -O- http://localhost:3100/ring

# Verify all pods are healthy
kubectl get pods -n oculus-test -l component=loki
```

## Related Documentation

- [CRD Specification](../../operator/docs/docs/developer-guide/crd-specification.md)
- [Loki Configuration](../../operator/docs/docs/components/loki.md)
- [Mimir Configuration](../../operator/docs/docs/components/mimir.md)
- [Troubleshooting Guide](../../operator/docs/docs/troubleshooting.md)

## Agent Prompts

Detailed implementation prompts for AI agents:
1. [Context](prompts/01_context.md) - Overview and problem statement
2. [Loki Changes](prompts/02_changes_loki.md) - Loki config updates
3. [Mimir Changes](prompts/03_changes_mimir.md) - Mimir config updates
4. [Renderer Updates](prompts/04_renderer_updates.md) - Renderer modifications
5. [Testing](prompts/05_testing.md) - Validation and testing procedures

