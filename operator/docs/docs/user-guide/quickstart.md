# Quickstart Guide

Get your first Oculus observability platform up and running in minutes.

## Overview

This quickstart guide will walk you through:

1. Deploying a minimal Oculus platform with built-in MinIO
2. Verifying all components are running
3. Accessing the Grafana dashboard
4. Sending test metrics and logs

!!! tip "Prerequisites"
    Before starting, ensure you have [installed the Oculus Operator](installation.md).

## Step 1: Deploy a Platform

Create a minimal platform configuration using the built-in MinIO for storage:

```yaml title="oculus-quickstart.yaml"
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: quickstart
  namespace: default
spec:
  # Target namespace for platform components
  namespace: oculus-quickstart
  
  # Storage configuration using MinIO
  storage:
    backend: s3
    s3:
      endpoint: minio.oculus-quickstart.svc.cluster.local:9000
      region: us-east-1
      bucketName: oculus-data
      accessKeyId: minioadmin
      secretAccessKey: minioadmin
      forcePathStyle: true  # Required for MinIO
  
  # Enable MinIO for local storage
  minio:
    enabled: true
    replicas: 1
    autoCreateBuckets: true
    persistence:
      enabled: true
      size: 10Gi
  
  # Core observability components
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
  
  # Multitenancy configuration
  multitenancy:
    enabled: true
    defaultTenant: default
```

Apply the configuration:

```bash
kubectl apply -f oculus-quickstart.yaml
```

Expected output:
```
oculusplatform.oculus.io/quickstart created
```

## Step 2: Monitor Deployment

Watch the platform being deployed:

```bash
# Watch namespace creation and pods starting
kubectl get namespaces -w | grep oculus-quickstart

# Check all pods in the platform namespace
kubectl get pods -n oculus-quickstart
```

The deployment takes approximately 2-5 minutes. Wait until all pods are `Running`:

```bash
kubectl wait --for=condition=Ready pods --all \
  -n oculus-quickstart \
  --timeout=5m
```

Expected output:
```
NAME                                 READY   STATUS    RESTARTS   AGE
mimir-0                              1/1     Running   0          2m
loki-0                               1/1     Running   0          2m
tempo-0                              1/1     Running   0          2m
grafana-6b7f8d9c5-abc12              1/1     Running   0          2m
consul-0                             1/1     Running   0          2m
minio-0                              1/1     Running   0          3m
gateway-7c8f9d4b-xyz34               1/1     Running   0          2m
```

!!! tip "Check Operator Logs"
    If pods aren't starting, check the operator logs:
    ```bash
    kubectl logs -n oculus-system -l app=oculus-operator --tail=50
    ```

## Step 3: Access Grafana

### Port Forward to Grafana

```bash
kubectl port-forward -n oculus-quickstart svc/grafana 3000:3000
```

### Open in Browser

