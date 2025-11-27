# User Guide

Welcome to the Oculus Operator user guide. This section provides everything you need to install, configure, and operate an Oculus observability platform.

## Getting Started

New to Oculus? Start here:

<div class="grid cards" markdown>

-   :material-download:{ .lg .middle } __Installation__

    ---

    Install the Oculus Operator in your Kubernetes cluster

    [:octicons-arrow-right-24: Install Operator](installation.md)

-   :material-rocket-launch:{ .lg .middle } __Quickstart__

    ---

    Deploy your first platform in minutes

    [:octicons-arrow-right-24: Get Started](quickstart.md)

-   :material-cog:{ .lg .middle } __Configuration__

    ---

    Configure all aspects of your platform

    [:octicons-arrow-right-24: Configure](configuration.md)

</div>

## Platform Components

Oculus deploys and manages multiple components:

<div class="grid cards" markdown>

-   :material-chart-line: __Mimir__

    ---

    Scalable metrics storage (Prometheus-compatible)

    [:octicons-arrow-right-24: Learn More](components/mimir.md)

-   :material-text-box: __Loki__

    ---

    Cost-effective log aggregation

    [:octicons-arrow-right-24: Learn More](components/loki.md)

-   :material-graphql: __Tempo__

    ---

    Distributed tracing backend

    [:octicons-arrow-right-24: Learn More](components/tempo.md)

-   :material-chart-areaspline: __Grafana__

    ---

    Visualization and dashboards

    [:octicons-arrow-right-24: Learn More](components/grafana.md)

-   :material-gate: __Gateway__

    ---

    Unified ingestion endpoint

    [:octicons-arrow-right-24: Learn More](components/gateway.md)

-   :material-database: __MinIO__

    ---

    Optional local S3 storage

    [:octicons-arrow-right-24: Learn More](components/minio.md)

</div>

## Core Topics

### Storage

Learn about configuring object storage for your observability data:

- [Storage Overview](storage.md) - S3 configuration options
- [MinIO Setup](components/minio.md) - Local storage for development
- [Cloud Providers](storage.md#cloud-provider-configuration) - AWS, GCP, Azure

### Multi-tenancy

Isolate data between teams, environments, or customers:

- [Multitenancy Guide](multitenancy.md) - Enable tenant isolation
- [Creating Tenants](multitenancy.md#creating-tenants) - Tenant management
- [Tenant Limits](multitenancy.md#tenant-limits) - Resource quotas

### Components

Deep dive into each component:

- [Components Overview](components/index.md) - Architecture and data flow
- [Mimir](components/mimir.md) - Metrics storage and querying
- [Loki](components/loki.md) - Log aggregation and search
- [Tempo](components/tempo.md) - Distributed tracing
- [Grafana](components/grafana.md) - Visualization
- [Gateway](components/gateway.md) - Entry point and routing
- [MinIO](components/minio.md) - S3-compatible storage

## Configuration Examples

### Minimal Development Setup

Perfect for local testing:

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

### Production Setup

High availability configuration:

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
      accessKeyId: YOUR_KEY
      secretAccessKey: YOUR_SECRET
      components:
        mimir:
          bucket: prod-metrics
        loki:
          bucket: prod-logs
        tempo:
          bucket: prod-traces
  
  multitenancy:
    enabled: true
    authEnabled: true
  
  mimir:
    enabled: true
    replicas: 5
    hpa:
      enabled: true
      minReplicas: 5
      maxReplicas: 15
      targetCpuUtilization: 70
    resources:
      requests:
        cpu: 1000m
        memory: 2Gi
      limits:
        cpu: 4000m
        memory: 8Gi
  
  loki:
    enabled: true
    replicas: 3
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 10
      targetCpuUtilization: 70
    resources:
      requests:
        cpu: 500m
        memory: 1Gi
      limits:
        cpu: 2000m
        memory: 4Gi
  
  tempo:
    enabled: true
    replicas: 3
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
```

## Common Tasks

### Sending Data

How to send metrics, logs, and traces to Oculus:

- **Metrics**: Use Prometheus remote write to `/prometheus/api/v1/push`
- **Logs**: Use Loki API to `/loki/api/v1/push`
- **Traces**: Use OTLP to gateway gRPC endpoint

See [Quickstart](quickstart.md#step-4-send-test-data) for examples.

### Querying Data

Access your observability data:

- **Grafana UI**: Port-forward or configure ingress
- **Direct API**: Query components directly via gateway
- **CLI Tools**: Use promtool, logcli, etc.

See component guides for query examples.

### Scaling

Scale your platform as data volume grows:

- **Vertical**: Increase resources per replica
- **Horizontal**: Add more replicas
- **Auto-scaling**: Enable HPA for automatic scaling

See [Configuration Guide](configuration.md) for details.

## Troubleshooting

Having issues? Check the troubleshooting guide:

- [Troubleshooting Guide](troubleshooting.md) - Common issues and solutions
- [Operator Issues](troubleshooting.md#operator-issues) - Operator problems
- [Component Issues](troubleshooting.md#component-issues) - Pod problems
- [Storage Issues](troubleshooting.md#storage-issues) - S3/MinIO problems
- [Query Issues](troubleshooting.md#query-issues) - Performance problems

## Best Practices

### Production Deployments

1. **High Availability**: Run multiple replicas of all components
2. **Resource Limits**: Set appropriate CPU and memory limits
3. **Auto-scaling**: Enable HPA for dynamic scaling
4. **Monitoring**: Monitor the platform itself
5. **Backup**: Regular backups of configuration and S3 data

### Security

1. **mTLS**: Enable mutual TLS for gateway
2. **Secrets**: Use Kubernetes secrets or external secret managers
3. **RBAC**: Implement proper role-based access control
4. **Network Policies**: Restrict network traffic
5. **Auditing**: Enable audit logging

### Cost Optimization

1. **Retention Policies**: Implement S3 lifecycle policies
2. **Per-Component Buckets**: Better cost tracking
3. **Resource Sizing**: Right-size component resources
4. **Storage Classes**: Use appropriate S3 storage classes
5. **Cardinality Control**: Monitor and control metric cardinality

## What's Next?

<div class="grid cards" markdown>

-   :material-school:{ .lg .middle } __Learn the Architecture__

    ---

    Understand how Oculus works

    [:octicons-arrow-right-24: Developer Guide](../developer-guide/index.md)

-   :material-api:{ .lg .middle } __API Reference__

    ---

    Detailed CRD specifications

    [:octicons-arrow-right-24: API Docs](../api-reference/index.md)

-   :material-github:{ .lg .middle } __Contribute__

    ---

    Help improve Oculus

    [:octicons-arrow-right-24: Contributing](../developer-guide/contributing.md)

</div>

## Resources

- :material-book: [Full Documentation](../index.md)
- :material-github: [GitHub Repository](https://github.com/oculus/oculus-operator)
- :material-chat: [Community Support](https://oculus.io/community)
- :material-file-document: [Release Notes](https://github.com/oculus/oculus-operator/releases)
