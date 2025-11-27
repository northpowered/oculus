# Storage Configuration

Comprehensive guide to configuring storage for Oculus components.

## Overview

Oculus requires S3-compatible object storage for storing metrics, logs, and traces. This guide covers all storage configuration options, from local MinIO to cloud providers.

## Storage Architecture

```mermaid
graph TD
    A[Mimir] -->|Metrics Blocks| B[S3 Storage]
    C[Loki] -->|Log Chunks| B
    D[Tempo] -->|Trace Segments| B
    
    subgraph "Storage Options"
        E[AWS S3]
        F[Google Cloud Storage]
        G[MinIO Local]
        H[Azure Blob]
    end
    
    B --> E
    B --> F
    B --> G
    B --> H
```

Components store data in object storage:
- **Mimir**: Time-series blocks (compressed, immutable)
- **Loki**: Log chunks (compressed streams)
- **Tempo**: Trace segments (parquet format)

## Basic Storage Configuration

### Single Bucket

All components share one bucket:

```yaml
spec:
  storage:
    backend: s3
    s3:
      endpoint: s3.amazonaws.com
      region: us-east-1
      bucketName: oculus-data
      accessKeyId: YOUR_ACCESS_KEY
      secretAccessKey: YOUR_SECRET_KEY
```

### Per-Component Buckets

Separate buckets for better organization:

```yaml
spec:
  storage:
    backend: s3
    s3:
      endpoint: s3.amazonaws.com
      region: us-east-1
      accessKeyId: YOUR_ACCESS_KEY
      secretAccessKey: YOUR_SECRET_KEY
      
      components:
        mimir:
          bucket: company-metrics
        loki:
          bucket: company-logs
        tempo:
          bucket: company-traces
```

!!! tip "Bucket Organization"
    Per-component buckets provide better:
    
    - **Cost tracking**: See costs per data type
    - **Access control**: Different IAM policies
    - **Lifecycle policies**: Different retention periods
    - **Performance**: Avoid hotspots

## Cloud Provider Configuration

### AWS S3

```yaml
spec:
  storage:
    backend: s3
    s3:
      endpoint: s3.amazonaws.com
      region: us-east-1
      bucketName: my-oculus-bucket
      accessKeyId: AKIAIOSFODNN7EXAMPLE
      secretAccessKey: wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
      forcePathStyle: false
```

**IAM Policy** (minimum required):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:ListBucket",
        "s3:GetBucketLocation"
      ],
      "Resource": "arn:aws:s3:::my-oculus-bucket"
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:DeleteObject"
      ],
      "Resource": "arn:aws:s3:::my-oculus-bucket/*"
    }
  ]
}
```

### Google Cloud Storage

```yaml
spec:
  storage:
    backend: s3
    s3:
      endpoint: storage.googleapis.com
      region: us-central1
      bucketName: my-oculus-bucket
      accessKeyId: GOOGTS7C7FFRXAMPLEACCESSKEY
      secretAccessKey: bGoa+V7g/yqDXvKRqq+JTFn4uQZbPiQJoEXAMPLE
      forcePathStyle: false
```

**Create HMAC keys**:

```bash
# Create service account
gcloud iam service-accounts create oculus-storage

# Grant storage permissions
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:oculus-storage@PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/storage.objectAdmin"

# Create HMAC key
gcloud storage hmac create oculus-storage@PROJECT_ID.iam.gserviceaccount.com
```

### Azure Blob Storage

Azure Blob Storage with S3-compatible endpoint:

```yaml
spec:
  storage:
    backend: s3
    s3:
      endpoint: ACCOUNT.blob.core.windows.net
      region: us-east-1  # Not used but required
      bucketName: my-oculus-container
      accessKeyId: ACCOUNT_NAME
      secretAccessKey: ACCOUNT_KEY
      forcePathStyle: true
```

### MinIO (Local/On-Premise)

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
      storageClass: fast-ssd
```

## Advanced Configuration

### Per-Component Override

Override settings for specific components:

