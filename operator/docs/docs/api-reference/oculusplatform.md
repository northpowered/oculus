# OculusPlatform

Complete API reference for the `OculusPlatform` custom resource.

## Overview

The `OculusPlatform` resource defines a complete observability platform deployment, including Mimir, Loki, Tempo, Grafana, and supporting components.

## Resource Definition

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: my-platform
  namespace: default
spec:
  namespace: oculus
  multitenancy:
    enabled: true
  storage:
    s3:
      endpoint: s3.amazonaws.com
  mimir:
    enabled: true
  loki:
    enabled: true
  tempo:
    enabled: true
  grafana:
    enabled: true
  gateway:
    enabled: true
  consul:
    enabled: true
  minio:
    enabled: false
status:
  phase: Running
  components:
    mimir: Running
    loki: Running
```

---

## Top-Level Configuration

### spec.namespace

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |
| Default | `"oculus"` |
| Constraints | 1-63 characters, DNS-1123 label format |

**Description**: Kubernetes namespace where platform components will be deployed. The operator will create this namespace if it doesn't exist.

**Examples**:

```yaml
spec:
  namespace: observability      # Custom namespace
  namespace: oculus-prod        # Environment-specific
  namespace: team-platform      # Team-specific
```

---

### spec.useDynamicGeneration

| Property | Value |
|----------|-------|
| Type | `boolean` |
| Required | No |
| Default | `true` |

**Description**: Enable dynamic manifest generation from CRD spec. When `true`, the operator generates all Kubernetes resources from the spec. When `false`, uses static manifests (legacy mode).

**Example**:

```yaml
spec:
  useDynamicGeneration: true  # Recommended
```

---

## Multitenancy Configuration

### spec.multitenancy

**Type**: `object`

Multi-tenancy configuration for data isolation.

#### spec.multitenancy.enabled

| Property | Value |
|----------|-------|
| Type | `boolean` |
| Required | No |
| Default | `true` |

**Description**: Enable multi-tenancy support.

#### spec.multitenancy.tenantHeader

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |
| Default | `"X-Scope-OrgID"` |

**Description**: HTTP header name for tenant identification.

#### spec.multitenancy.defaultTenant

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |
| Default | `"default"` |

**Description**: Default tenant ID when header is not provided.

#### spec.multitenancy.authEnabled

| Property | Value |
|----------|-------|
| Type | `boolean` |
| Required | No |
| Default | `true` |

**Description**: Enable tenant authentication. When `true`, the gateway validates that the tenant exists before accepting data.

**Example**:

```yaml
spec:
  multitenancy:
    enabled: true
    tenantHeader: X-Scope-OrgID
    defaultTenant: default
    authEnabled: true
```

---

## Storage Configuration

### spec.storage

**Type**: `object`  
**Required**: Yes (for production use)

Storage configuration for metrics, logs, and traces.

#### spec.storage.backend

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |
| Default | `"s3"` |
| Options | `"s3"` |

**Description**: Storage backend type. Currently only S3 is supported.

#### spec.storage.s3

**Type**: `object`  
**Required**: Yes

S3-compatible storage configuration.

##### spec.storage.s3.endpoint

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | **Yes** |

**Description**: S3 endpoint URL (without protocol).

**Examples**:

```yaml
# AWS S3
endpoint: s3.amazonaws.com
endpoint: s3.us-west-2.amazonaws.com

# Google Cloud Storage
endpoint: storage.googleapis.com

# MinIO
endpoint: minio.oculus.svc.cluster.local:9000

