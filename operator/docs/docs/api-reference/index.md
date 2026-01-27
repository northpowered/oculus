# API Reference

Complete API reference for Oculus Custom Resource Definitions (CRDs).

## Custom Resources

Oculus defines two custom resources:

| Resource | API Group | Version | Description |
|----------|-----------|---------|-------------|
| **OculusPlatform** | `oculus.io` | `v1` | Defines a complete observability platform deployment |
| **Tenant** | `oculus.io` | `v1` | Defines a tenant for multi-tenancy isolation |

## Quick Links

<div class="grid cards" markdown>

-   :material-eye:{ .lg .middle } __OculusPlatform__

    ---

    Complete platform configuration reference

    [:octicons-arrow-right-24: View Spec](oculusplatform.md)

-   :material-account-group:{ .lg .middle } __Tenant__

    ---

    Tenant resource reference

    [:octicons-arrow-right-24: View Spec](tenant.md)

</div>

## Resource Format

All Oculus resources follow standard Kubernetes resource format:

```yaml
apiVersion: oculus.io/v1
kind: <ResourceKind>
metadata:
  name: resource-name
  namespace: kubernetes-namespace
spec:
  # Resource specification
status:
  # Resource status (managed by operator)
```

## Common Patterns

### Field Naming Convention

CRD fields use **camelCase** in YAML manifests:

| Python (models.py) | YAML (CRD) | Example |
|-------------------|------------|---------|
| `bucket_name` | `bucketName` | `bucketName: my-bucket` |
| `force_path_style` | `forcePathStyle` | `forcePathStyle: true` |
| `tenant_header` | `tenantHeader` | `tenantHeader: X-Scope-OrgID` |
| `min_replicas` | `minReplicas` | `minReplicas: 3` |

### Resource Configuration

All components support standard Kubernetes resource configuration:

```yaml
resources:
  requests:
    cpu: "100m"      # CPU request
    memory: "256Mi"  # Memory request
  limits:
    cpu: "1"         # CPU limit (cores)
    memory: "1Gi"    # Memory limit
```

**Units:**
- **CPU**: `m` (millicores), e.g., `100m`, `500m`, `2` (2 cores)
- **Memory**: `Mi` (mebibytes), `Gi` (gibibytes), e.g., `256Mi`, `2Gi`

### HPA (Horizontal Pod Autoscaler)

All scalable components support HPA configuration:

```yaml
hpa:
  enabled: true
  minReplicas: 2              # Minimum pod count
  maxReplicas: 10             # Maximum pod count
  targetCpuUtilization: 70    # Target CPU % (1-100)
  targetMemoryUtilization: 80 # Target memory % (1-100)
```

### Ingress Configuration

Components with UIs support Kubernetes Ingress:

```yaml
ingress:
  enabled: true
  className: nginx            # Ingress class
  host: app.example.com       # Required hostname
  pathPrefix: ""              # Optional path prefix
  pathType: Prefix            # Path matching type
  tls:
    enabled: true
    secretName: app-tls       # TLS secret name
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
```

### Component Structure

All components follow this common structure:

```yaml
<component>:
  enabled: true        # Enable/disable component
  replicas: 3          # Number of replicas
  version: "1.0.0"     # Image version
  resources:           # Resource requests/limits
    requests:
      cpu: "200m"
      memory: "512Mi"
  hpa:                 # Auto-scaling (optional)
    enabled: true
    minReplicas: 2
    maxReplicas: 10
```

## Validation

### Webhook Validation

The Oculus Operator uses admission webhooks to validate resources before they're created:

- **Required fields**: Ensures required fields are present
- **Field constraints**: Validates value ranges (e.g., replicas 1-10)
- **Format validation**: Checks string formats (e.g., namespace name)
- **Business logic**: Validates cross-field dependencies

### Validation Examples

```yaml
# ✅ Valid
spec:
  namespace: my-platform
  storage:
    s3:
      endpoint: s3.amazonaws.com

# ❌ Invalid - namespace too long
spec:
  namespace: this-namespace-name-is-way-too-long-and-exceeds-sixty-three-characters-limit

# ❌ Invalid - missing required endpoint
spec:
  namespace: my-platform
  storage:
    s3: {}

# ❌ Invalid - replicas out of range
spec:
  mimir:
    replicas: 15  # Max is 10
```

## Status Subresource

All Oculus resources include a `status` subresource managed by the operator:

```yaml
status:
  phase: Running                    # Current phase
  components:                       # Per-component status
    mimir: Running
    loki: Running
  message: "All components healthy" # Human-readable message
  observedGeneration: 5             # Last observed spec generation
```

### Status Phases

| Phase | Description |
|-------|-------------|
| `Pending` | Resource created, deployment starting |
| `Deploying` | Components being deployed |
| `Running` | All components healthy and running |
| `Degraded` | Some components unhealthy |
| `Error` | Deployment failed or critical error |

## API Versions

### Current: v1

All resources currently use `apiVersion: oculus.io/v1`.

**Stability**: Beta - API may change in future versions

### Deprecation Policy

- API versions are supported for at least 2 minor releases after deprecation
- Deprecation warnings are logged by the operator
- Migration guides provided for breaking changes

## kubectl Integration

### Listing Resources

```bash
# List platforms
kubectl get oculusplatforms
kubectl get oculusplatforms -A  # All namespaces

# List tenants
kubectl get tenants
kubectl get tenants -A
```

### Describing Resources

```bash
# Detailed view
kubectl describe oculusplatform my-platform

# YAML output
kubectl get oculusplatform my-platform -o yaml

# JSON output
kubectl get oculusplatform my-platform -o json
```

### Watching Resources

```bash
# Watch for changes
kubectl get oculusplatforms --watch

# Watch with status
kubectl get oculusplatforms --watch -o wide
```

## Examples

### Minimal Platform

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: minimal
spec:
  storage:
    s3:
      endpoint: http://minio.minio.svc:9000
      bucketName: oculus-data
```

### Production Platform

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: production
spec:
  namespace: observability
  multitenancy:
    enabled: true
    authEnabled: true
  storage:
    s3:
      endpoint: https://s3.amazonaws.com
      region: us-west-2
      components:
        mimir:
          bucket: prod-metrics
        loki:
          bucket: prod-logs
        tempo:
          bucket: prod-traces
  mimir:
    enabled: true
    replicas: 5
    hpa:
      enabled: true
      minReplicas: 5
      maxReplicas: 15
```

### Basic Tenant

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: production
spec:
  tenantId: production
  description: Production environment
  limits:
    ingestionRate: 100000
    maxSeries: 500000
```

## Next Steps

- :material-eye: [OculusPlatform Reference](oculusplatform.md) - Complete field documentation
- :material-account-group: [Tenant Reference](tenant.md) - Tenant field documentation
- :material-book: [User Guide](../user-guide/index.md) - Usage examples
- :material-school: [Developer Guide](../developer-guide/index.md) - Operator internals
