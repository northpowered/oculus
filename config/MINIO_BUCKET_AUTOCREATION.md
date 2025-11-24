# MinIO Bucket Auto-Creation

## Overview

The Oculus operator can automatically create S3 buckets in MinIO for enabled observability components (Mimir, Loki, Tempo). This eliminates the manual step of creating buckets before deploying the platform.

## How It Works

When `autoCreateBuckets` is enabled (default: `true`), the operator creates a Kubernetes Job that:

1. **Waits for MinIO to be ready** - Retries connection until MinIO API is available
2. **Configures MinIO client** - Sets up `mc` (MinIO client) with credentials
3. **Creates buckets** - Creates buckets for each enabled component
4. **Idempotent operation** - Only creates buckets if they don't already exist
5. **Auto-cleanup** - Job is automatically deleted 10 minutes after completion

## Configuration

### Enable Auto-Creation (Default)

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-prod
spec:
  namespace: oculus-prod
  minio:
    enabled: true
    autoCreateBuckets: true  # Default: true
```

### Disable Auto-Creation

```yaml
spec:
  minio:
    enabled: true
    autoCreateBuckets: false  # Manual bucket creation required
```

## Bucket Names

Buckets are created based on enabled components:

| Component | Default Bucket Name | Created When |
|-----------|---------------------|--------------|
| **Mimir** | `mimir-data` | `spec.mimir.enabled: true` |
| **Loki** | `loki-data` | `spec.loki.enabled: true` |
| **Tempo** | `tempo-data` | `spec.tempo.enabled: true` |

### Custom Bucket Names

You can override default bucket names using per-component S3 configuration:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-prod
spec:
  storage:
    backend: s3
    s3:
      endpoint: minio.oculus-prod.svc.cluster.local:9000
      region: us-east-1
      forcePathStyle: true
      components:
        mimir:
          bucket: custom-mimir-bucket
        loki:
          bucket: custom-loki-bucket
        tempo:
          bucket: custom-tempo-bucket
  minio:
    enabled: true
    autoCreateBuckets: true  # Will create custom-named buckets
```

## Complete Example

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-prod
spec:
  namespace: oculus-prod
  
  # Storage configuration
  storage:
    backend: s3
    s3:
      endpoint: minio.oculus-prod.svc.cluster.local:9000
      region: us-east-1
      accessKeyId: minioadmin
      secretAccessKey: minioadmin
      forcePathStyle: true
  
  # MinIO configuration with auto-bucket creation
  minio:
    enabled: true
    replicas: 1
    autoCreateBuckets: true  # Enable auto-creation
    persistence:
      enabled: true
      size: "100Gi"
  
  # Enabled components (buckets will be created for these)
  mimir:
    enabled: true
    replicas: 1
  
  loki:
    enabled: true
    replicas: 1
  
  tempo:
    enabled: true
    replicas: 1
```

**Result:** The operator will automatically create:
- `mimir-data` bucket
- `loki-data` bucket
- `tempo-data` bucket

## Job Details

### Job Specification

The bucket creation job has the following characteristics:

- **Name:** `minio-create-buckets`
- **Image:** `minio/mc:latest` (MinIO Client)
- **Restart Policy:** `OnFailure`
- **Backoff Limit:** 5 retries
- **Active Deadline:** 5 minutes (timeout)
- **TTL After Finished:** 600 seconds (10 minutes)

### Job Lifecycle

1. **Job Created** - When OculusPlatform is deployed/updated
2. **Pod Started** - Kubernetes schedules the job pod
3. **Waiting Phase** - Script waits for MinIO to be ready (with retries)
4. **Bucket Creation** - Creates buckets for enabled components
5. **Completion** - Job marked as completed
6. **Auto-Cleanup** - Job deleted after 10 minutes

### Viewing Job Status

```bash
# Check job status
kubectl get jobs -n <namespace> | grep minio-create-buckets

# View job logs
kubectl logs job/minio-create-buckets -n <namespace>

# Example output:
# Waiting for MinIO to be ready...
# MinIO is ready!
# Creating buckets...
# Creating bucket: mimir-data
# Creating bucket: loki-data
# Creating bucket: tempo-data
# Bucket creation completed successfully!
```

## Troubleshooting

### Job Fails to Complete

**Symptom:** Job shows `Error` or `BackoffLimitExceeded` status

**Check logs:**
```bash
kubectl logs job/minio-create-buckets -n <namespace>
```

**Common causes:**

1. **MinIO not running:**
   ```bash
   kubectl get pods -n <namespace> | grep minio
   # Ensure MinIO pods are Running
   ```

2. **Network issues:**
   - Check if MinIO service exists: `kubectl get svc minio -n <namespace>`
   - Verify service endpoint: `kubectl get endpoints minio -n <namespace>`

3. **Wrong credentials:**
   - Verify MinIO root credentials match what's configured in the job
   - Default: `minioadmin` / `minioadmin`

### Buckets Not Created

**Check if auto-creation is enabled:**
```bash
kubectl get oculusplatform <name> -o yaml | grep autoCreateBuckets
# Should show: autoCreateBuckets: true
```

**Check if components are enabled:**
```bash
kubectl get oculusplatform <name> -o yaml | grep -A 2 "mimir:\|loki:\|tempo:"
# Verify enabled: true for components
```

**Manually verify buckets:**
```bash
# Port-forward to MinIO
kubectl port-forward svc/minio 9000:9000 -n <namespace>