# Custom S3
endpoint: s3.example.com
```

##### spec.storage.s3.region

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |
| Default | `"us-east-1"` |

**Description**: S3 region.

##### spec.storage.s3.bucketName

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No (if using per-component buckets) |

**Description**: Default bucket name for all components. Can be overridden per-component.

##### spec.storage.s3.accessKeyId

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |

**Description**: S3 access key ID. Can be omitted if using IAM roles (AWS).

##### spec.storage.s3.secretAccessKey

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |

**Description**: S3 secret access key. Can be omitted if using IAM roles (AWS).

!!! warning "Secrets in CRD"
    Avoid storing credentials directly in CRDs. Use Kubernetes Secrets or external secret managers instead.

##### spec.storage.s3.forcePathStyle

| Property | Value |
|----------|-------|
| Type | `boolean` |
| Required | No |
| Default | `false` |

**Description**: Use path-style addressing instead of virtual-hosted style. **Required for MinIO**.

**Examples**:

```yaml
# Virtual-hosted style (AWS S3)
forcePathStyle: false
# Results in: https://bucket.s3.amazonaws.com/object

# Path style (MinIO, some S3-compatible services)
forcePathStyle: true
# Results in: http://minio:9000/bucket/object
```

##### spec.storage.s3.components

| Property | Value |
|----------|-------|
| Type | `object` |
| Required | No |

**Description**: Per-component bucket configuration. Overrides global `bucketName`.

**Structure**:

```yaml
components:
  mimir:
    bucket: string
    endpoint: string  # Optional override
    region: string    # Optional override
    forcePathStyle: boolean  # Optional override
  loki:
    bucket: string
  tempo:
    bucket: string
```

**Example**:

```yaml
spec:
  storage:
    s3:
      endpoint: s3.amazonaws.com
      region: us-west-2
      accessKeyId: AKIAIOSFODNN7EXAMPLE
      secretAccessKey: wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLE
      components:
        mimir:
          bucket: prod-metrics
        loki:
          bucket: prod-logs
          region: us-east-1  # Different region
        tempo:
          bucket: prod-traces
```

---

## Component Configuration

All components (mimir, loki, tempo, grafana, consul) share common configuration fields:

### Common Component Fields

#### enabled

| Property | Value |
|----------|-------|
| Type | `boolean` |
| Required | No |
| Default | `true` (except MinIO: `false`) |

**Description**: Enable or disable the component.

#### replicas

| Property | Value |
|----------|-------|
| Type | `integer` |
| Required | No |
| Default | Varies by component |
| Constraints | 1-10 |

**Defaults by Component**:
- Mimir: `3`
- Loki: `3`
- Tempo: `3`
- Grafana: `2`
- Consul: `3`
- Gateway: `3`
- MinIO: `1`

#### version

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |
| Default | Varies by component |

**Description**: Component image version/tag.

**Defaults**:
- Mimir: `"2.15.0"`
- Loki: `"2.9.0"`
- Tempo: `"2.3.0"`
- Grafana: `"10.2.0"`
- Consul: `"1.18.0"`
- Gateway: `"3.0"`
- MinIO: `"RELEASE.2024-01-16T16-07-38Z"`

#### resources

**Type**: `object`

Resource requests and limits.

**Structure**:

```yaml
resources:
  requests:
    cpu: string     # e.g., "100m", "1", "2"
    memory: string  # e.g., "256Mi", "1Gi"
  limits:
    cpu: string
    memory: string
```

**Example**:

```yaml
spec:
  mimir:
    resources:
      requests:
        cpu: "500m"
        memory: "1Gi"
      limits:
        cpu: "2"
        memory: "4Gi"
```

#### hpa

**Type**: `object`

Horizontal Pod Autoscaler configuration.

**Structure**:

```yaml
hpa:
  enabled: boolean             # Default: false
  minReplicas: integer         # Default: 1, min: 1
  maxReplicas: integer         # Default: 10, min: 1, max: 100
  targetCpuUtilization: integer    # 1-100, optional
  targetMemoryUtilization: integer # 1-100, optional
```

**Example**:

```yaml
spec:
  mimir:
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 15
      targetCpuUtilization: 70
      targetMemoryUtilization: 80
