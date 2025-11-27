# CRD Specification

This document provides detailed technical specifications for the Oculus Custom Resource Definitions (CRDs).

## Overview

Oculus uses Kubernetes Custom Resource Definitions (CRDs) to extend the Kubernetes API with custom resources. This allows users to declaratively define and manage observability platforms using kubectl and other Kubernetes tools.

**CRDs Defined**:
1. **OculusPlatform** (`oculusplatforms.oculus.io/v1`) - Main platform configuration
2. **Tenant** (`tenants.oculus.io/v1`) - Tenant management for multi-tenancy

---

## API Group and Version

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform  # or Tenant
```

**API Group**: `oculus.io`  
**API Version**: `v1`  
**Stability**: Beta (API may change in future versions)

---

## OculusPlatform CRD

### Metadata

```yaml
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: oculusplatforms.oculus.io
spec:
  group: oculus.io
  versions:
    - name: v1
      served: true
      storage: true
```

### Schema Structure

The CRD uses OpenAPI v3 schema for validation:

```yaml
schema:
  openAPIV3Schema:
    type: object
    properties:
      spec:
        type: object
        # Specification fields
      status:
        type: object
        # Status fields (managed by operator)
```

---

## Spec Fields

### Top-Level Fields

#### spec.namespace

```yaml
namespace:
  type: string
  default: "oculus"
```

**Description**: Kubernetes namespace for component deployment  
**Validation**: 1-63 characters, DNS-1123 label format  
**Default**: `"oculus"`

#### spec.useDynamicGeneration

```yaml
useDynamicGeneration:
  type: boolean
  default: true
```

**Description**: Enable dynamic manifest generation from CRD  
**Default**: `true`  
**When false**: Uses legacy static manifests

---

### Multitenancy Configuration

```yaml
multitenancy:
  type: object
  properties:
    enabled:
      type: boolean
      default: true
    tenantHeader:
      type: string
      default: "X-Scope-OrgID"
    defaultTenant:
      type: string
      default: "default"
    authEnabled:
      type: boolean
      default: true
```

**Fields**:
- `enabled`: Enable multi-tenancy support
- `tenantHeader`: HTTP header name for tenant ID
- `defaultTenant`: Default tenant when header not provided
- `authEnabled`: Require tenant authentication

---

### Storage Configuration

```yaml
storage:
  type: object
  required:
    - s3
  properties:
    backend:
      type: string
      default: "s3"
    s3:
      type: object
      required:
        - endpoint
      properties:
        endpoint:
          type: string
        region:
          type: string
          default: "us-east-1"
        bucketName:
          type: string
        accessKeyId:
          type: string
        secretAccessKey:
          type: string
        forcePathStyle:
          type: boolean
          default: false
        components:
          type: object
          additionalProperties:
            type: object
```

**Required Fields**:
- `s3.endpoint`: S3 endpoint URL (required)

**Optional Fields**:
- `s3.region`: S3 region (default: `us-east-1`)
- `s3.bucketName`: Default bucket name
- `s3.accessKeyId`: Access key
- `s3.secretAccessKey`: Secret key
- `s3.forcePathStyle`: Use path-style URLs
- `s3.components`: Per-component bucket overrides

**Validation**:
- `endpoint` must be provided
- `forcePathStyle` required for MinIO

---

### Component Configuration

All components (Mimir, Loki, Tempo, Grafana, Consul, Gateway, MinIO) share a common schema:

```yaml
<component>:
  type: object
  properties:
    enabled:
      type: boolean
      default: true
    replicas:
      type: integer
      minimum: 1
      maximum: 10
      default: 3
    version:
      type: string
      default: "<component-specific>"
    resources:
      type: object
      properties:
        requests:
          type: object
          properties:
            cpu:
              type: string
            memory:
              type: string
        limits:
          type: object
          properties:
            cpu:
              type: string
            memory:
              type: string
    hpa:
      type: object
      properties:
        enabled:
          type: boolean
          default: false
        minReplicas:
          type: integer
          minimum: 1
          default: 1
        maxReplicas:
          type: integer
          minimum: 1
          maximum: 100
          default: 10
        targetCpuUtilization:
          type: integer
          minimum: 1
          maximum: 100
        targetMemoryUtilization:
          type: integer
          minimum: 1
          maximum: 100
