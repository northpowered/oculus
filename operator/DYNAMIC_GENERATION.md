# Dynamic Manifest Generation

The Oculus operator supports dynamic manifest generation from Pydantic models, eliminating the need for static YAML manifests.

## Overview

Instead of maintaining static Kubernetes manifests in the `k8s/` directory, the operator can generate all resources on-the-fly from the `OculusPlatform` CRD specification using Pydantic models.

## Feature Flag

Dynamic generation is controlled by the `useDynamicGeneration` field in the `OculusPlatform` CRD:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-main
spec:
  useDynamicGeneration: true  # Enable dynamic generation (default)
  namespace: oculus
  # ... rest of config
```

### Default Behavior

- **Default**: `useDynamicGeneration: true` (dynamic generation enabled)
- **Legacy Mode**: Set `useDynamicGeneration: false` to use static manifests

## How It Works

### Dynamic Generation Flow

1. **CRD Specification**: User creates/updates `OculusPlatform` CRD
2. **Pydantic Validation**: CRD spec is validated using `OculusSpec` model
3. **Component Builders**: Each component builder generates resources:
   - MimirBuilder → All Mimir microservices
   - LokiBuilder → All Loki microservices
   - TempoBuilder → All Tempo microservices
   - GrafanaBuilder → Grafana resources
   - ConsulBuilder → Consul resources
   - MinIOBuilder → MinIO resources
4. **Resource Generation**: Generators create Kubernetes client objects:
   - Deployments
   - StatefulSets
   - Services
   - ConfigMaps
   - RBAC resources (ServiceAccounts, Roles, RoleBindings)
5. **Resource Application**: ResourceApplier applies all resources to cluster
6. **HPA Deployment**: HPAs are deployed if configured

### Legacy Mode Flow

When `useDynamicGeneration: false`:

1. Static manifests from `k8s/` are expected to exist
2. Operator updates existing resources:
   - Updates ConfigMaps with namespace-aware references
   - Updates images and resources from CRD
3. HPAs are still deployed if configured

## Benefits

### Dynamic Generation

✅ **Single Source of Truth**: CRD spec is the only source of configuration
✅ **Type Safety**: Pydantic ensures valid configurations
✅ **Namespace Flexibility**: Built-in namespace handling
✅ **Version Control**: All logic in code, easier to review
✅ **Consistency**: All resources follow the same patterns
✅ **Maintainability**: Changes in one place propagate everywhere

### Legacy Mode

✅ **Backward Compatibility**: Existing deployments continue to work
✅ **Gradual Migration**: Can migrate component by component
✅ **Fallback Option**: Can revert if needed

## Usage Examples

### Enable Dynamic Generation (Default)

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-prod
spec:
  useDynamicGeneration: true  # Can be omitted (default)
  namespace: oculus-production
  storage:
    s3:
      endpoint: s3.amazonaws.com
      bucketName: oculus-prod-data
  mimir:
    enabled: true
    replicas: 3
    version: "2.15.0"
    resources:
      requests:
        cpu: "200m"
        memory: "512Mi"
      limits:
        cpu: "1000m"
        memory: "2Gi"
    hpa:
      enabled: true
      minReplicas: 2
      maxReplicas: 10
      targetCpuUtilization: 70
```

### Use Legacy Mode

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-legacy
spec:
  useDynamicGeneration: false  # Use static manifests
  namespace: oculus
  # ... rest of config
```

## Migration Guide

### From Legacy to Dynamic

1. **Test First**: Create a test OculusPlatform with `useDynamicGeneration: true`
2. **Verify**: Check that all resources are created correctly
3. **Compare**: Compare generated resources with static manifests
4. **Migrate**: Update production CRDs to use dynamic generation
5. **Monitor**: Watch operator logs for any issues

### Step-by-Step Migration

```bash
# 1. Create test platform with dynamic generation
kubectl apply -f - <<EOF
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-test
spec:
  useDynamicGeneration: true
  namespace: oculus-test
  # ... config
EOF

# 2. Verify resources are created
kubectl get all -n oculus-test

# 3. Check operator logs
kubectl logs -n oculus-operator deployment/oculus-operator | grep "dynamic"

# 4. Once verified, update production
kubectl patch oculusplatform oculus-prod --type merge -p '{"spec":{"useDynamicGeneration":true}}'
```

## Architecture

### Component Builders

Each component has a builder that generates all its resources:

- **MimirBuilder**: 6 microservices (distributor, ingester, querier, query-frontend, store-gateway, compactor)
- **LokiBuilder**: 5 microservices (distributor, ingester, querier, query-frontend, compactor)
- **TempoBuilder**: 4 microservices (distributor, ingester, querier, compactor)
- **GrafanaBuilder**: Grafana deployment and related resources
- **ConsulBuilder**: Consul StatefulSet and related resources
- **MinIOBuilder**: MinIO StatefulSet and bucket creation job

### Resource Generators

Generators convert Pydantic models to Kubernetes client objects:

- `DeploymentGenerator`: Creates V1Deployment
- `StatefulSetGenerator`: Creates V1StatefulSet
- `ServiceGenerator`: Creates V1Service
- `ConfigMapGenerator`: Creates V1ConfigMap
- `RBACGenerator`: Creates ServiceAccounts, Roles, RoleBindings

### Configuration Templates

Templates generate component configurations:

- `MimirConfigTemplate`: Mimir configuration YAML
- `LokiConfigTemplate`: Loki configuration YAML
- `TempoConfigTemplate`: Tempo configuration YAML
- `GrafanaConfigTemplate`: Grafana configuration
- `ConsulConfigTemplate`: Consul configuration JSON

## Troubleshooting

### Resources Not Created

```bash
# Check operator logs
kubectl logs -n oculus-operator deployment/oculus-operator | grep "deploy_all_resources"

# Check if dynamic generation is enabled
kubectl get oculusplatform <name> -o yaml | grep useDynamicGeneration

# Check resource generation
kubectl logs -n oculus-operator deployment/oculus-operator | grep "Generated"
```

### Generation Errors

```bash
# Check for Pydantic validation errors
kubectl logs -n oculus-operator deployment/oculus-operator | grep "Error"

# Check component builder errors
kubectl logs -n oculus-operator deployment/oculus-operator | grep "Error building"
```

### Fallback to Legacy

If dynamic generation fails:

1. Set `useDynamicGeneration: false` in CRD
2. Ensure static manifests exist in `k8s/`
3. Operator will use legacy approach

## Best Practices

1. **Start with Dynamic**: Use dynamic generation for new deployments
2. **Test First**: Always test in non-production first
3. **Monitor Logs**: Watch operator logs during initial deployment
4. **Gradual Migration**: Migrate existing deployments one at a time
5. **Keep Static Manifests**: Keep static manifests as backup during migration

## Future

Once dynamic generation is fully validated and stable:

- Static manifests in `k8s/` can be removed
- All deployments will use dynamic generation
- Simplified codebase and maintenance