```

---

## Mimir Configuration

### spec.mimir

**Type**: `ComponentConfig`

Grafana Mimir metrics storage configuration.

**Example**:

```yaml
spec:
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
```

**See**: [Mimir Component Guide](../user-guide/components/mimir.md)

---

## Loki Configuration

### spec.loki

**Type**: `ComponentConfig`

Grafana Loki log storage configuration. Same structure as `spec.mimir`.

**Example**:

```yaml
spec:
  loki:
    enabled: true
    replicas: 3
    version: "2.9.0"
    resources:
      requests:
        cpu: "500m"
        memory: "1Gi"
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 10
```

**See**: [Loki Component Guide](../user-guide/components/loki.md)

---

## Tempo Configuration

### spec.tempo

**Type**: `ComponentConfig`

Grafana Tempo trace storage configuration. Same structure as `spec.mimir`.

**Example**:

```yaml
spec:
  tempo:
    enabled: true
    replicas: 3
    version: "2.3.0"
    resources:
      requests:
        cpu: "500m"
        memory: "1Gi"
```

**See**: [Tempo Component Guide](../user-guide/components/tempo.md)

---

## Grafana Configuration

### spec.grafana

**Type**: `GrafanaConfig` (extends `ComponentConfig`)

Grafana visualization and dashboarding.

**Additional Fields**:

#### spec.grafana.plugins

**Type**: `[]GrafanaPluginConfig` (optional)

List of Grafana plugins to install via separate initContainers. Each plugin gets its own volume and initContainer for isolation.

**Structure**:

```yaml
plugins:
  - name: string          # Plugin name (required, used for volume/container naming)
    image: string         # Container image containing the plugin (required)
    pluginPath: string    # Path in container where plugin is located (default: "/plugins")
```

**Example**:

```yaml
spec:
  grafana:
    enabled: true
    plugins:
      - name: oculus-metrics-datasource
        image: "ghcr.io/oculus/oculus-metrics-plugin:1.0.0"
      - name: oculus-logs-datasource
        image: "ghcr.io/oculus/oculus-logs-plugin:1.0.0"
```

Each plugin image should contain the built plugin at the specified `pluginPath` (default: `/plugins/`). The operator creates:

- A separate EmptyDir volume per plugin (`plugin-{name}`)
- A separate initContainer per plugin (`install-plugin-{name}`)
- Volume mounts at `/var/lib/grafana/plugins/{name}`

#### spec.grafana.ingress

**Type**: `IngressConfig`

Ingress configuration for external Grafana access.

**Structure**:

```yaml
ingress:
  enabled: boolean          # Default: false
  className: string         # Default: "nginx"
  host: string             # Required when enabled
  pathPrefix: string       # Default: ""
  pathType: string         # Default: "Prefix"
  tls:
    enabled: boolean       # Default: true
    secretName: string     # TLS secret name
  annotations:
    key: value
  labels:
    key: value
```

**Example**:

```yaml
spec:
  grafana:
    enabled: true
    replicas: 2
    version: "10.2.0"
    ingress:
      enabled: true
      className: nginx
      host: grafana.example.com
      pathPrefix: ""
      pathType: Prefix
      tls:
        enabled: true
        secretName: grafana-tls
      annotations:
        cert-manager.io/cluster-issuer: letsencrypt-prod
        nginx.ingress.kubernetes.io/force-ssl-redirect: "true"
```

**Validation**:
- `host` is **required** when `ingress.enabled` is `true`
- `pathPrefix` must start with `/` if provided
- `pathPrefix` must not end with `/`
- `pathType` must be one of: `Prefix`, `Exact`, `ImplementationSpecific`

**See**: [Grafana Component Guide](../user-guide/components/grafana.md)

---

## Gateway Configuration

### spec.gateway

**Type**: `GatewayConfig` (extends `ComponentConfig`)

API Gateway configuration (Traefik-based).

#### spec.gateway.mtls

**Type**: `object`

Mutual TLS configuration.

**Structure**:

```yaml
mtls:
  enabled: boolean                  # Default: false
  caSecretName: string             # CA certificate secret
  serverCertSecretName: string     # Server certificate secret
  clientAuth: string               # Default: "RequireAndVerifyClientCert"