```

**Field Constraints**:
- `replicas`: 1-10 (most components), 1-5 (MinIO)
- `hpa.minReplicas`: ≥ 1
- `hpa.maxReplicas`: 1-100
- `hpa.targetCpuUtilization`: 1-100 (percentage)
- `hpa.targetMemoryUtilization`: 1-100 (percentage)

---

### Ingress Configuration

For Gateway and Grafana components:

```yaml
ingress:
  type: object
  properties:
    enabled:
      type: boolean
      default: false  # true for gateway
    className:
      type: string
      default: "nginx"
    host:
      type: string
    pathPrefix:
      type: string
      default: ""
    pathType:
      type: string
      enum: ["Prefix", "Exact", "ImplementationSpecific"]
      default: "Prefix"
    tls:
      type: object
      properties:
        enabled:
          type: boolean
          default: false
        secretName:
          type: string
    annotations:
      type: object
      additionalProperties:
        type: string
    labels:
      type: object
      additionalProperties:
        type: string
```

**Validation Rules**:
- `host` required when `enabled: true`
- `pathPrefix` must start with `/` if not empty
- `pathPrefix` must not end with `/`
- `tls.secretName` required when `tls.enabled: true`

---

### Gateway-Specific Configuration

```yaml
gateway:
  type: object
  properties:
    # Common component fields...
    mtls:
      type: object
      properties:
        enabled:
          type: boolean
          default: false
        caSecretName:
          type: string
        serverCertSecretName:
          type: string
        clientAuth:
          type: string
          enum: ["NoClientCert", "RequestClientCert", "RequireAnyClientCert", 
                 "VerifyClientCertIfGiven", "RequireAndVerifyClientCert"]
          default: "RequireAndVerifyClientCert"
    routing:
      type: object
      properties:
        enableCompression:
          type: boolean
          default: true
        enableAccessLog:
          type: boolean
          default: true
        enableMetrics:
          type: boolean
          default: true
        rateLimit:
          type: object
        cors:
          type: object
        timeout:
          type: object
    service:
      type: object
    healthCheck:
      type: object
```

---

### MinIO-Specific Configuration

```yaml
minio:
  type: object
  properties:
    # Common component fields...
    autoCreateBuckets:
      type: boolean
      default: true
    persistence:
      type: object
      properties:
        enabled:
          type: boolean
          default: false
        size:
          type: string
          default: "10Gi"
        storageClass:
          type: string
        accessModes:
          type: array
          items:
            type: string
          default: ["ReadWriteOnce"]
```

---

## Status Subresource

The status subresource is managed by the operator and reflects the current state.

```yaml
status:
  type: object
  properties:
    phase:
      type: string
      enum: ["Pending", "Deploying", "Running", "Degraded", "Error"]
    components:
      type: object
      additionalProperties:
        type: string
    message:
      type: string
    observedGeneration:
      type: integer
```

### Status Phases

| Phase | Description |
|-------|-------------|
| `Pending` | Resource created, deployment starting |
| `Deploying` | Components being deployed |
| `Running` | All components healthy |
| `Degraded` | Some components unhealthy |
| `Error` | Deployment failed |

### Status Fields

- `phase`: Current deployment phase
- `components`: Map of component names to their status
- `message`: Human-readable status message
- `observedGeneration`: Last processed spec generation

---

## Tenant CRD

### Schema

```yaml
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: tenants.oculus.io
spec:
  group: oculus.io
  versions:
    - name: v1
      served: true
      storage: true
      schema:
        openAPIV3Schema:
          type: object
          properties:
            spec:
              type: object
              required:
                - tenantId
              properties:
                tenantId:
                  type: string
                  minLength: 1
                  maxLength: 63
                description:
                  type: string
                limits:
                  type: object
                  properties:
                    ingestionRate:
                      type: integer
                    maxSeries:
                      type: integer
                labels:
                  type: object
                  additionalProperties:
                    type: string
                annotations:
                  type: object
                  additionalProperties:
                    type: string
            status:
              type: object
              properties:
                phase:
                  type: string
                createdAt:
                  type: string
                lastUpdated:
                  type: string
                message:
                  type: string
                observedGeneration:
                  type: integer
