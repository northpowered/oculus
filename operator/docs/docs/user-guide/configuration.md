# Configuration

Complete guide to configuring Oculus platforms and components.

## Overview

Oculus is configured through the `OculusPlatform` Custom Resource Definition (CRD). This guide covers all available configuration options with examples.

## OculusPlatform CRD Structure

The `OculusPlatform` CRD has the following top-level structure:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: <platform-name>
  namespace: <kubernetes-namespace>
spec:
  namespace: <target-namespace>      # Where components will be deployed
  storage:                            # Storage configuration (required)
  multitenancy:                       # Multitenancy settings
  mimir:                              # Mimir configuration
  loki:                               # Loki configuration
  tempo:                              # Tempo configuration
  grafana:                            # Grafana configuration
  consul:                             # Consul configuration
  gateway:                            # Gateway configuration
  minio:                              # MinIO configuration (optional)
```

## Storage Configuration

Storage configuration is **required** and defines where metrics, logs, and traces are stored.

### S3 Storage

```yaml
spec:
  storage:
    backend: s3
    s3:
      # S3 endpoint (required)
      endpoint: s3.amazonaws.com
      
      # S3 region (optional, default: us-east-1)
      region: us-east-1
      
      # Global bucket name (required if not using per-component buckets)
      bucketName: oculus-data
      
      # S3 credentials (required)
      accessKeyId: YOUR_ACCESS_KEY
      secretAccessKey: YOUR_SECRET_KEY
      
      # Force path-style addressing (required for MinIO)
      forcePathStyle: false  # Set to true for MinIO
```

### Per-Component Buckets

For better organization, use separate buckets for each component:

```yaml
spec:
  storage:
    backend: s3
    s3:
      endpoint: s3.amazonaws.com
      region: us-east-1
      accessKeyId: YOUR_ACCESS_KEY
      secretAccessKey: YOUR_SECRET_KEY
      
      # Per-component bucket configuration
      components:
        mimir:
          bucket: oculus-metrics
        loki:
          bucket: oculus-logs
        tempo:
          bucket: oculus-traces
```

!!! tip "Bucket Auto-creation"
    When using MinIO with `autoCreateBuckets: true`, buckets are automatically
    created for all enabled components.

### MinIO Storage

For development or on-premise deployments:

```yaml
spec:
  storage:
    backend: s3
    s3:
      endpoint: minio.oculus.svc.cluster.local:9000
      region: us-east-1
      bucketName: oculus-data
      accessKeyId: minioadmin
      secretAccessKey: minioadmin
      forcePathStyle: true  # Required for MinIO
  
  minio:
    enabled: true
    replicas: 1
    autoCreateBuckets: true
    persistence:
      enabled: true
      size: 100Gi
      storageClass: standard
```

## Multitenancy Configuration

Enable multitenancy for data isolation between teams or environments:

```yaml
spec:
  multitenancy:
    # Enable multitenancy (default: false)
    enabled: true
    
    # HTTP header for tenant identification (default: X-Scope-OrgID)
    tenantHeader: X-Scope-OrgID
    
    # Default tenant when header is not provided
    defaultTenant: default
    
    # Enable authentication (requires tenant to exist)
    authEnabled: true
```

!!! info "Tenant Management"
    Tenants are managed separately using the `Tenant` CRD.
    See the [Multitenancy Guide](multitenancy.md) for details.

## Component Configuration

All components share a common configuration structure:

### Common Component Options

```yaml
spec:
  <component>:
    # Enable/disable component (default: true except MinIO)
    enabled: true
    
    # Number of replicas (default: varies by component)
    replicas: 3
    
    # Component version/image tag (optional)
    version: "2.15.0"
    
    # Resource requests and limits
    resources:
      requests:
        cpu: 200m
        memory: 512Mi
      limits:
        cpu: 1000m
        memory: 2Gi
    
    # Horizontal Pod Autoscaler
    hpa:
      enabled: true
      minReplicas: 2
      maxReplicas: 10
      targetCpuUtilization: 70
      targetMemoryUtilization: 80
```

### Mimir Configuration

Grafana Mimir for metrics storage:

```yaml
spec:
  mimir:
    enabled: true
    replicas: 3
    version: "2.15.0"
    
    resources:
      requests:
        cpu: 500m
        memory: 1Gi
      limits:
        cpu: 2000m
        memory: 4Gi
    
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 10
      targetCpuUtilization: 75
```

!!! tip "Production Sizing"
    For high-volume metrics (>1M series):
    - **Replicas**: 5-10
    - **CPU**: 2-4 cores per replica
    - **Memory**: 4-8Gi per replica

### Loki Configuration

Grafana Loki for log aggregation:

```yaml
spec:
  loki:
    enabled: true
    replicas: 3
    version: "2.9.0"
    
    resources:
      requests:
        cpu: 300m
        memory: 768Mi
      limits:
        cpu: 1500m
        memory: 3Gi
    
    hpa:
      enabled: true
      minReplicas: 2
      maxReplicas: 8
      targetCpuUtilization: 70
```

### Tempo Configuration

Grafana Tempo for distributed tracing:

```yaml
spec:
  tempo:
    enabled: true
    replicas: 2
    version: "2.3.0"
    
    resources:
      requests:
        cpu: 200m
        memory: 512Mi
      limits:
        cpu: 1000m
        memory: 2Gi