```

**clientAuth Options**:
- `NoClientCert` - No client certificate required
- `RequestClientCert` - Request but don't require
- `RequireAnyClientCert` - Require any client cert
- `VerifyClientCertIfGiven` - Verify if provided
- `RequireAndVerifyClientCert` - Require and verify (default, most secure)

**Example**:

```yaml
spec:
  gateway:
    enabled: true
    replicas: 3
    mtls:
      enabled: true
      caSecretName: gateway-ca
      serverCertSecretName: gateway-server-cert
      clientAuth: RequireAndVerifyClientCert
```

#### spec.gateway.routing

**Type**: `object`

Routing configuration.

**Structure**:

```yaml
routing:
  enableCompression: boolean    # Default: true
  enableAccessLog: boolean      # Default: true
  enableMetrics: boolean        # Default: true
  rateLimit:
    enabled: boolean
    average: integer           # Requests per second
    burst: integer            # Burst capacity
    period: string            # Default: "1s"
  cors:
    enabled: boolean
    allowOrigins: [string]
    allowMethods: [string]    # Default: ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    allowHeaders: [string]
  timeout:
    read: string              # Default: "60s"
    write: string             # Default: "60s"
    idle: string              # Default: "180s"
```

**Example**:

```yaml
spec:
  gateway:
    routing:
      enableCompression: true
      enableAccessLog: true
      enableMetrics: true
      rateLimit:
        enabled: true
        average: 1000
        burst: 2000
      cors:
        enabled: true
        allowOrigins:
          - "https://grafana.example.com"
        allowMethods:
          - GET
          - POST
      timeout:
        read: "120s"
        write: "120s"
        idle: "300s"
```

#### spec.gateway.service

**Type**: `object`

Service configuration for the gateway.

**Structure**:

```yaml
service:
  type: string                      # Default: "LoadBalancer"
  annotations: map[string]string
  loadBalancerIP: string
  externalTrafficPolicy: string     # Default: "Cluster"
```

**Example**:

```yaml
spec:
  gateway:
    service:
      type: LoadBalancer
      loadBalancerIP: 10.0.0.100
      externalTrafficPolicy: Local
      annotations:
        service.beta.kubernetes.io/aws-load-balancer-type: nlb
```

#### spec.gateway.healthCheck

**Type**: `object`

Backend health check configuration.

**Structure**:

```yaml
healthCheck:
  enabled: boolean     # Default: true
  path: string        # Default: "/ready"
  interval: string    # Default: "10s"
  timeout: string     # Default: "3s"
```

#### spec.gateway.ingress

**Type**: `GatewayIngressConfig` (extends `IngressConfig`)

Ingress configuration for gateway. Same structure as `spec.grafana.ingress` but with `enabled: true` as default.

**Example**:

```yaml
spec:
  gateway:
    ingress:
      enabled: true     # Default true for gateway
      className: nginx
      host: gateway.example.com
      tls:
        enabled: true
        secretName: gateway-tls
```

**See**: [Gateway Component Guide](../user-guide/components/gateway.md)

---

## Consul Configuration

### spec.consul

**Type**: `ComponentConfig`

Consul service discovery and coordination.

**Example**:

```yaml
spec:
  consul:
    enabled: true
    replicas: 3  # Use odd numbers (1, 3, 5)
    version: "1.18.0"
    resources:
      requests:
        cpu: "100m"
        memory: "128Mi"
```

!!! tip "Replica Count"
    Always use an odd number of replicas (1, 3, 5) for proper consensus.

---

## MinIO Configuration

### spec.minio

**Type**: `MinIOConfig` (extends `ComponentConfig`)

MinIO S3-compatible storage (optional).

#### spec.minio.autoCreateBuckets

| Property | Value |
|----------|-------|
| Type | `boolean` |
| Required | No |
| Default | `true` |

**Description**: Automatically create S3 buckets for enabled components.

#### spec.minio.persistence

**Type**: `object`

Persistent storage configuration for MinIO.

**Structure**:

```yaml
persistence:
  enabled: boolean           # Default: false
  size: string              # Default: "10Gi"
  storageClass: string      # Optional, uses cluster default
  accessModes: [string]     # Default: ["ReadWriteOnce"]
