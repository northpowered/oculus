# MinIO Bucket Auto-Creation Feature - Implementation Summary

## Overview

Implemented automatic S3 bucket creation in MinIO for enabled observability components. When MinIO is deployed, a Kubernetes Job automatically creates the required buckets (mimir-data, loki-data, tempo-data) based on which components are enabled.

## Problem Statement

Previously, users had to manually create S3 buckets in MinIO before deploying Oculus components:
1. Deploy MinIO
2. Port-forward to MinIO
3. Manually create buckets using `mc` client
4. Deploy Oculus components

This was error-prone and added friction to the deployment process.

## Solution

Automated bucket creation through a Kubernetes Job that:
- Waits for MinIO to be ready
- Creates buckets for enabled components
- Is idempotent (safe to run multiple times)
- Automatically cleans up after completion

## Implementation Details

### 1. Data Models (`models.py`)

Added `auto_create_buckets` field to `ComponentConfig`:

```python
auto_create_buckets: bool = Field(
    default=True,
    alias="autoCreateBuckets",
    description="Automatically create S3 buckets for enabled components (MinIO only)"
)
```

**Benefits:**
- Enabled by default for better UX
- Can be disabled for custom bucket workflows
- Uses camelCase alias for YAML consistency

### 2. Kubernetes Models

**Created `k8s_models/job.py`:**
```python
class JobSpec(BaseModel):
    name: str
    namespace: str
    template: PodTemplateSpec
    labels: Dict[str, str]
    backoff_limit: int = 4
    ttl_seconds_after_finished: Optional[int]
    active_deadline_seconds: Optional[int]
```

**Features:**
- Reuses existing `PodTemplateSpec` model
- Supports TTL for auto-cleanup
- Configurable backoff and timeout

### 3. Job Generator

**Created `generators/job_generator.py`:**
- Converts `JobSpec` to `client.V1Job`
- Handles pod template creation
- Sets `restartPolicy: OnFailure` for jobs
- Supports all container features (env vars, volume mounts, etc.)

**Code reuse:**
- Shares methods with `DeploymentGenerator`
- Consistent volume/security context handling

### 4. MinIO Builder Updates

**Added bucket creation logic:**

```python
def _build_bucket_creation_job(self, namespace: str, spec: OculusSpec) -> Any:
    """Build Job to auto-create S3 buckets in MinIO."""
    # Determine buckets based on enabled components
    # Generate shell script for bucket creation
    # Create Job spec with minio/mc container
    # Return generated Job resource
```

**Key features:**
- Dynamically determines required buckets
- Supports custom bucket names from `storage.s3.components`
- Removes duplicate bucket names
- Skips job creation if no components enabled

**Bucket determination logic:**
```python
if spec.mimir and spec.mimir.enabled:
    bucket_name = self._get_component_bucket(spec, "mimir", "mimir-data")
    buckets_to_create.append(bucket_name)
# ... similar for loki and tempo
```

**Script generation:**
```python
def _generate_bucket_creation_script(self, buckets: List[str], namespace: str) -> str:
    """Generate shell script for bucket creation."""
    # Wait for MinIO readiness with retry loop
    # Configure mc client
    # Create buckets (idempotent)
```

### 5. CRD Schema Update

Added to `helm/oculus-operator/templates/crd.yaml`:

```yaml
autoCreateBuckets:
  type: boolean
  default: true
  description: "Automatically create S3 buckets for enabled components"
```

**Placement:** Under `spec.minio` alongside `persistence`

### 6. Example Updates

Updated both example files with `autoCreateBuckets: true`:
- `examples/tests/oculus-platform.yaml`
- `examples/crd/oculus-platform.yaml`

## Bucket Creation Script

The generated shell script:

```bash
set -e
echo "Waiting for MinIO to be ready..."
until mc alias set myminio ${MINIO_ENDPOINT} ${MINIO_ROOT_USER} ${MINIO_ROOT_PASSWORD} --api S3v4; do
  echo "MinIO not ready yet, retrying in 5 seconds..."
  sleep 5
done
echo "MinIO is ready!"

echo "Creating buckets..."
mc ls myminio/mimir-data >/dev/null 2>&1 || { echo "Creating bucket: mimir-data"; mc mb myminio/mimir-data; }
mc ls myminio/loki-data >/dev/null 2>&1 || { echo "Creating bucket: loki-data"; mc mb myminio/loki-data; }
mc ls myminio/tempo-data >/dev/null 2>&1 || { echo "Creating bucket: tempo-data"; mc mb myminio/tempo-data; }

echo "Bucket creation completed successfully!"
```

