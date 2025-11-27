# Agent Prompt: Create API Reference Documentation

## Objective

Create comprehensive API reference documentation for all Oculus CRDs (Custom Resource Definitions), documenting every field, type, constraint, and providing examples.

## Context

You are creating technical API reference documentation for the Oculus Operator's custom resources. This documentation should serve as a complete reference for all configurable fields.

## Current State

- MkDocs infrastructure is set up
- User and developer documentation exist
- Need complete API reference for CRDs

## Source Files

Primary source for field definitions:
- `operator/oculus_operator/models.py` - Pydantic models with all fields

## Task

Create complete API reference documentation for:
1. OculusPlatform CRD
2. Tenant CRD

## Requirements

### 1. API Reference Index (docs/api-reference/index.md)

```markdown
# API Reference

This section contains the complete API reference for Oculus Custom Resource Definitions (CRDs).

## Custom Resources

| Resource | API Group | Version | Description |
|----------|-----------|---------|-------------|
| OculusPlatform | oculus.io | v1 | Main platform configuration |
| Tenant | oculus.io | v1 | Tenant configuration |

## Common Patterns

### Field Naming

CRD fields use camelCase in YAML:
- `bucketName` not `bucket_name`
- `forcePathStyle` not `force_path_style`

### Resource Configuration

All components support standard resource configuration:

```yaml
resources:
  requests:
    cpu: "100m"
    memory: "256Mi"
  limits:
    cpu: "1"
    memory: "1Gi"
```

### HPA Configuration

All components support HPA:

```yaml
hpa:
  enabled: true
  minReplicas: 2
  maxReplicas: 10
  targetCpuUtilization: 70
```
```

### 2. OculusPlatform Reference (docs/api-reference/oculusplatform.md)

Create comprehensive reference:

```markdown
# OculusPlatform

The `OculusPlatform` resource defines a complete observability platform deployment.

## Resource Definition

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: my-platform
spec:
  # ... configuration
status:
  # ... status fields
```

## Specification

### spec.namespace

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |
| Default | `"oculus"` |
| Constraints | 1-63 characters |

The Kubernetes namespace where platform components will be deployed.

**Example:**
```yaml
spec:
  namespace: observability
```

---

### spec.useDynamicGeneration

| Property | Value |
|----------|-------|
| Type | `boolean` |
| Required | No |
| Default | `true` |

Enable dynamic manifest generation from CRD spec.

---

### spec.multitenancy

Multitenancy configuration.

#### spec.multitenancy.enabled

| Property | Value |
|----------|-------|
| Type | `boolean` |
| Required | No |
| Default | `true` |

Enable multitenancy support.

#### spec.multitenancy.tenantHeader

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |
| Default | `"X-Scope-OrgID"` |

HTTP header name for tenant identification.

#### spec.multitenancy.defaultTenant

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |
| Default | `"default"` |

Default tenant ID when header is not provided.

#### spec.multitenancy.authEnabled

| Property | Value |
|----------|-------|
| Type | `boolean` |
| Required | No |
| Default | `true` |

Enable authentication for tenant access.

---

### spec.storage

Storage configuration for the platform.

#### spec.storage.backend

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |
| Default | `"s3"` |

Storage backend type. Currently only `s3` is supported.

#### spec.storage.s3

S3-compatible storage configuration.

##### spec.storage.s3.endpoint

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | **Yes** |

S3 endpoint URL.

**Examples:**
```yaml
# AWS S3
endpoint: https://s3.amazonaws.com

# MinIO
endpoint: http://minio.minio.svc.cluster.local:9000
```

##### spec.storage.s3.region

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |
| Default | `"us-east-1"` |

S3 region.

##### spec.storage.s3.bucketName

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |

Default bucket name for all components. Can be overridden per-component.

##### spec.storage.s3.forcePathStyle

| Property | Value |
|----------|-------|
| Type | `boolean` |
| Required | No |
| Default | `false` |

Use path-style addressing. Required for MinIO and some S3-compatible services.

##### spec.storage.s3.accessKeyId

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |

S3 access key ID. Can also be provided via Secret.

##### spec.storage.s3.secretAccessKey

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |

S3 secret access key. Can also be provided via Secret.

##### spec.storage.s3.components

| Property | Value |
|----------|-------|
| Type | `object` |
| Required | No |

Per-component bucket configuration.

**Example:**
```yaml
spec:
  storage:
    s3:
      endpoint: http://minio:9000
      components:
        mimir:
          bucket: mimir-data
        loki:
          bucket: loki-data
        tempo:
          bucket: tempo-data
```

---

### spec.mimir

Mimir metrics storage configuration.

#### spec.mimir.enabled