```

**Example**:

```yaml
spec:
  minio:
    enabled: true
    replicas: 1
    version: "RELEASE.2024-01-16T16-07-38Z"
    autoCreateBuckets: true
    persistence:
      enabled: true
      size: 100Gi
      storageClass: fast-ssd
      accessModes:
        - ReadWriteOnce
    resources:
      requests:
        cpu: "500m"
        memory: "1Gi"
```

!!! note "MinIO Replicas"
    MinIO supports 1-5 replicas. For distributed mode, use 4 replicas minimum.

**See**: [MinIO Component Guide](../user-guide/components/minio.md)

---

## Status Subresource

The `status` subresource is managed by the operator.

### status.phase

| Property | Value |
|----------|-------|
| Type | `string` |
| Possible Values | See table below |

**Phases**:

| Phase | Description |
|-------|-------------|
| `Pending` | Resource created, deployment starting |
| `Deploying` | Components being deployed |
| `Running` | All components healthy |
| `Degraded` | Some components unhealthy |
| `Error` | Deployment failed or critical error |

### status.components

| Property | Value |
|----------|-------|
| Type | `map[string]string` |

**Description**: Map of component names to their status.

**Example**:

```yaml
status:
  components:
    mimir: Running
    loki: Running
    tempo: Running
    grafana: Running
    gateway: Running
    consul: Running
```

### status.message

| Property | Value |
|----------|-------|
| Type | `string` |

**Description**: Human-readable status message.

**Examples**:
- `"All components deployed successfully"`
- `"Waiting for Mimir to become ready"`
- `"Error: Failed to create MinIO bucket"`

### status.observedGeneration

| Property | Value |
|----------|-------|
| Type | `integer` |
| Default | `0` |

**Description**: Last observed spec generation. Used to track if the latest spec changes have been processed.

---

## Complete Examples

### Minimal Development

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: dev
  namespace: default
spec:
  namespace: oculus-dev
  
  storage:
    s3:
      endpoint: minio.oculus-dev.svc.cluster.local:9000
      bucketName: oculus-dev
      accessKeyId: minioadmin
      secretAccessKey: minioadmin
      forcePathStyle: true
  
  minio:
    enabled: true
    autoCreateBuckets: true
  
  mimir:
    enabled: true
    replicas: 1
  
  loki:
    enabled: true
    replicas: 1
  
  tempo:
    enabled: true
    replicas: 1
  
  grafana:
    enabled: true
    replicas: 1
  
  consul:
    enabled: true
    replicas: 1
```

### Production with HPA

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: production
  namespace: default
spec:
  namespace: oculus-prod
  
  multitenancy:
    enabled: true
    authEnabled: true
  
  storage:
    s3:
      endpoint: s3.amazonaws.com
      region: us-west-2
      accessKeyId: ${AWS_ACCESS_KEY_ID}
      secretAccessKey: ${AWS_SECRET_ACCESS_KEY}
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
      targetMemoryUtilization: 80
  
  loki:
    enabled: true
    replicas: 3
    version: "2.9.0"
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
  
  tempo:
    enabled: true
    replicas: 3
    version: "2.3.0"
    resources:
      requests:
        cpu: "500m"
        memory: "1Gi"
      limits:
        cpu: "2"
        memory: "4Gi"
  
  grafana:
    enabled: true
    replicas: 2
    version: "10.2.0"
    ingress:
      enabled: true
      className: nginx
      host: grafana.example.com
      tls:
        enabled: true
        secretName: grafana-tls
      annotations:
        cert-manager.io/cluster-issuer: letsencrypt-prod
  
  consul:
    enabled: true
    replicas: 3
  
  gateway:
    enabled: true
    replicas: 3
    version: "3.0"
    mtls:
      enabled: true
      caSecretName: gateway-ca
      serverCertSecretName: gateway-server-cert
    ingress:
      enabled: true
      className: nginx
      host: gateway.example.com
      tls:
        enabled: true
        secretName: gateway-tls
    routing:
      enableCompression: true
      enableAccessLog: true
      rateLimit:
        enabled: true
        average: 1000
        burst: 2000
  
  minio:
    enabled: false  # Using AWS S3