```yaml
spec:
  storage:
    backend: s3
    s3:
      # Global defaults
      endpoint: s3.amazonaws.com
      region: us-east-1
      accessKeyId: GLOBAL_KEY
      secretAccessKey: GLOBAL_SECRET
      
      components:
        mimir:
          bucket: metrics-bucket
          region: us-west-2  # Different region
        
        loki:
          bucket: logs-bucket
          endpoint: s3.eu-west-1.amazonaws.com  # Different endpoint
          region: eu-west-1
        
        tempo:
          bucket: traces-bucket
          # Uses global settings
```

### Using Kubernetes Secrets

Store credentials in Kubernetes secrets:

```bash
kubectl create secret generic s3-credentials \
  -n oculus \
  --from-literal=accessKeyId=YOUR_KEY \
  --from-literal=secretAccessKey=YOUR_SECRET
```

Reference in configuration:

```yaml
spec:
  storage:
    backend: s3
    s3:
      endpoint: s3.amazonaws.com
      region: us-east-1
      bucketName: oculus-data
      accessKeyId: ${S3_ACCESS_KEY}
      secretAccessKey: ${S3_SECRET_KEY}
```

!!! warning "Secret Management"
    In production, use external secret managers (AWS Secrets Manager,
    HashiCorp Vault, etc.) instead of plain Kubernetes secrets.

## Bucket Lifecycle Policies

Configure data retention using S3 lifecycle policies:

### AWS S3 Lifecycle

```json
{
  "Rules": [
    {
      "Id": "DeleteOldMetrics",
      "Status": "Enabled",
      "Filter": {
        "Prefix": ""
      },
      "Transitions": [
        {
          "Days": 90,
          "StorageClass": "STANDARD_IA"
        },
        {
          "Days": 180,
          "StorageClass": "GLACIER"
        }
      ],
      "Expiration": {
        "Days": 365
      }
    }
  ]
}
```

Apply with AWS CLI:

```bash
aws s3api put-bucket-lifecycle-configuration \
  --bucket my-oculus-bucket \
  --lifecycle-configuration file://lifecycle.json
```

### Recommended Retention

| Data Type | Hot Storage | Cold Storage | Total Retention |
|-----------|-------------|--------------|-----------------|
| **Metrics** | 90 days | 1 year | 1+ years |
| **Logs** | 30 days | 90 days | 3-6 months |
| **Traces** | 7 days | - | 7-30 days |

## Storage Monitoring

### Storage Usage

```promql
# Mimir storage usage
sum(mimir_ingester_tsdb_storage_blocks_bytes)

# Loki storage usage
sum(loki_ingester_chunks_stored_total)

# Tempo storage usage
sum(tempo_ingester_bytes_ingested_total)
```

### Storage Operations

```promql
# S3 write operations
rate(mimir_s3_request_duration_seconds_count{operation="PutObject"}[5m])

# S3 read operations
rate(mimir_s3_request_duration_seconds_count{operation="GetObject"}[5m])

# S3 errors
rate(mimir_s3_request_duration_seconds_count{status_code!~"2.."}[5m])
```

### Cost Estimation

```bash
# Using AWS CLI
aws s3 ls s3://my-bucket --recursive --human-readable --summarize

# Using mc (MinIO client)
mc du oculus/oculus-data
```

## Performance Optimization

### Storage Class Selection

| Storage Class | Use Case | Cost | Performance |
|---------------|----------|------|-------------|
| **Standard** | Hot data, frequent access | High | High |
| **Infrequent Access** | Warm data, occasional access | Medium | Medium |
| **Glacier** | Cold data, rare access | Low | Low |

### Compression

All components use compression:
- **Mimir**: ~10:1 compression ratio
- **Loki**: ~10:1 compression ratio
- **Tempo**: ~5:1 compression ratio

### Parallel Uploads

Components automatically use parallel uploads for better performance.

## Backup and Disaster Recovery

### Backup Strategies

**1. S3 Versioning**:

```bash
# Enable versioning
aws s3api put-bucket-versioning \
  --bucket my-oculus-bucket \
  --versioning-configuration Status=Enabled
```

**2. Cross-Region Replication**:

```json
{
  "Rules": [{
    "Status": "Enabled",
    "Priority": 1,
    "Filter": {},
    "Destination": {
      "Bucket": "arn:aws:s3:::my-oculus-bucket-backup",
      "ReplicationTime": {
        "Status": "Enabled",
        "Time": {
          "Minutes": 15
        }
      }
    }
  }]
}
```

**3. Regular Snapshots**:

```bash
# Sync to backup bucket
aws s3 sync s3://my-oculus-bucket s3://my-oculus-backup --storage-class GLACIER
```

### Disaster Recovery

**Recovery Time Objective (RTO)**: Time to restore service
**Recovery Point Objective (RPO)**: Acceptable data loss

Typical values:
- **RTO**: 1-4 hours (recreate cluster, restore config)
- **RPO**: 0-5 minutes (data already in S3)

## Troubleshooting

### Connection Errors

**Test connectivity**:

```bash
# Using AWS CLI
aws s3 ls s3://my-bucket --endpoint-url https://s3.amazonaws.com

# Using mc
mc alias set test https://s3.amazonaws.com ACCESS_KEY SECRET_KEY
mc ls test/my-bucket
```

**Common issues**:
- Invalid credentials
- Network policies blocking access
- Incorrect endpoint URL
- Bucket doesn't exist

### Permission Errors

**Check IAM permissions**:

```bash
# Test bucket access
aws s3 ls s3://my-bucket

# Test object operations
echo "test" > test.txt
aws s3 cp test.txt s3://my-bucket/
aws s3 rm s3://my-bucket/test.txt
```

**Check component logs**:

```bash
kubectl logs -n oculus -l app=mimir | grep -i s3
kubectl logs -n oculus -l app=loki | grep -i s3
```

### High Costs

**Identify cost drivers**:

```bash
# Storage usage
aws s3 ls s3://my-bucket --recursive --summarize

# Request metrics
aws cloudwatch get-metric-statistics \
  --namespace AWS/S3 \
  --metric-name AllRequests \
  --dimensions Name=BucketName,Value=my-bucket \
  --start-time 2024-01-01T00:00:00Z \
  --end-time 2024-01-31T23:59:59Z \
  --period 86400 \
  --statistics Sum
```

**Optimization**:
1. Implement lifecycle policies
2. Use appropriate storage classes
3. Reduce retention periods
4. Enable compression (already enabled)

## Best Practices

### Security

1. **Use IAM roles**: Prefer IAM roles over access keys (AWS)
2. **Rotate credentials**: Regular credential rotation
3. **Encrypt at rest**: Enable bucket encryption
4. **Encrypt in transit**: Use HTTPS endpoints
5. **Least privilege**: Minimal required permissions

### Cost Optimization

1. **Lifecycle policies**: Move old data to cheaper storage
2. **Per-component buckets**: Better cost visibility
3. **Monitor usage**: Track storage growth
4. **Retention policies**: Delete old data
5. **Compression**: Enabled by default

### Performance

1. **Use regional endpoints**: Reduce latency
2. **Fast storage for MinIO**: Use SSD storage class
3. **Multiple replicas**: Distribute load
4. **Monitor metrics**: Watch for bottlenecks

### Reliability

1. **Enable versioning**: Protect against accidental deletion
2. **Cross-region replication**: Disaster recovery
3. **Regular backups**: Backup critical data
4. **Test recovery**: Regularly test restore procedures

## Next Steps

- :material-cog: [Configuration Guide](configuration.md) - Complete configuration
- :material-database: [MinIO Guide](components/minio.md) - Local storage setup
- :material-chart-line: [Mimir Configuration](components/mimir.md) - Metrics storage
- :material-text-box: [Loki Configuration](components/loki.md) - Log storage
- :material-graphql: [Tempo Configuration](components/tempo.md) - Trace storage

