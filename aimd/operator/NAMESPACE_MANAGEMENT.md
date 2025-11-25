# Namespace Management in Oculus Operator

The Oculus operator manages namespaces dynamically based on the `OculusPlatform` CRD specification. All Oculus cluster services are deployed to the namespace specified in the CRD, not hardcoded values.

## How It Works

### CRD Specification

The `OculusPlatform` CRD includes a `namespace` field that specifies where all Oculus components should be deployed:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-main
spec:
  namespace: oculus  # All components deploy to this namespace
  storage:
    s3:
      endpoint: s3.amazonaws.com
      bucketName: oculus-data
  # ... other configuration
```

### Operator Behavior

When the operator processes an `OculusPlatform` resource:

1. **Namespace Creation**: Creates the namespace specified in `spec.namespace` if it doesn't exist
2. **Secret Deployment**: Creates component secrets in the specified namespace
3. **ConfigMap Updates**: Updates ConfigMaps with namespace-aware service references:
   - Consul host: `consul.{namespace}.svc.cluster.local:8500`
   - Component service references use the namespace from the CRD
4. **Resource Deployment**: All resources (Deployments, StatefulSets, Services) are deployed to the specified namespace

### Service References

All service references in ConfigMaps are automatically updated to use the namespace from the CRD:

- **Consul**: `consul.{namespace}.svc.cluster.local:8500`
- **Mimir**: `mimir-{component}.{namespace}.svc.cluster.local`
- **Loki**: `loki-{component}.{namespace}.svc.cluster.local`
- **Tempo**: `tempo-{component}.{namespace}.svc.cluster.local`

### Static Manifests

Static Kubernetes manifests in `k8s/` do **not** have hardcoded namespaces. Instead:

- Namespace field is commented out: `# namespace is set by operator from CRD spec`
- Service references use placeholders: `consul.${NAMESPACE}.svc.cluster.local`
- The operator replaces these placeholders when deploying

## Deployment Methods

### Method 1: Using the Operator (Recommended)

The operator automatically handles namespace management:

```bash
# Create OculusPlatform with custom namespace
kubectl apply -f - <<EOF
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-prod
spec:
  namespace: oculus-production  # Custom namespace
  storage:
    s3:
      endpoint: s3.amazonaws.com
      bucketName: oculus-prod-data
  mimir:
    enabled: true
    replicas: 3
  loki:
    enabled: true
    replicas: 3
  tempo:
    enabled: true
    replicas: 3
EOF

# Operator will:
# 1. Create namespace "oculus-production"
# 2. Deploy secrets to "oculus-production"
# 3. Update ConfigMaps with namespace-aware references
```

### Method 2: Manual Deployment with Kustomize

If deploying manually (without operator), use Kustomize to set the namespace:

```bash
# Create kustomization.yaml
cat > kustomization.yaml <<EOF
namespace: oculus-production
resources:
  - k8s/consul/
  - k8s/mimir/
  - k8s/loki/
  - k8s/tempo/
  - k8s/grafana/
EOF

# Deploy with namespace
kubectl apply -k .
```

### Method 3: Using kubectl with Namespace Override

```bash
# Apply manifests with namespace override
kubectl apply -f k8s/mimir/ -n oculus-production
kubectl apply -f k8s/loki/ -n oculus-production
kubectl apply -f k8s/tempo/ -n oculus-production
```

**Note**: When using manual deployment, you must also update ConfigMaps to replace `${NAMESPACE}` placeholders with the actual namespace.

## Updating Namespace

To change the namespace for an existing OculusPlatform:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-main
spec:
  namespace: oculus-new  # Changed namespace
  # ... rest of config
```

The operator will:
1. Create the new namespace
2. Deploy resources to the new namespace
3. Update all service references
4. **Note**: Resources in the old namespace are not automatically deleted

## Best Practices

1. **Use the Operator**: Let the operator manage namespaces automatically
2. **Consistent Naming**: Use descriptive namespace names (e.g., `oculus-production`, `oculus-staging`)
3. **Namespace Isolation**: Use different namespaces for different environments
4. **Cleanup**: Manually delete old namespaces when migrating if needed

## Troubleshooting

### Resources Not Appearing in Expected Namespace

```bash
# Check OculusPlatform spec
kubectl get oculusplatform <name> -o yaml | grep namespace

# Check if namespace exists
kubectl get namespace <namespace>

# Check operator logs
kubectl logs -n oculus-operator deployment/oculus-operator | grep namespace
```

### Service References Not Updated

```bash
# Check ConfigMap content
kubectl get configmap <configmap-name> -n <namespace> -o yaml

# Verify Consul host reference
kubectl get configmap mimir-distributor-config -n <namespace> -o jsonpath='{.data.mimir\.yaml}' | grep consul
```

### Multiple Namespaces

You can deploy multiple OculusPlatform instances to different namespaces:

```yaml
# Production
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-prod
spec:
  namespace: oculus-production
  # ...

---
# Staging
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-staging
spec:
  namespace: oculus-staging
  # ...
```

Each instance is completely isolated in its own namespace.

