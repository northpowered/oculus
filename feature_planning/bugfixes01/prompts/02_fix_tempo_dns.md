# Prompt 02: Fix Tempo MinIO DNS Resolution

## Context
Tempo components (compactor, distributor, ingester) are failing to connect to MinIO S3 storage due to DNS resolution errors. The components are trying to connect to `minio.minio.svc.cluster.local` but MinIO is actually deployed in the `oculus-01` namespace, not a dedicated `minio` namespace.

## Error Details

### Example Error Log
```
error running Tempo: failed to init module services: 
error initialising module: optional-store: failed to create store: 
unexpected error from ListObjects on tempo-data: 
Get "https://minio.minio.svc.cluster.local:9000/tempo-data/?delimiter=%2F&encoding-type=url&prefix=": 
dial tcp: lookup minio.minio.svc.cluster.local on 10.43.0.10:53: no such host
```

### Affected Components
- tempo-compactor-0
- tempo-distributor
- tempo-ingester

### Current Status
All 3 Tempo storage-dependent components are in CrashLoopBackOff state due to DNS resolution failure.

### Root Cause
The Tempo configuration or environment variable is hardcoded to use `minio.minio.svc.cluster.local` instead of using the correct namespace-aware MinIO service DNS: `minio.{namespace}.svc.cluster.local`

## Task

### Objective
Fix the MinIO endpoint configuration for Tempo components to use the correct namespace-aware DNS name.

### Files to Investigate

1. **`operator/oculus_operator/builders/tempo_builder.py`**
   - Check the `_build_env_vars()` method
   - Look for hardcoded `S3_ENDPOINT` environment variable
   - Verify it uses namespace-aware MinIO service DNS

2. **`operator/oculus_operator/templates/tempo_config.py`**
   - Check if S3 endpoint is hardcoded in config templates
   - Verify environment variable substitution is working

### Expected Behavior

The `S3_ENDPOINT` environment variable should be:
- **Correct:** `http://minio.oculus-01.svc.cluster.local:9000`
- **Incorrect:** `http://minio.minio.svc.cluster.local:9000`

Or more generically:
- **Correct:** `http://minio.{namespace}.svc.cluster.local:9000`

### Investigation Steps

1. **Check Tempo pod environment variables:**
   ```bash
   kubectl get pod -n oculus-01 tempo-distributor-<pod-id> -o jsonpath='{.spec.containers[0].env}' | jq
   ```

2. **Check the generated ConfigMap:**
   ```bash
   kubectl get configmap -n oculus-01 tempo-distributor-config -o yaml
   ```

3. **Find where S3_ENDPOINT is set:**
   ```bash
   cd /Users/northpowered/projects/oculus/operator
   grep -rn "S3_ENDPOINT" oculus_operator/builders/tempo_builder.py
   grep -rn "minio.minio" oculus_operator/
   ```

### Likely Fix Location

**File:** `operator/oculus_operator/builders/tempo_builder.py`

**Expected issue in `_build_env_vars()` method:**

**Before (❌ Incorrect):**
```python
def _build_env_vars(self) -> List[EnvVar]:
    """Build environment variables for Tempo component."""
    env_vars = [
        EnvVar(name="S3_ENDPOINT", value="http://minio.minio.svc.cluster.local:9000"),
        # ... other env vars
    ]
    return env_vars
```

**After (✅ Correct):**
```python
def _build_env_vars(self) -> List[EnvVar]:
    """Build environment variables for Tempo component."""
    env_vars = [
        EnvVar(name="S3_ENDPOINT", value=f"http://minio.{self.namespace}.svc.cluster.local:9000"),
        # ... other env vars
    ]
    return env_vars
```

### Alternative: Check MinIO Service Builder

It's also possible the issue is in how the MinIO service hostname is constructed. Verify:

**File:** `operator/oculus_operator/builders/minio_builder.py` or similar

Check if MinIO service is created with the correct namespace labels.

### Implementation Steps

1. **Locate the hardcoded MinIO DNS:**
   ```bash
   cd /Users/northpowered/projects/oculus/operator
   grep -rn "minio.minio" oculus_operator/
   ```

