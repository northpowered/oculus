# Extended Self-Monitoring Implementation Plan

## Summary

This document describes the implementation of extended self-monitoring capabilities through comprehensive labeling of all Oculus platform components.

## Implementation Phases

### Phase 1: Core Label Infrastructure

**Status**: Completed

**File**: `operator/oculus_operator/builders/base.py`

**Changes**:
1. Added `COMPONENT_ROLES` dictionary mapping component names to roles
2. Added `ROLE` class attribute for subclass override
3. Added `_cluster_name` property with getter/setter
4. Added `role` property that returns the component's role
5. Updated `build_all` signature to accept `cluster_name: Optional[str] = None`
6. Created `get_oculus_labels()` method returning `oculus.io/*` labels
7. Updated `get_base_labels()` to include both k8s and Oculus labels
8. Updated `get_selector_labels()` to use minimal stable labels

### Phase 2: Component Builder Updates

**Status**: Completed

**Files**:
- `operator/oculus_operator/builders/mimir_builder.py` - ROLE = "metrics"
- `operator/oculus_operator/builders/loki_builder.py` - ROLE = "logs"
- `operator/oculus_operator/builders/tempo_builder.py` - ROLE = "traces"
- `operator/oculus_operator/builders/grafana_builder.py` - ROLE = "visualization"
- `operator/oculus_operator/builders/gateway_builder.py` - ROLE = "gateway"
- `operator/oculus_operator/builders/consul_builder.py` - ROLE = "service-mesh"
- `operator/oculus_operator/builders/minio_builder.py` - ROLE = "storage"
- `operator/oculus_operator/builders/alloy_builder.py` - ROLE = "agent"

**Changes per builder**:
1. Added `ROLE` class constant
2. Updated `build_all()` signature to accept `cluster_name` parameter
3. Set `self.cluster_name = cluster_name` at the start of `build_all()`

### Phase 3: Component Builder Orchestrator

**Status**: Completed

**File**: `operator/oculus_operator/builders/component_builder.py`

**Changes**:
1. Updated `build_all()` to accept `cluster_name: Optional[str] = None`
2. Updated all builder calls to pass `cluster_name`
3. Updated `build_component()` to accept and pass `cluster_name`
4. Added logging of cluster name during resource generation

### Phase 4: Alloy Configuration Enhancement

**Status**: Completed

**Files**:
- `operator/oculus_operator/configs/alloy/river_config.py`
- `operator/oculus_operator/renderers/alloy_renderer.py`

**Changes**:

`river_config.py`:
1. Added `cluster_name` parameter to `__init__`
2. Updated header to include cluster name
3. Enhanced `_render_relabel()` with new oculus.io/* label rules:
   - `oculus_cluster` from `oculus.io/cluster`
   - `oculus_role` from `oculus.io/role`
   - `oculus_component` from `oculus.io/component`
   - `oculus_microservice` from `oculus.io/microservice`
4. Updated `_render_logs_source()` to include cluster name in static labels

`alloy_renderer.py`:
1. Added `cluster_name` parameter to `__init__`
2. Pass `cluster_name` to `AlloyRiverConfig`

### Phase 5: Handler Updates

**Status**: Completed

**Files**:
- `operator/oculus_operator/handlers.py`
- `operator/oculus_operator/oculus_handler.py`

**Changes**:

`handlers.py`:
1. Pass `name` (CRD metadata.name) as `cluster_name` to `deploy_all_resources()`

`oculus_handler.py`:
1. Added `cluster_name` parameter to `deploy_all_resources()`
2. Pass `cluster_name` to `ComponentBuilder.build_all()`

### Phase 6: Documentation

**Status**: Completed

**Directory**: `feature_planning/extend_self_monitoring/`

**Files Created**:
- `README.md` - Overview and architecture
- `IMPLEMENTATION_PLAN.md` - This document
- `prompts/` - Agent prompts for each phase

## Testing Verification

To verify the implementation:

1. **Deploy an OculusPlatform**:
```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-local  # This becomes oculus.io/cluster label
spec:
  namespace: oculus-01
  # ... rest of spec
```

2. **Check Pod Labels**:
```bash
kubectl get pods -n oculus-01 --show-labels | grep oculus.io
```

Expected labels on pods:
```
oculus.io/cluster=oculus-local
oculus.io/role=metrics
oculus.io/component=mimir
oculus.io/microservice=distributor
```

3. **Query Alloy's Discovered Targets**:
```bash
kubectl port-forward -n oculus-01 svc/oculus-self-monitoring 12345:12345
curl http://localhost:12345/api/v1/targets
```

4. **Query Mimir Metrics**:
```promql
{oculus_cluster="oculus-local", oculus_component="mimir"}
```

5. **Query Loki Logs**:
```logql
{oculus_cluster="oculus-local"}
```

## Rollback Procedure

If issues arise, labels can be removed by:

1. Reverting the base.py changes
2. Rebuilding and redeploying the operator
3. Deleting and recreating pods (labels on existing pods won't change)

Note: Rollback doesn't affect existing data in Mimir/Loki - the labels are only added to new metrics/logs.