```

### Grafana Configuration

Grafana for visualization:

```yaml
spec:
  grafana:
    enabled: true
    replicas: 2
    version: "10.2.0"
    
    resources:
      requests:
        cpu: 100m
        memory: 256Mi
      limits:
        cpu: 500m
        memory: 1Gi
    
    # Ingress configuration for external access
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
```

!!! info "Pre-configured Datasources"
    Grafana is automatically configured with datasources for Mimir, Loki, and Tempo.

### Consul Configuration

Consul for service coordination:

```yaml
spec:
  consul:
    enabled: true
    replicas: 3  # Recommended for HA
    version: "1.18.0"
    
    resources:
      requests:
        cpu: 100m
        memory: 128Mi
      limits:
        cpu: 500m
        memory: 512Mi
```

!!! warning "Consul Replica Count"
    Always use an odd number of replicas (1, 3, 5) for proper consensus.

### Gateway Configuration

Traefik-based API gateway:

```yaml
spec:
  gateway:
    enabled: true
    replicas: 2
    version: "v3.0"
    
    resources:
      requests:
        cpu: 100m
        memory: 128Mi
      limits:
        cpu: 500m
        memory: 512Mi
    
    # mTLS configuration
    mtls:
      enabled: true
      clientCertSecret: client-certs
      caCertSecret: ca-certs
    
    # Ingress for external access
    ingress:
      enabled: true
      className: nginx
      host: gateway.example.com
      tls:
        enabled: true
        secretName: gateway-tls
```

### MinIO Configuration

Optional built-in S3-compatible storage:

```yaml
spec:
  minio:
    enabled: true
    replicas: 1  # 1-5 supported
    version: "RELEASE.2024-01-16T16-07-38Z"
    
    # Automatically create buckets for enabled components
    autoCreateBuckets: true
    
    # Persistent storage
    persistence:
      enabled: true
      size: 100Gi
      storageClass: fast-ssd
      accessModes:
        - ReadWriteOnce
    
    resources:
      requests:
        cpu: 200m
        memory: 512Mi
      limits:
        cpu: 1000m
        memory: 2Gi
```

!!! warning "MinIO for Production"
    Built-in MinIO is suitable for development and small deployments.
    For production, use external S3-compatible storage (AWS S3, Google Cloud Storage, etc.).

## Complete Configuration Examples

### Minimal Development Setup

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: dev
  namespace: default
spec:
  namespace: oculus-dev
  
  storage:
    backend: s3
    s3:
      endpoint: minio.oculus-dev.svc.cluster.local:9000
      region: us-east-1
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

### Production Setup with HPA

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: production
  namespace: default
spec:
  namespace: oculus-prod
  
  storage:
    backend: s3
    s3:
      endpoint: s3.amazonaws.com
      region: us-east-1
      accessKeyId: YOUR_ACCESS_KEY
      secretAccessKey: YOUR_SECRET_KEY
      components:
        mimir:
          bucket: prod-metrics
        loki:
          bucket: prod-logs
        tempo:
          bucket: prod-traces
  
  multitenancy:
    enabled: true
    defaultTenant: default
    authEnabled: true
  
  mimir:
    enabled: true
    replicas: 5
    version: "2.15.0"
    resources:
      requests:
        cpu: 1000m
        memory: 2Gi
      limits:
        cpu: 4000m
        memory: 8Gi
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
        cpu: 500m
        memory: 1Gi
      limits:
        cpu: 2000m
        memory: 4Gi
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
        cpu: 500m
        memory: 1Gi
      limits:
        cpu: 2000m
        memory: 4Gi
  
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
  
  consul:
    enabled: true
    replicas: 3
  
  gateway:
    enabled: true
    replicas: 3
    mtls:
      enabled: true
      clientCertSecret: gateway-client-certs
      caCertSecret: gateway-ca
    ingress:
      enabled: true
      className: nginx
      host: gateway.example.com
      tls:
        enabled: true
        secretName: gateway-tls
  
  minio:
    enabled: false  # Use external S3
```

## Updating Configuration

To update an existing platform:

```bash
# Edit the configuration
kubectl edit oculusplatform <platform-name>

# Or apply an updated YAML file
kubectl apply -f platform-config.yaml
```

The operator will detect changes and update components accordingly.

!!! warning "Rolling Updates"
    Configuration changes trigger rolling updates of affected components.
    This may cause brief service disruptions for stateful components.

## Configuration Best Practices

### Resource Planning

1. **Start small**: Begin with minimal resources and scale up based on metrics
2. **Enable HPA**: Use Horizontal Pod Autoscaling for dynamic scaling
3. **Set limits**: Always configure resource limits to prevent resource exhaustion
4. **Monitor**: Use Grafana dashboards to monitor resource usage

### High Availability

1. **Multiple replicas**: Run at least 2-3 replicas of each component
2. **Pod anti-affinity**: Spread replicas across nodes (configured automatically)
3. **Health checks**: Readiness and liveness probes are configured by default
4. **Backup**: Ensure S3 storage has proper backup and retention policies

### Security

1. **Use secrets**: Store S3 credentials in Kubernetes secrets
2. **Enable mTLS**: Configure mutual TLS for the gateway
3. **Network policies**: Implement network policies to restrict traffic
4. **RBAC**: Use role-based access control for platform management

### Performance

1. **Separate storage**: Use per-component S3 buckets for better organization
2. **SSD storage**: Use fast storage classes for MinIO persistence
3. **CPU affinity**: Consider node selectors for performance-critical components
4. **Caching**: Mimir and Loki include built-in caching layers

## Next Steps

- :material-database: [Storage Guide](storage.md) - Deep dive into storage configuration
- :material-account-multiple: [Multitenancy](multitenancy.md) - Configure tenant isolation
- :material-chart-line: [Component Guides](components/index.md) - Component-specific configuration
- :material-help-circle: [Troubleshooting](troubleshooting.md) - Common configuration issues