```

### Multi-region with Custom Buckets

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: multi-region
spec:
  namespace: oculus
  
  storage:
    s3:
      endpoint: s3.amazonaws.com
      region: us-east-1
      accessKeyId: ${AWS_ACCESS_KEY}
      secretAccessKey: ${AWS_SECRET_KEY}
      components:
        mimir:
          bucket: metrics-us-east-1
          region: us-east-1
        loki:
          bucket: logs-eu-west-1
          region: eu-west-1
          endpoint: s3.eu-west-1.amazonaws.com
        tempo:
          bucket: traces-ap-southeast-1
          region: ap-southeast-1
          endpoint: s3.ap-southeast-1.amazonaws.com
  
  # Components use their respective buckets
  mimir:
    enabled: true
  loki:
    enabled: true
  tempo:
    enabled: true
```

---

## Field Reference Summary

### Top-Level Fields

| Field | Type | Required | Default |
|-------|------|----------|---------|
| `spec.namespace` | string | No | `"oculus"` |
| `spec.useDynamicGeneration` | boolean | No | `true` |

### Storage Fields

| Field | Type | Required | Default |
|-------|------|----------|---------|
| `spec.storage.backend` | string | No | `"s3"` |
| `spec.storage.s3.endpoint` | string | **Yes** | - |
| `spec.storage.s3.region` | string | No | `"us-east-1"` |
| `spec.storage.s3.bucketName` | string | No | - |
| `spec.storage.s3.accessKeyId` | string | No | - |
| `spec.storage.s3.secretAccessKey` | string | No | - |
| `spec.storage.s3.forcePathStyle` | boolean | No | `false` |

### Component Fields (applies to all)

| Field | Type | Required | Default |
|-------|------|----------|---------|
| `spec.<component>.enabled` | boolean | No | `true` (MinIO: `false`) |
| `spec.<component>.replicas` | integer | No | Varies |
| `spec.<component>.version` | string | No | Varies |
| `spec.<component>.resources.requests.cpu` | string | No | - |
| `spec.<component>.resources.requests.memory` | string | No | - |
| `spec.<component>.resources.limits.cpu` | string | No | - |
| `spec.<component>.resources.limits.memory` | string | No | - |
| `spec.<component>.hpa.enabled` | boolean | No | `false` |
| `spec.<component>.hpa.minReplicas` | integer | No | `1` |
| `spec.<component>.hpa.maxReplicas` | integer | No | `10` |
| `spec.<component>.hpa.targetCpuUtilization` | integer | No | - |
| `spec.<component>.hpa.targetMemoryUtilization` | integer | No | - |

---

## Validation Rules

### Required Fields

- `spec.storage.s3.endpoint` - Must be provided

### At Least One Component

At least one observability component must be enabled:
- `mimir.enabled` OR
- `loki.enabled` OR
- `tempo.enabled` OR
- `grafana.enabled`

### Namespace Constraints

- Length: 1-63 characters
- Format: DNS-1123 label (lowercase alphanumeric + hyphens)

### Replica Constraints

- Range: 1-10 for most components
- Range: 1-5 for MinIO
- Consul: Use odd numbers (1, 3, 5) for proper consensus

### Ingress Validation

- `host` is **required** when `ingress.enabled` is `true`
- `pathPrefix` must start with `/` if not empty
- `pathPrefix` must not end with `/`

---

## Next Steps

- :material-account-group: [Tenant Reference](tenant.md) - Tenant CRD API
- :material-book: [User Guide](../user-guide/index.md) - Usage examples
- :material-cog: [Configuration Guide](../user-guide/configuration.md) - Configuration examples
- :material-school: [Developer Guide](../developer-guide/index.md) - Operator internals