**Features:**
- Retry loop for MinIO readiness
- Idempotent bucket creation (checks existence first)
- Clear logging for debugging
- Fails fast on errors (`set -e`)

## Job Configuration

### Resource Specification

```yaml
Job:
  name: minio-create-buckets
  namespace: <platform-namespace>
  spec:
    backoffLimit: 5  # 5 retry attempts
    ttlSecondsAfterFinished: 600  # Clean up after 10 minutes
    activeDeadlineSeconds: 300  # 5 minute timeout
    template:
      spec:
        restartPolicy: OnFailure
        containers:
        - name: create-buckets
          image: minio/mc:latest
          command: ["/bin/sh", "-c"]
          args: ["<bucket-creation-script>"]
          env:
          - name: MINIO_ENDPOINT
            value: http://minio.<namespace>.svc.cluster.local:9000
          - name: MINIO_ROOT_USER
            value: minioadmin
          - name: MINIO_ROOT_PASSWORD
            value: minioadmin
```

### Why These Settings?

| Setting | Value | Reason |
|---------|-------|--------|
| `backoffLimit: 5` | 5 retries | Allows for MinIO startup delays |
| `ttlSecondsAfterFinished: 600` | 10 minutes | Balance between debugging and cleanup |
| `activeDeadlineSeconds: 300` | 5 minutes | Reasonable timeout for bucket creation |
| `image: minio/mc:latest` | Latest MC client | Always compatible with MinIO |

## Usage Examples

### Default Configuration (Recommended)

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-prod
spec:
  minio:
    enabled: true
    # autoCreateBuckets: true (default, no need to specify)
  mimir:
    enabled: true
  loki:
    enabled: true
  tempo:
    enabled: true
```

**Result:**
- Job automatically created
- Creates `mimir-data`, `loki-data`, `tempo-data` buckets
- Job auto-deleted after 10 minutes

### Custom Bucket Names

```yaml
spec:
  storage:
    s3:
      components:
        mimir:
          bucket: prod-metrics
        loki:
          bucket: prod-logs
        tempo:
          bucket: prod-traces
  minio:
    enabled: true
    autoCreateBuckets: true
```

**Result:** Creates `prod-metrics`, `prod-logs`, `prod-traces`

### Disable Auto-Creation

```yaml
spec:
  minio:
    enabled: true
    autoCreateBuckets: false  # Manual bucket creation required
```

**Use case:** Custom bucket configuration or external bucket management

## Testing Strategy

### Unit Tests (Recommended)

```python
def test_bucket_creation_job_enabled():
    """Test job is created when autoCreateBuckets is true."""
    spec = create_spec(minio__auto_create_buckets=True)
    resources = builder.build_all("test-ns", spec)
    assert any(isinstance(r, client.V1Job) for r in resources)

def test_bucket_creation_job_disabled():
    """Test job is not created when autoCreateBuckets is false."""
    spec = create_spec(minio__auto_create_buckets=False)
    resources = builder.build_all("test-ns", spec)
    assert not any(isinstance(r, client.V1Job) for r in resources)

def test_correct_buckets_created():
    """Test correct buckets are determined from enabled components."""
    spec = create_spec(
        mimir__enabled=True,
        loki__enabled=False,
        tempo__enabled=True
    )
    # Verify only mimir-data and tempo-data buckets in script
```

### Integration Tests

```bash
# 1. Deploy platform with auto-creation
kubectl apply -f oculus-platform.yaml

# 2. Wait for job completion
kubectl wait --for=condition=complete job/minio-create-buckets -n oculus-01 --timeout=5m

# 3. Verify buckets exist
kubectl exec -it minio-0 -n oculus-01 -- mc ls /data
# Should show: mimir-data/, loki-data/, tempo-data/