# List buckets using mc client
mc alias set myminio http://localhost:9000 minioadmin minioadmin
mc ls myminio
```

### Job Hangs in "Waiting for MinIO"

**Symptom:** Job logs show repeated "MinIO not ready yet" messages

**Solutions:**

1. **Check MinIO pod status:**
   ```bash
   kubectl get pods -n <namespace> | grep minio
   kubectl logs <minio-pod> -n <namespace>
   ```

2. **Check MinIO service:**
   ```bash
   kubectl describe svc minio -n <namespace>
   ```

3. **Test MinIO connectivity from job pod:**
   ```bash
   kubectl exec -it job/minio-create-buckets -n <namespace> -- sh
   # Inside pod:
   wget -O- http://minio.<namespace>.svc.cluster.local:9000/minio/health/live
   ```

## Manual Bucket Creation

If you prefer manual bucket creation, set `autoCreateBuckets: false`:

```yaml
spec:
  minio:
    enabled: true
    autoCreateBuckets: false
```

Then create buckets manually:

```bash
# Port-forward to MinIO
kubectl port-forward svc/minio 9000:9000 -n <namespace>

# Create buckets using mc client
mc alias set myminio http://localhost:9000 minioadmin minioadmin
mc mb myminio/mimir-data
mc mb myminio/loki-data
mc mb myminio/tempo-data
```

## Security Considerations

### Credentials

The bucket creation job uses MinIO root credentials. In production:

1. **Change default credentials** after initial setup
2. **Use Kubernetes Secrets** for credentials (future enhancement)
3. **Limit job service account** permissions

### RBAC

The MinIO service account has minimal permissions:
- `get`, `list`, `watch` on ConfigMaps and Secrets (in its namespace only)

The job does not require additional RBAC permissions as it only interacts with MinIO API, not Kubernetes API.

## Advanced Configuration

### Using External S3

If using external S3 (not MinIO), disable auto-creation:

```yaml
spec:
  storage:
    backend: s3
    s3:
      endpoint: s3.amazonaws.com
      region: us-east-1
      # ... AWS credentials ...
  
  minio:
    enabled: false  # No MinIO, no bucket creation
```

Create buckets manually in AWS S3 Console or using AWS CLI.

### Custom Job Configuration

Currently, job configuration is fixed. Future enhancements could include:

- Configurable job image
- Custom job resources
- Custom backoff/timeout values
- Post-creation hooks

## Bucket Lifecycle

### Bucket Retention

Buckets created by the operator are **not** automatically deleted when:
- OculusPlatform is deleted
- Component is disabled
- MinIO is disabled

This prevents accidental data loss. To delete buckets:

```bash
# List buckets
mc ls myminio

# Delete bucket (WARNING: This deletes all data)
mc rb --force myminio/mimir-data
```

### Bucket Versioning

By default, buckets are created without versioning. To enable versioning:

```bash
mc version enable myminio/mimir-data
```

### Bucket Policies

Buckets are created with default policies (private). To set custom policies:

```bash
# Example: Public read
mc policy set download myminio/mimir-data

# Example: Custom policy
mc policy set-json custom-policy.json myminio/mimir-data
```

## Monitoring

### Job Metrics

Monitor job success/failure:

```bash
# Job completion count
kubectl get jobs -n <namespace> minio-create-buckets -o json | jq '.status.succeeded'

# Job failure count
kubectl get jobs -n <namespace> minio-create-buckets -o json | jq '.status.failed'
```

### Bucket Metrics

MinIO exposes Prometheus metrics on port 9000:

```yaml
scrape_configs:
  - job_name: 'minio'
    metrics_path: /minio/v2/metrics/cluster
    static_configs:
      - targets: ['minio.<namespace>.svc.cluster.local:9000']
```

Key metrics:
- `minio_bucket_usage_total_bytes` - Bucket storage usage
- `minio_bucket_objects_count` - Number of objects per bucket

## See Also

- [MinIO Persistence Configuration](MINIO_PERSISTENCE.md)
- [Multi-Tenancy Configuration](MULTITENANCY.md)
- [Per-Component Buckets](PER_COMPONENT_BUCKETS.md)
- [MinIO Official Documentation](https://min.io/docs/minio/linux/index.html)

