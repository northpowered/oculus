# NodeSelector Support

## Overview

The Oculus operator now supports flexible pod placement through `nodeSelector` configuration, allowing you to control which Kubernetes nodes your components run on.

## Features

- **Global NodeSelector**: Apply nodeSelector to all Oculus components
- **Per-Component Override**: Override global settings for specific components
- **Intelligent Merging**: Component-specific selectors merge with global selectors
- **All Components Supported**: Works with all 8 Oculus components

## Configuration

### Global NodeSelector

Apply nodeSelector to all components:

```yaml
apiVersion: oculus.io/v1alpha1
kind: OculusPlatform
metadata:
  name: oculus-platform
spec:
  namespace: oculus-prod
  nodeSelector:
    workload-type: observability
    zone: us-east-1a
  mimir:
    replicas: 3
  loki:
    replicas: 3
```

All components will be scheduled on nodes with `workload-type=observability` and `zone=us-east-1a`.

### Per-Component Override

Override nodeSelector for specific components:

```yaml
apiVersion: oculus.io/v1alpha1
kind: OculusPlatform
metadata:
  name: oculus-platform
spec:
  namespace: oculus-prod
  nodeSelector:
    workload-type: observability
  mimir:
    replicas: 3
    nodeSelector:
      workload-type: metrics
      node.kubernetes.io/instance-type: m5.xlarge
  loki:
    replicas: 3
```

**Result**:
- Mimir pods: `workload-type=metrics`, `node.kubernetes.io/instance-type=m5.xlarge`
- Loki pods: `workload-type=observability`

## Use Cases

1. **Resource Optimization**: Place components on appropriate node types
   - Metrics (Mimir) on memory-optimized nodes
   - Storage (MinIO) on SSD-backed nodes
   
2. **Multi-Tenant Support**: Isolate different Oculus instances to specific node pools

3. **Cost Optimization**: Use spot instances for specific components

4. **Compliance**: Ensure components run in specific zones/regions

## Implementation Details

- **Status**: ✅ Complete and tested
- **Date**: January 12, 2026
- **Components**: All 8 components (Mimir, Loki, Tempo, Grafana, Gateway, MinIO, Consul, Alloy)
- **Documentation**: `NODESELECTOR_IMPLEMENTATION_SUMMARY.md`

## Example

See `examples/crd/oculus-with-nodeselector.yaml` for a complete example.