```

### Validation Rules

**tenantId**:
- Required field
- 1-63 characters
- Alphanumeric + hyphens + underscores only
- Cannot start/end with special characters

**Example Validation**:
```python
def validate_tenant_id(v: str) -> str:
    if not v or len(v) > 63:
        raise ValueError("Tenant ID must be 1-63 characters")
    if not all(c.isalnum() or c in ["-", "_"] for c in v):
        raise ValueError("Invalid characters in tenant ID")
    return v
```

---

## Validation Webhooks

### Admission Webhooks

The operator uses Kopf's validation framework to validate resources before acceptance.

**Validation Points**:
1. **Field presence**: Required fields are present
2. **Type checking**: Fields match expected types
3. **Value constraints**: Values within allowed ranges
4. **Cross-field validation**: Related fields are consistent
5. **Business logic**: Custom validation rules

### Validation Examples

**Namespace Validation**:
```python
@field_validator("namespace")
@classmethod
def validate_namespace(cls, v: str) -> str:
    if not v or len(v) > 63:
        raise ValueError("Namespace must be 1-63 characters")
    return v
```

**Ingress Validation**:
```python
@field_validator("host")
@classmethod
def validate_host_when_enabled(cls, v: Optional[str], info) -> Optional[str]:
    if info.data.get("enabled", False) and not v:
        raise ValueError("host is required when ingress is enabled")
    return v
```

**PathPrefix Validation**:
```python
@field_validator("path_prefix")
@classmethod
def validate_path_prefix(cls, v: str) -> str:
    if v:
        if not v.startswith("/"):
            raise ValueError('pathPrefix must start with "/"')
        if v.endswith("/"):
            raise ValueError('pathPrefix must not end with "/"')
    return v
