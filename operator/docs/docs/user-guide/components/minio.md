# MinIO

MinIO provides S3-compatible object storage for development and on-premise deployments.

## Overview

MinIO is an optional component that provides local S3-compatible storage. It's perfect for development, testing, and on-premise deployments where cloud object storage is not available or desired.

### Key Features

- **S3 Compatible**: Drop-in replacement for AWS S3
- **High Performance**: Optimized for throughput
- **Auto-bucket Creation**: Automatically creates buckets for components
- **Persistent Storage**: Optional persistent volumes
- **Easy Setup**: No external dependencies

!!! warning "Production Use"
    While MinIO is suitable for small to medium production deployments, large-scale
    production environments should consider using managed S3 services (AWS S3,
    Google Cloud Storage, etc.) for better scalability and durability.

## Configuration

### Basic Configuration

```yaml
spec:
  minio:
    enabled: true
    replicas: 1
    autoCreateBuckets: true
```

### Production Configuration

```yaml
spec:
  minio:
    enabled: true
    replicas: 1  # 1-5 supported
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
        cpu: 500m
        memory: 1Gi
      limits:
        cpu: 2000m
        memory: 4Gi
```

### S3 Configuration

When MinIO is enabled, configure storage to use it:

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
```

## Auto-bucket Creation

When `autoCreateBuckets: true`, MinIO automatically creates buckets for enabled components:

```yaml
spec:
  minio:
    autoCreateBuckets: true  # Creates buckets automatically
  
  mimir:
    enabled: true  # Bucket: oculus-mimir
  
  loki:
    enabled: true  # Bucket: oculus-loki
  
  tempo:
    enabled: true  # Bucket: oculus-tempo
```

Or use per-component buckets:

```yaml
spec:
  storage:
    s3:
      components:
        mimir:
          bucket: metrics-prod
        loki:
          bucket: logs-prod
        tempo:
          bucket: traces-prod
  
  minio:
    autoCreateBuckets: true  # Creates metrics-prod, logs-prod, traces-prod
```

## Persistence

### Enable Persistent Storage

```yaml
spec:
  minio:
    persistence:
      enabled: true
      size: 100Gi
      storageClass: standard
      accessModes:
        - ReadWriteOnce
```

!!! tip "Storage Class"
    Use fast storage (SSD) for better performance. MinIO benefits significantly
    from fast storage.

### Without Persistence

For testing and development:

```yaml
spec:
  minio:
    persistence:
      enabled: false
```

!!! danger "Data Loss"
    Without persistence, all data is lost if the MinIO pod is recreated!

## Accessing MinIO

### Console Access

Port forward to MinIO console:

```bash
kubectl port-forward -n oculus svc/minio 9001:9001
```

Open [http://localhost:9001](http://localhost:9001)

Default credentials:
- **Username**: `minioadmin`
- **Password**: `minioadmin`

### Using MinIO Client (mc)

```bash
# Install mc
wget https://dl.min.io/client/mc/release/linux-amd64/mc
chmod +x mc
sudo mv mc /usr/local/bin/

# Configure mc
kubectl port-forward -n oculus svc/minio 9000:9000

mc alias set oculus http://localhost:9000 minioadmin minioadmin

# List buckets
mc ls oculus

# List objects
mc ls oculus/oculus-mimir

# Upload file
mc cp file.txt oculus/oculus-mimir/

# Download file
mc cp oculus/oculus-mimir/file.txt .
```

### Using AWS CLI

```bash
# Configure AWS CLI
export AWS_ACCESS_KEY_ID=minioadmin
export AWS_SECRET_ACCESS_KEY=minioadmin
export AWS_ENDPOINT_URL=http://localhost:9000

kubectl port-forward -n oculus svc/minio 9000:9000

# List buckets
aws --endpoint-url $AWS_ENDPOINT_URL s3 ls

# List objects
aws --endpoint-url $AWS_ENDPOINT_URL s3 ls s3://oculus-mimir/

# Upload file
aws --endpoint-url $AWS_ENDPOINT_URL s3 cp file.txt s3://oculus-mimir/

# Download file
aws --endpoint-url $AWS_ENDPOINT_URL s3 cp s3://oculus-mimir/file.txt .
```

## Storage Management

### Check Storage Usage

```bash
# Using mc
mc du oculus/oculus-mimir
mc du oculus/oculus-loki
mc du oculus/oculus-tempo

# Using kubectl
kubectl exec -n oculus minio-0 -- df -h /data
```

### Bucket Lifecycle Policies

Configure retention policies:

```bash
# Set lifecycle policy to delete objects older than 30 days
cat > lifecycle.json <<EOF
{
  "Rules": [
    {
      "ID": "DeleteOldObjects",
      "Status": "Enabled",
      "Expiration": {
        "Days": 30
      }
    }
  ]
}
EOF

mc ilm import oculus/oculus-logs < lifecycle.json
```

## Monitoring MinIO

### MinIO Metrics

```promql
# Storage usage
minio_bucket_usage_total_bytes

# Request rate
rate(minio_s3_requests_total[5m])

# Error rate
rate(minio_s3_errors_total[5m])

