# Debugging MinIO Deployment Issues

## Quick Diagnosis

Run the debug script to collect all relevant information:

```bash
chmod +x /Users/northpowered/projects/oculus/scripts/debug-minio.sh
/Users/northpowered/projects/oculus/scripts/debug-minio.sh oculus-01 oculus-local
```

## Common Issues & Solutions

### Issue 1: MinIO StatefulSet Not Created

**Symptoms:**
- No MinIO StatefulSet found in namespace
- `kubectl get sts -n <namespace>` shows no `minio` StatefulSet

**Possible Causes:**

#### A. MinIO Not Enabled in CRD
```bash
# Check if MinIO is enabled
kubectl get oculusplatform oculus-local -n oculus-01 -o jsonpath='{.spec.minio.enabled}'
```

**Solution:** Ensure `spec.minio.enabled: true` in your OculusPlatform YAML

#### B. CRD Not Updated

If you added `autoCreateBuckets` field without updating the CRD first:

```bash
# Update CRD first
kubectl apply -f /Users/northpowered/projects/oculus/helm/oculus-operator/templates/crd.yaml

# Then rebuild operator
cd /Users/northpowered/projects/oculus/operator
docker build -t northpowered/oculus-operator:latest .

# Restart operator
kubectl rollout restart deployment oculus-operator -n oculus-operator
```

#### C. Operator Error During Build

Check operator logs:

```bash
kubectl logs -n oculus-operator deployment/oculus-operator --tail=100 | grep -i "minio\|error"
```

Look for:
- `AttributeError: 'ComponentConfig' object has no attribute 'auto_create_buckets'`
- `Error building MinIO resources:`
- Python exceptions or tracebacks

**Solution:** The updated MinIO builder now has defensive error handling, but you need to:
1. Ensure CRD is updated
2. Rebuild operator with latest code
3. Restart operator

#### D. Resource Application Failed

The resources might be generated but failed to apply. Check:

```bash
# Check operator logs for application errors
kubectl logs -n oculus-operator deployment/oculus-operator --tail=200 | grep -A 5 "MinIO\|minio"

# Check events
kubectl get events -n oculus-01 --sort-by='.lastTimestamp' | grep minio
```

### Issue 2: `autoCreateBuckets` Field Not Recognized

**Symptoms:**
```
error: error validating "oculus-platform.yaml": 
error validating data: ValidationError(OculusPlatform.spec.minio): 
unknown field "spec.minio.autoCreateBuckets"
```

**Solution:**
Apply the updated CRD before deploying the platform:

```bash
kubectl apply -f /Users/northpowered/projects/oculus/helm/oculus-operator/templates/crd.yaml
```

### Issue 3: Operator Crashes on MinIO Build

**Symptoms:**
- Operator pod keeps restarting
- Crash loop related to MinIO

**Check logs:**
```bash
kubectl logs -n oculus-operator deployment/oculus-operator --tail=500
```

**Common errors:**

#### Error: `AttributeError: 'NoneType' object has no attribute 'enabled'`

**Cause:** MinIO spec is None but code tries to access fields

**Fix:** Already fixed with defensive checks:
```python
if getattr(spec, 'minio', None) and spec.minio.enabled:
```

#### Error: `'ComponentConfig' object has no attribute 'auto_create_buckets'`

**Cause:** Old operator code without updated model

**Fix:**
1. Ensure `operator/oculus_operator/models.py` has `auto_create_buckets` field
2. Rebuild operator
3. Restart operator

## Manual Testing

### Test 1: Validate MinIO Builder Directly

```bash
cd /Users/northpowered/projects/oculus
chmod +x scripts/test-minio-builder.py

# Run with operator's Python environment
cd operator
python3 ../scripts/test-minio-builder.py
```

This will test:
- MinIO builder with minimal config
- MinIO builder with autoCreateBuckets
- MinIO builder with persistence

### Test 2: Check Generated Resources

```python
from oculus_operator.models import OculusSpec
from oculus_operator.builders.minio_builder import MinIOBuilder

spec_dict = {
    "namespace": "test",
    "storage": {"backend": "s3", "s3": {"endpoint": "minio:9000", "region": "us-east-1", "bucketName": "test", "forcePathStyle": True}},
    "minio": {"enabled": True, "replicas": 1, "autoCreateBuckets": True},
    "mimir": {"enabled": True},
    "loki": {"enabled": False},
    "tempo": {"enabled": False},
    "grafana": {"enabled": False},
    "consul": {"enabled": False},
    "gateway": {"enabled": False}
}

spec = OculusSpec(**spec_dict)
builder = MinIOBuilder()
resources = builder.build_all("test-ns", spec)

print(f"Generated {len(resources)} resources:")
for r in resources:
    print(f"  - {r.kind}/{r.metadata.name}")
```