Navigate to [http://localhost:3000](http://localhost:3000)

Default credentials:
- **Username**: `admin`
- **Password**: `admin` (you'll be prompted to change it)

!!! info "Datasources Pre-configured"
    Grafana is automatically configured with datasources for:
    
    - **Mimir** (Prometheus) - Metrics
    - **Loki** - Logs
    - **Tempo** - Traces

## Step 4: Send Test Data

### Send Test Metrics

Use the Prometheus remote write endpoint to send metrics:

```bash
# Port forward to gateway
kubectl port-forward -n oculus-quickstart svc/gateway 8080:80
```

Send a test metric using curl:

```bash
cat <<EOF | curl -X POST http://localhost:8080/prometheus/api/v1/push \
  -H "Content-Type: application/x-protobuf" \
  -H "Content-Encoding: snappy" \
  -H "X-Prometheus-Remote-Write-Version: 0.1.0" \
  -H "X-Scope-OrgID: default" \
  --data-binary @-
{
  "timeseries": [
    {
      "labels": [
        {"name": "__name__", "value": "test_metric"},
        {"name": "job", "value": "quickstart"},
        {"name": "instance", "value": "test"}
      ],
      "samples": [
        {"value": 42, "timestamp": $(date +%s)000}
      ]
    }
  ]
}
EOF
```

### Send Test Logs

Use the Loki API to send logs:

```bash
curl -X POST http://localhost:8080/loki/api/v1/push \
  -H "Content-Type: application/json" \
  -H "X-Scope-OrgID: default" \
  -d '{
    "streams": [
      {
        "stream": {
          "job": "quickstart",
          "level": "info"
        },
        "values": [
          ["'$(date +%s)000000000'", "Hello from Oculus quickstart!"]
        ]
      }
    ]
  }'
```

### Verify in Grafana

1. **Open Grafana** at [http://localhost:3000](http://localhost:3000)
2. **Go to Explore** (compass icon in left sidebar)
3. **Select "Mimir" datasource** from dropdown
4. **Enter query**: `test_metric`
5. **Click "Run Query"** - you should see your test metric

For logs:
1. **Select "Loki" datasource**
2. **Enter query**: `{job="quickstart"}`
3. **Click "Run Query"** - you should see your test log

!!! success "Congratulations!"
    You now have a fully functional observability platform running!

## Step 5: Create a Tenant

Create an additional tenant for isolation:

```yaml title="tenant-dev.yaml"
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: development
  namespace: default
spec:
  tenantId: dev
  description: Development environment tenant
  limits:
    ingestionRate: 10000
    maxSeries: 50000
  labels:
    environment: development
```

Apply it:

```bash
kubectl apply -f tenant-dev.yaml
```

Now you can send data with `X-Scope-OrgID: dev` header to isolate it from the default tenant.

## Understanding Your Deployment

### Architecture

```mermaid
graph TD
    A[Alloy/Prometheus Agent] -->|Metrics| B[Gateway]
    A -->|Logs| B
    A -->|Traces| B
    B -->|Metrics| C[Mimir]
    B -->|Logs| D[Loki]
    B -->|Traces| E[Tempo]
    C --> F[MinIO S3 Storage]
    D --> F
    E --> F
    G[Grafana] -->|Query| C
    G -->|Query| D
    G -->|Query| E
    H[Consul] -.Coordination.-> C
    H -.Coordination.-> D
```

### Component Overview

| Component | Purpose | Port | Endpoint |
|-----------|---------|------|----------|
| **Gateway** | Unified entry point, routing, mTLS | 80 | `/prometheus`, `/loki`, `/tempo` |
| **Mimir** | Long-term metrics storage | 8080 | Queried via Gateway |
| **Loki** | Log aggregation | 3100 | Queried via Gateway |
| **Tempo** | Distributed tracing | 3200 | Queried via Gateway |
| **Grafana** | Visualization dashboard | 3000 | Direct access |
| **Consul** | Service coordination | 8500 | Internal only |
| **MinIO** | S3-compatible storage | 9000 | Internal only |

## Common Next Steps

### Configure Ingress

To access Grafana externally without port-forward:

```yaml
spec:
  grafana:
    ingress:
      enabled: true
      className: nginx
      host: grafana.example.com
      tls:
        enabled: true
        secretName: grafana-tls
```

### Enable HPA for Auto-scaling

```yaml
spec:
  mimir:
    hpa:
      enabled: true
      minReplicas: 1
      maxReplicas: 5
      targetCpuUtilization: 70
```

### Add Resource Limits

```yaml
spec:
  mimir:
    resources:
      requests:
        cpu: 200m
        memory: 512Mi
      limits:
        cpu: 1000m
        memory: 2Gi
```

## Cleanup

When you're done testing, remove the platform:

```bash
# Delete the platform (this will clean up all components)
kubectl delete oculusplatform quickstart

# The operator will automatically clean up the namespace
```

!!! info "Data Preservation"
    MinIO data is preserved if you enabled persistence. To completely remove it:
    ```bash
    kubectl delete pvc -n oculus-quickstart --all
    ```

## Troubleshooting

### Pods Not Starting

Check pod status and events:

```bash
kubectl get pods -n oculus-quickstart
kubectl describe pod <pod-name> -n oculus-quickstart
```

### MinIO Connection Issues

Verify MinIO is accessible:

```bash
kubectl exec -n oculus-quickstart minio-0 -- mc alias set local \
  http://localhost:9000 minioadmin minioadmin

kubectl exec -n oculus-quickstart minio-0 -- mc ls local
```

### Gateway Not Routing

Check gateway logs:

```bash
kubectl logs -n oculus-quickstart -l app=gateway --tail=50
```

### Grafana Datasources Not Working

Verify datasource configuration:

```bash
kubectl exec -n oculus-quickstart deployment/grafana -- \
  grafana-cli admin reset-admin-password admin
```

## Next Steps

Now that you have a working platform:

- :material-cog: [Configure Components](configuration.md) - Learn about all configuration options
- :material-database: [Storage Configuration](storage.md) - Use external S3 storage
- :material-account-multiple: [Multitenancy](multitenancy.md) - Set up tenant isolation
- :material-chart-line: [Component Guides](components/index.md) - Deep dive into each component