# 4. Verify components can access buckets
kubectl logs mimir-ingester-0 -n oculus-01 | grep -i "connected to storage"
```

## Benefits

### 1. **Improved User Experience**
- Zero manual steps for bucket setup
- "Works out of the box" deployment
- Reduced deployment friction

### 2. **Idempotency**
- Safe to re-run
- No errors if buckets already exist
- Supports platform updates/restarts

### 3. **Flexibility**
- Can be disabled for custom workflows
- Supports custom bucket names
- Works with per-component bucket configuration

### 4. **Robustness**
- Retries on MinIO startup delays
- Clear error messages
- Automatic cleanup of completed jobs

### 5. **Cloud-Native**
- Uses Kubernetes Jobs (standard pattern)
- Automatic resource management
- TTL-based cleanup

## Limitations & Future Enhancements

### Current Limitations

1. **Fixed credentials:** Uses hardcoded `minioadmin` / `minioadmin`
2. **No bucket policies:** Creates buckets with default settings
3. **No versioning:** Buckets created without versioning enabled
4. **Single namespace:** Only works with MinIO in same namespace

### Future Enhancements

1. **Credential Management:**
   ```yaml
   minio:
     credentials:
       secretRef: minio-admin-creds
   ```

2. **Bucket Configuration:**
   ```yaml
   minio:
     bucketDefaults:
       versioning: true
       encryption: AES256
       quota: 100Gi
   ```

3. **Custom Job Configuration:**
   ```yaml
   minio:
     bucketCreationJob:
       image: minio/mc:RELEASE.2024-01-01
       resources:
         requests:
           cpu: 100m
           memory: 128Mi
   ```

4. **Hook Support:**
   ```yaml
   minio:
     hooks:
       postBucketCreation:
         - type: ConfigMap
           name: setup-policies
   ```

5. **Multi-Namespace Support:**
   - Support MinIO in different namespace
   - Cross-namespace bucket access

6. **Bucket Lifecycle Management:**
   - Automatic bucket deletion when components disabled
   - Backup before deletion option

## Migration Path

### From Manual Bucket Creation

**Current workflow:**
1. Deploy MinIO
2. Port-forward and create buckets manually
3. Deploy components

**New workflow:**
1. Deploy platform with `autoCreateBuckets: true`
2. Done! ✅

**For existing deployments:**
- Job is idempotent, won't recreate existing buckets
- Can enable on existing platforms without issues

### From External S3

No migration needed:
```yaml
minio:
  enabled: false  # Auto-creation automatically skipped
```

## Files Modified/Created

### New Files
- `operator/oculus_operator/k8s_models/job.py` - Job model
- `operator/oculus_operator/generators/job_generator.py` - Job generator
- `config/MINIO_BUCKET_AUTOCREATION.md` - User documentation
- `feature_planning/MINIO_BUCKET_AUTOCREATION_SUMMARY.md` - This file

### Modified Files
- `operator/oculus_operator/models.py` - Added `auto_create_buckets` field
- `operator/oculus_operator/builders/minio_builder.py` - Added job creation logic
- `operator/oculus_operator/generators/__init__.py` - Exported `JobGenerator`
- `helm/oculus-operator/templates/crd.yaml` - Added `autoCreateBuckets` schema
- `examples/tests/oculus-platform.yaml` - Added example usage
- `examples/crd/oculus-platform.yaml` - Added example usage

## Deployment Steps

### 1. Update CRD

```bash
kubectl apply -f /Users/northpowered/projects/oculus/helm/oculus-operator/templates/crd.yaml
```

### 2. Rebuild Operator

```bash
cd /Users/northpowered/projects/oculus/operator
docker build -t northpowered/oculus-operator:latest .
```

### 3. Restart Operator

```bash
kubectl rollout restart deployment oculus-operator -n oculus-operator
kubectl wait --for=condition=available --timeout=120s \
  deployment/oculus-operator -n oculus-operator
```

### 4. Deploy/Update Platform

```bash
# For new deployments
kubectl apply -f /Users/northpowered/projects/oculus/examples/tests/oculus-platform.yaml

# For existing deployments
kubectl apply -f /Users/northpowered/projects/oculus/examples/tests/oculus-platform.yaml
# Job will be created if it doesn't exist
```

### 5. Verify Bucket Creation

```bash
# Watch job progress
kubectl get jobs -n oculus-01 -w

# Check job logs
kubectl logs job/minio-create-buckets -n oculus-01

# Verify buckets exist
kubectl exec -it minio-0 -n oculus-01 -- ls -la /data
```

## Conclusion

This feature significantly improves the Oculus deployment experience by automating S3 bucket creation in MinIO. It's designed to be:
- **Automatic** - Works by default without configuration
- **Safe** - Idempotent and with automatic cleanup
- **Flexible** - Can be disabled or customized as needed
- **Robust** - Handles MinIO startup delays gracefully

The implementation follows Kubernetes best practices using Jobs for one-time tasks and TTL for automatic cleanup. It integrates seamlessly with the existing operator architecture and requires minimal user configuration.