| Property | Value |
|----------|-------|
| Type | `boolean` |
| Required | No |
| Default | `true` |

#### spec.mimir.replicas

| Property | Value |
|----------|-------|
| Type | `integer` |
| Required | No |
| Default | `3` |
| Minimum | `1` |
| Maximum | `10` |

#### spec.mimir.version

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |
| Default | `"2.15.0"` |

#### spec.mimir.resources

See [Common Patterns](#common-patterns) for resource configuration.

#### spec.mimir.hpa

See [Common Patterns](#common-patterns) for HPA configuration.

---

### spec.loki

Loki log storage configuration. Same structure as `spec.mimir`.

---

### spec.tempo

Tempo trace storage configuration. Same structure as `spec.mimir`.

---

### spec.grafana

Grafana visualization configuration.

#### spec.grafana.enabled

| Property | Value |
|----------|-------|
| Type | `boolean` |
| Required | No |
| Default | `true` |

#### spec.grafana.replicas

| Property | Value |
|----------|-------|
| Type | `integer` |
| Required | No |
| Default | `2` |

#### spec.grafana.ingress

Ingress configuration for Grafana.

##### spec.grafana.ingress.enabled

| Property | Value |
|----------|-------|
| Type | `boolean` |
| Required | No |
| Default | `false` |

##### spec.grafana.ingress.host

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | When ingress is enabled |

Hostname for Grafana access.

##### spec.grafana.ingress.className

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |
| Default | `"nginx"` |

Ingress class name.

---

### spec.gateway

API Gateway configuration.

[Document all gateway fields from GatewayConfig model]

---

### spec.minio

MinIO S3-compatible storage.

#### spec.minio.enabled

| Property | Value |
|----------|-------|
| Type | `boolean` |
| Required | No |
| Default | `false` |

#### spec.minio.persistence

Persistence configuration for MinIO.

##### spec.minio.persistence.enabled

| Property | Value |
|----------|-------|
| Type | `boolean` |
| Required | No |
| Default | `false` |

##### spec.minio.persistence.size

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |
| Default | `"10Gi"` |

##### spec.minio.persistence.storageClass

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |

Storage class name. Uses cluster default if not specified.

#### spec.minio.autoCreateBuckets

| Property | Value |
|----------|-------|
| Type | `boolean` |
| Required | No |
| Default | `true` |

Automatically create S3 buckets for enabled components.

---

### spec.consul

Consul service discovery configuration. Same structure as `spec.mimir`.

---

## Status

The status subresource reflects the current state of the platform.

### status.phase

| Value | Description |
|-------|-------------|
| `Pending` | Resource created, deployment starting |
| `Deploying` | Components being deployed |
| `Running` | All components healthy |
| `Degraded` | Some components unhealthy |
| `Error` | Deployment failed |

### status.components

Map of component names to their status.

### status.message

Human-readable status message.

### status.observedGeneration

Last observed resource generation.

---

## Complete Examples

### Minimal Example

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: minimal
spec:
  storage:
    s3:
      endpoint: http://minio.minio.svc.cluster.local:9000
```

### Production Example

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: production
  namespace: observability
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
          bucket: prod-mimir-data
        loki:
          bucket: prod-loki-data
        tempo:
          bucket: prod-tempo-data
  
  mimir:
    enabled: true
    replicas: 5
    resources:
      requests:
        cpu: "500m"
        memory: "1Gi"
      limits:
        cpu: "2"
        memory: "4Gi"
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 10
      targetCpuUtilization: 70
  
  loki:
    enabled: true
    replicas: 3
  
  tempo:
    enabled: true
    replicas: 3
  
  grafana:
    enabled: true
    replicas: 2
    ingress:
      enabled: true
      host: grafana.example.com
      tls:
        enabled: true
        secretName: grafana-tls
  
  gateway:
    enabled: true
    replicas: 3
    ingress:
      enabled: true
      host: oculus.example.com
    mtls:
      enabled: true
      caSecretName: oculus-ca
      serverCertSecretName: oculus-server-cert
```
```

### 3. Tenant Reference (docs/api-reference/tenant.md)

Document all Tenant CRD fields:
- spec.tenantId
- spec.description
- spec.limits
- spec.labels
- spec.annotations
- status fields

## Implementation Steps

1. Create `api-reference/index.md` with overview
2. Create `api-reference/oculusplatform.md` with all fields
3. Create `api-reference/tenant.md` with all fields
4. Verify all fields match `models.py`
5. Add complete examples

## Validation

After creating documentation:
1. Cross-reference with `models.py` to ensure completeness
2. Verify all examples are valid YAML
3. Check all field types are accurate
4. Verify default values match the code

## Next Steps

After completing API reference:
1. Review for completeness
2. Proceed to `05_russian_translation.md`