Expected output:
```
Generated 7 resources:
  - ServiceAccount/minio
  - Role/minio
  - RoleBinding/minio
  - ConfigMap/minio-config
  - StatefulSet/minio
  - Service/minio
  - Service/minio-headless
  - Job/minio-create-buckets  # If autoCreateBuckets=true and components enabled
```

## Step-by-Step Recovery

If MinIO is not deploying:

### Step 1: Clean Slate

```bash
# Delete existing platform
kubectl delete oculusplatform oculus-local -n oculus-01

# Wait for cleanup
kubectl get all -n oculus-01
```

### Step 2: Update CRD

```bash
kubectl apply -f /Users/northpowered/projects/oculus/helm/oculus-operator/templates/crd.yaml
```

Verify:
```bash
kubectl get crd oculusplatforms.oculus.io -o yaml | grep -A 5 autoCreateBuckets
```

Should show:
```yaml
autoCreateBuckets:
  type: boolean
  default: true
  description: "Automatically create S3 buckets..."
```

### Step 3: Rebuild Operator

```bash
cd /Users/northpowered/projects/oculus/operator
docker build -t northpowered/oculus-operator:latest .
```

### Step 4: Restart Operator

```bash
kubectl rollout restart deployment oculus-operator -n oculus-operator
kubectl wait --for=condition=available --timeout=120s deployment/oculus-operator -n oculus-operator
```

### Step 5: Check Operator Health

```bash
kubectl get pods -n oculus-operator
kubectl logs -n oculus-operator deployment/oculus-operator --tail=50
```

Look for:
- No errors on startup
- "Operator started successfully" or similar

### Step 6: Deploy Platform

```bash
kubectl apply -f /Users/northpowered/projects/oculus/examples/tests/oculus-platform.yaml
```

### Step 7: Monitor Deployment

```bash
# Watch operator logs
kubectl logs -n oculus-operator deployment/oculus-operator -f | grep -i minio

# Watch resources being created
watch -n 2 'kubectl get all -n oculus-01 | grep minio'
```

### Step 8: Verify MinIO Resources

```bash
# Check StatefulSet
kubectl get sts minio -n oculus-01

# Check Pods
kubectl get pods -n oculus-01 | grep minio

# Check Services
kubectl get svc -n oculus-01 | grep minio

# Check Job (if autoCreateBuckets=true)
kubectl get jobs -n oculus-01 | grep minio
```

## Verification Checklist

- [ ] CRD updated with `autoCreateBuckets` field
- [ ] Operator rebuilt with latest code
- [ ] Operator restarted and running
- [ ] OculusPlatform has `spec.minio.enabled: true`
- [ ] MinIO StatefulSet created
- [ ] MinIO Service created
- [ ] MinIO headless Service created
- [ ] MinIO pods running (if persistence, check PVCs bound)
- [ ] Bucket creation job completed (if autoCreateBuckets=true)

## Getting Help

If issues persist:

1. **Collect logs:**
```bash
/Users/northpowered/projects/oculus/scripts/debug-minio.sh > minio-debug.log
```

2. **Check operator code version:**
```bash
cd /Users/northpowered/projects/oculus/operator/oculus_operator
grep -n "auto_create_buckets" models.py builders/minio_builder.py
```

Should show:
- `models.py:154:    auto_create_buckets: bool = Field(...)`
- `builders/minio_builder.py:79:        auto_create_buckets = getattr(...)`

3. **Verify imports:**
```bash
cd /Users/northpowered/projects/oculus/operator
python3 -c "from oculus_operator.builders.minio_builder import MinIOBuilder; print('✅ Import OK')"
```

## Known Issues

### Issue: StatefulSet disappears after deployment

**Cause:** Exception in bucket creation job builder causes entire MinIO build to fail

**Fix:** Latest code has try-except wrapper around job creation (lines 81-89 in minio_builder.py)

### Issue: `persistence` field not recognized

**Cause:** CRD not updated with persistence schema

**Fix:** Apply updated CRD as shown above

### Issue: Bucket job never completes

**Not a MinIO StatefulSet issue** - But check:
- MinIO pods are running first
- MinIO service is accessible
- Job logs show connection attempts

```bash
kubectl logs job/minio-create-buckets -n oculus-01
```