2. **Update the code to use namespace-aware DNS:**
   - Replace hardcoded `minio.minio.svc.cluster.local` with `minio.{namespace}.svc.cluster.local`
   - Ensure the namespace variable is available in scope

3. **Verify similar issues in other components:**
   ```bash
   grep -rn "\.minio\." oculus_operator/builders/
   ```

4. **Run linter:**
   ```bash
   poetry run ruff check oculus_operator/builders/tempo_builder.py
   ```

5. **Commit the change**

### Verification

After making the change:

```bash
# Should NOT find any hardcoded minio.minio references
cd /Users/northpowered/projects/oculus/operator
grep -rn "minio\.minio" oculus_operator/

# Should find namespace-aware references
grep -rn "minio\.{" oculus_operator/
# or
grep -rn 'f".*minio\.{' oculus_operator/
```

### Testing Plan

1. **Rebuild the operator:**
   ```bash
   cd /Users/northpowered/projects/oculus/operator
   docker build -t northpowered/oculus-operator:latest .
   ```

2. **Restart the operator:**
   ```bash
   kubectl rollout restart deployment oculus-operator -n oculus-operator
   kubectl wait --for=condition=available --timeout=60s deployment/oculus-operator -n oculus-operator
   ```

3. **Delete and recreate the OculusPlatform:**
   ```bash
   kubectl delete oculusplatform oculus-local -n oculus-01
   kubectl apply -f /Users/northpowered/projects/oculus/examples/tests/oculus-platform.yaml
   ```

4. **Monitor Tempo pod status:**
   ```bash
   watch -n 2 'kubectl get pods -n oculus-01 | grep tempo'
   ```

5. **Verify DNS resolution in a Tempo pod:**
   ```bash
   kubectl exec -n oculus-01 tempo-distributor-<pod-id> -- nslookup minio.oculus-01.svc.cluster.local
   ```

6. **Check Tempo logs for success:**
   ```bash
   kubectl logs -n oculus-01 tempo-distributor-<pod-id> --tail=30
   kubectl logs -n oculus-01 tempo-compactor-0 --tail=30
   kubectl logs -n oculus-01 tempo-ingester-0 --tail=30
   ```

### Success Criteria

✅ **Phase 2 Complete when:**
- All Tempo pods transition to `Running` state
- No DNS resolution errors in logs
- Tempo components successfully connect to MinIO
- Tempo logs show successful S3 bucket access:
  - `msg="successfully created bucket"` or similar
  - No `no such host` errors

### Failure Indicators

❌ **If you see:**
- Continued DNS resolution errors
- Connection refused errors (different from DNS errors - indicates DNS works but connection fails)
- Timeout errors connecting to MinIO

**Actions:**
- **DNS still fails:** Double-check namespace variable usage
- **Connection refused:** Check MinIO service port and protocol (http vs https)
- **Timeout:** Check network policies or MinIO readiness

### Additional Checks

If the fix doesn't work immediately:

1. **Verify MinIO service exists:**
   ```bash
   kubectl get svc -n oculus-01 minio
   ```

2. **Check MinIO service ClusterIP:**
   ```bash
   kubectl get svc -n oculus-01 minio -o jsonpath='{.spec.clusterIP}'
   ```

3. **Test DNS from another pod:**
   ```bash
   kubectl run -it --rm debug --image=busybox --restart=Never -n oculus-01 -- nslookup minio.oculus-01.svc.cluster.local
   ```

4. **Check if MinIO is responding:**
   ```bash
   kubectl run -it --rm debug --image=curlimages/curl --restart=Never -n oculus-01 -- curl -v http://minio.oculus-01.svc.cluster.local:9000/minio/health/live
   ```

## Related Documentation

- [Tempo S3 Configuration](https://grafana.com/docs/tempo/latest/configuration/s3/)
- [Kubernetes Service DNS](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/)
- [MinIO Server Configuration](https://min.io/docs/minio/linux/reference/minio-server/minio-server.html)

## Next Steps

After successfully completing this fix, proceed to:
- `03_fix_loki_credentials.md` - Fix Loki S3 credentials