```

---

## Field Naming Convention

### YAML (CRD) vs Python (Code)

CRD fields use **camelCase**, Python code uses **snake_case**:

| YAML (CRD) | Python (Code) |
|------------|---------------|
| `tenantId` | `tenant_id` |
| `bucketName` | `bucket_name` |
| `forcePathStyle` | `force_path_style` |
| `minReplicas` | `min_replicas` |
| `targetCpuUtilization` | `target_cpu_utilization` |

**Pydantic handles conversion**:
```python
class Config(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    
    min_replicas: int = Field(alias="minReplicas")
```

---

## Default Values

### Component Defaults

| Component | Replicas | Version |
|-----------|----------|---------|
| Mimir | 3 | 2.15.0 |
| Loki | 3 | 2.9.0 |
| Tempo | 3 | 2.3.0 |
| Grafana | 2 | 10.2.0 |
| Consul | 3 | 1.18.0 |
| Gateway | 3 | 3.0 |
| MinIO | 1 | RELEASE.2024-01-16T16-07-38Z |

### Configuration Defaults

| Field | Default |
|-------|---------|
| `namespace` | `"oculus"` |
| `useDynamicGeneration` | `true` |
| `multitenancy.enabled` | `true` |
| `multitenancy.tenantHeader` | `"X-Scope-OrgID"` |
| `multitenancy.defaultTenant` | `"default"` |
| `storage.backend` | `"s3"` |
| `storage.s3.region` | `"us-east-1"` |
| `storage.s3.forcePathStyle` | `false` |
| `hpa.enabled` | `false` |
| `hpa.minReplicas` | `1` |
| `hpa.maxReplicas` | `10` |
| `ingress.enabled` | `false` (Gateway: `true`) |
| `ingress.className` | `"nginx"` |
| `ingress.pathType` | `"Prefix"` |

---

## CRD File Location

**File**: `helm/oculus-operator/templates/crd.yaml`

**Installation**:
```bash
kubectl apply -f helm/oculus-operator/templates/crd.yaml
```

**Verification**:
```bash
# Check CRDs are installed
kubectl get crd oculusplatforms.oculus.io
kubectl get crd tenants.oculus.io

# Describe CRD
kubectl describe crd oculusplatforms.oculus.io
```

---

## OpenAPI Schema

The CRD uses OpenAPI v3 schema for validation. This enables:

1. **kubectl validation**: Errors before reaching operator
2. **API documentation**: Auto-generated docs
3. **Client generation**: Generate typed clients
4. **IDE support**: Auto-completion in editors

**Schema Structure**:
```yaml
openAPIV3Schema:
  type: object          # Root is always object
  properties:           # Top-level properties
    spec:               # Specification
      type: object
      properties:       # Spec fields
        ...
    status:             # Status (read-only)
      type: object
      properties:       # Status fields
        ...
```

---

## Example CRD Definitions

### Minimal OculusPlatform

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: minimal
spec:
  storage:
    s3:
      endpoint: minio.default.svc:9000
```

### Complete OculusPlatform

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: production
spec:
  namespace: observability
  useDynamicGeneration: true
  
  multitenancy:
    enabled: true
    tenantHeader: X-Scope-OrgID
    defaultTenant: default
    authEnabled: true
  
  storage:
    backend: s3
    s3:
      endpoint: s3.amazonaws.com
      region: us-west-2
      accessKeyId: ${AWS_KEY}
      secretAccessKey: ${AWS_SECRET}
      components:
        mimir:
          bucket: prod-metrics
        loki:
          bucket: prod-logs
  
  mimir:
    enabled: true
    replicas: 5
    version: "2.15.0"
    resources:
      requests:
        cpu: "1"
        memory: "2Gi"
      limits:
        cpu: "4"
        memory: "8Gi"
    hpa:
      enabled: true
      minReplicas: 5
      maxReplicas: 15
      targetCpuUtilization: 70
  
  grafana:
    enabled: true
    replicas: 2
    ingress:
      enabled: true
      className: nginx
      host: grafana.example.com
      tls:
        enabled: true
        secretName: grafana-tls
```

### Tenant Example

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
  labels:
    environment: production
    team: platform
```

---

## Schema Evolution

### Versioning Strategy

**Current**: `v1` (beta)  
**Future**: `v1` (stable), `v2` (if breaking changes needed)

**Backward Compatibility**:
- New optional fields can be added to `v1`
- Existing fields cannot be removed in `v1`
- Breaking changes require new version (`v2`)

### Conversion Webhooks

For future multi-version support:

```yaml
conversion:
  strategy: Webhook
  webhook:
    clientConfig:
      service:
        name: oculus-operator-webhook
        namespace: oculus-system
        path: /convert
    conversionReviewVersions: ["v1", "v2"]
```

Not currently implemented (only `v1` exists).

---

## Best Practices

### CRD Design

1. **Use defaults**: Minimize required fields
2. **Validate early**: Add validation rules to CRD
3. **Use enums**: Constrain string fields when possible
4. **Document fields**: Add descriptions to schema
5. **Test validation**: Verify validation works as expected

### Field Design

1. **Consistent naming**: Use camelCase in YAML
2. **Clear descriptions**: Help users understand fields
3. **Sensible defaults**: Most users shouldn't need to change
4. **Min/max constraints**: Prevent invalid values
5. **Required fields**: Only truly required fields

### Status Design

1. **Informative phases**: Clear state transitions
2. **Detailed components**: Per-component status
3. **Human-readable messages**: Help debugging
4. **observedGeneration**: Track spec changes

---

## Testing CRDs

### Validation Testing

```bash
# Test valid CRD
kubectl apply --dry-run=server -f valid-platform.yaml

# Test invalid CRD (should fail)
kubectl apply --dry-run=server -f invalid-platform.yaml
```

### Field Validation

```bash
# Missing required field
kubectl apply -f - <<EOF
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test
spec:
  # Missing storage.s3.endpoint (required)
  storage:
    s3:
      region: us-east-1
EOF
# Should fail with validation error
```

### Constraint Testing

```bash
# Out of range replicas
kubectl apply -f - <<EOF
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test
spec:
  mimir:
    replicas: 15  # Max is 10
EOF
# Should fail with constraint error
```

---

## Troubleshooting

### CRD Not Installed

```bash
# Check if CRD exists
kubectl get crd oculusplatforms.oculus.io

# If not, install it
kubectl apply -f helm/oculus-operator/templates/crd.yaml
```

### Validation Errors

```bash
# Get detailed error
kubectl apply -f platform.yaml -v=9

# Check CRD schema
kubectl get crd oculusplatforms.oculus.io -o yaml | less
```

### Status Not Updating

```bash
# Check operator logs
kubectl logs -n oculus-system deployment/oculus-operator

# Check resource status
kubectl get oculusplatform my-platform -o yaml
```

---

## Next Steps

- [Project Structure](project-structure.md) - Code organization
- [Extending the Operator](extending/index.md) - Add custom functionality
- [API Reference](../api-reference/index.md) - User-facing API docs
- [Testing Guide](testing.md) - Write and run tests