# Network throughput
rate(minio_s3_traffic_sent_bytes[5m])
rate(minio_s3_traffic_received_bytes[5m])
```

### Health Checks

```bash
# Check health
kubectl exec -n oculus minio-0 -- mc admin info local

# Check cluster status
kubectl exec -n oculus minio-0 -- mc admin health local
```

## Troubleshooting

### Pod Not Starting

**Check storage**:
```bash
# Verify PVC is bound
kubectl get pvc -n oculus

# Check PVC events
kubectl describe pvc -n oculus minio-pvc
```

**Check logs**:
```bash
kubectl logs -n oculus minio-0
```

### Out of Storage Space

**Check usage**:
```bash
kubectl exec -n oculus minio-0 -- df -h /data
```

**Solutions**:
1. Increase PVC size (if storage class supports it)
2. Implement lifecycle policies
3. Delete old data
4. Add more replicas (distributed mode)

### Connection Issues

**Test connectivity**:
```bash
# From another pod
kubectl run -it --rm debug --image=curlimages/curl --restart=Never -- \
  curl http://minio.oculus.svc.cluster.local:9000/minio/health/live
```

**Check service**:
```bash
kubectl get svc -n oculus minio
kubectl describe svc -n oculus minio
```

### Bucket Not Created

**Check logs**:
```bash
kubectl logs -n oculus-system -l app=oculus-operator | grep -i minio
```

**Manually create bucket**:
```bash
kubectl exec -n oculus minio-0 -- \
  mc mb local/my-bucket
```

## Performance Tuning

### Resource Allocation

```yaml
spec:
  minio:
    resources:
      requests:
        cpu: 1000m
        memory: 2Gi
      limits:
        cpu: 4000m
        memory: 8Gi
```

### Storage Class

Use fast storage for better performance:

```yaml
spec:
  minio:
    persistence:
      storageClass: fast-ssd  # or premium-ssd, gp3, etc.
```

### Multiple Replicas

MinIO supports distributed mode with multiple replicas:

```yaml
spec:
  minio:
    replicas: 4  # Must be 1, 2, 4, or 8
    persistence:
      enabled: true
      size: 100Gi
```

!!! info "Distributed Mode"
    Distributed mode provides better performance and redundancy but requires
    multiple replicas and persistent storage.

## Backup and Recovery

### Backup MinIO Data

```bash
# Using mc mirror
mc mirror oculus/oculus-mimir /backup/mimir

# Using mc copy
mc cp --recursive oculus/oculus-loki /backup/loki
```

### Restore MinIO Data

```bash
# Using mc mirror
mc mirror /backup/mimir oculus/oculus-mimir

# Using mc copy
mc cp --recursive /backup/loki/ oculus/oculus-loki/
```

### Snapshot PVC

```bash
# Create VolumeSnapshot (if supported by storage class)
kubectl create -f - <<EOF
apiVersion: snapshot.storage.k8s.io/v1
kind: VolumeSnapshot
metadata:
  name: minio-snapshot
  namespace: oculus
spec:
  source:
    persistentVolumeClaimName: minio-pvc
EOF
```

## Migration to External S3

To migrate from MinIO to external S3:

1. **Configure external S3**:
```yaml
spec:
  storage:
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
```

2. **Sync data** (if needed):
```bash
# Install mc
mc alias set source http://minio.oculus.svc.cluster.local:9000 minioadmin minioadmin
mc alias set dest https://s3.amazonaws.com YOUR_KEY YOUR_SECRET

# Mirror buckets
mc mirror source/oculus-mimir dest/prod-metrics
mc mirror source/oculus-loki dest/prod-logs
mc mirror source/oculus-tempo dest/prod-traces
```

3. **Update platform**:
```bash
kubectl apply -f platform-config.yaml
```

4. **Disable MinIO**:
```yaml
spec:
  minio:
    enabled: false
```

## Best Practices

### Development

1. **Disable persistence**: Faster pod startup
2. **Use minimal resources**: Save cluster resources
3. **Single replica**: Simplest configuration

```yaml
spec:
  minio:
    enabled: true
    replicas: 1
    persistence:
      enabled: false
    resources:
      requests:
        cpu: 200m
        memory: 512Mi
```

### Production

1. **Enable persistence**: Prevent data loss
2. **Use fast storage**: Better performance
3. **Set resource limits**: Ensure stability
4. **Implement lifecycle policies**: Manage retention
5. **Regular backups**: Disaster recovery

```yaml
spec:
  minio:
    enabled: true
    replicas: 1
    autoCreateBuckets: true
    persistence:
      enabled: true
      size: 500Gi
      storageClass: fast-ssd
    resources:
      requests:
        cpu: 1000m
        memory: 2Gi
      limits:
        cpu: 4000m
        memory: 8Gi
```

## Next Steps

- :material-database: [Storage Configuration](../storage.md) - Detailed storage guide
- :material-chart-line: [Configure Mimir](mimir.md) - Use MinIO for metrics
- :material-text-box: [Configure Loki](loki.md) - Use MinIO for logs
- :material-graphql: [Configure Tempo](tempo.md) - Use MinIO for traces

