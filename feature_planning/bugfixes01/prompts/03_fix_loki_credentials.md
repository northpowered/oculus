# Prompt 03: Fix Loki S3 Credentials

## Context
Loki Compactor and Querier are failing to access S3 storage due to missing AWS credentials. While other Loki components (Distributor, Ingester, Query Frontend) eventually stabilized after restarts, the Compactor and Querier cannot function without proper S3 authentication.

## Error Details

### Example Error Log
```
NoCredentialProviders: no valid providers in chain. Deprecated.
For verbose messaging see aws.Config.CredentialsChainVerboseErrors
error initialising module: compactor
```

```
NoCredentialProviders: no valid providers in chain. Deprecated.
For verbose messaging see aws.Config.CredentialsChainVerboseErrors
error initialising module: store
```

### Affected Components
- loki-compactor-0
- loki-querier

### Current Status
- loki-compactor: CrashLoopBackOff
- loki-querier: CrashLoopBackOff

### Root Cause
Loki uses the AWS SDK for S3 access, which requires either:
1. AWS credentials passed via environment variables (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`)
2. IAM roles (not applicable in this setup)
3. Credentials file (not configured)

The Loki pods are missing the required environment variables.

### Why Other Loki Components Work
- **Distributor:** Primarily receives logs, minimal S3 interaction during startup
- **Ingester:** Buffers logs in memory, delayed S3 writes
- **Query Frontend:** Proxies queries, doesn't directly access S3
- **Compactor & Querier:** Immediately need S3 access on startup (compaction tasks and index queries)

## Task

### Objective
Add AWS S3 credentials as environment variables to all Loki components, with focus on Compactor and Querier.

### Files to Modify

1. **`operator/oculus_operator/builders/loki_builder.py`**
   - Locate the `_build_env_vars()` method (or equivalent)
   - Add `AWS_ACCESS_KEY_ID` environment variable
   - Add `AWS_SECRET_ACCESS_KEY` environment variable
   - Verify credentials are passed from MinIO secret

### Investigation Steps

1. **Check existing environment variables in Loki pods:**
   ```bash
   kubectl get pod -n oculus-01 loki-compactor-0 -o jsonpath='{.spec.containers[0].env}' | jq
   kubectl get pod -n oculus-01 loki-distributor-<pod-id> -o jsonpath='{.spec.containers[0].env}' | jq
   ```

2. **Check MinIO credentials secret:**
   ```bash
   kubectl get secret -n oculus-01 minio-credentials -o yaml
   ```

3. **Verify other components have S3 credentials:**
   ```bash
   cd /Users/northpowered/projects/oculus/operator
   grep -rn "AWS_ACCESS_KEY_ID" oculus_operator/builders/
   grep -rn "S3_ACCESS_KEY" oculus_operator/builders/
   ```

### Expected Implementation

**File:** `operator/oculus_operator/builders/loki_builder.py`

Look for a method that builds environment variables for Loki containers. It should be similar to this:

**Before (❌ Missing credentials):**
```python
def _build_env_vars(self, component: str) -> List[EnvVar]:
    """Build environment variables for Loki component."""
    env_vars = [
        EnvVar(name="S3_ENDPOINT", value=f"http://minio.{self.namespace}.svc.cluster.local:9000"),
        EnvVar(name="S3_REGION", value="us-east-1"),
        EnvVar(name="S3_FORCE_PATH_STYLE", value="true"),
        EnvVar(name="LOKI_BUCKET_NAME", value=f"loki-data-{self.namespace}"),
    ]
    return env_vars
```

**After (✅ With credentials):**
```python
def _build_env_vars(self, component: str) -> List[EnvVar]:
    """Build environment variables for Loki component."""
    env_vars = [
        EnvVar(name="S3_ENDPOINT", value=f"http://minio.{self.namespace}.svc.cluster.local:9000"),
        EnvVar(name="S3_REGION", value="us-east-1"),
        EnvVar(name="S3_FORCE_PATH_STYLE", value="true"),
        EnvVar(name="LOKI_BUCKET_NAME", value=f"loki-data-{self.namespace}"),
        # AWS SDK credentials for S3 access
        EnvVar(
            name="AWS_ACCESS_KEY_ID",
            value_from=EnvVarSource(
                secret_key_ref=SecretKeySelector(
                    name="minio-credentials",
                    key="access-key"
                )
            )
        ),
        EnvVar(
            name="AWS_SECRET_ACCESS_KEY",
            value_from=EnvVarSource(
                secret_key_ref=SecretKeySelector(
                    name="minio-credentials",
                    key="secret-key"
                )
            )
        ),
    ]
    return env_vars
```

### Alternative: Check for Existing Pattern

Look at how Mimir or Tempo components inject credentials - they might already have this pattern:

```bash
cd /Users/northpowered/projects/oculus/operator
grep -A 10 "AWS_ACCESS_KEY_ID" oculus_operator/builders/mimir_builder.py
grep -A 10 "AWS_ACCESS_KEY_ID" oculus_operator/builders/tempo_builder.py
```

If found, copy the same pattern to `loki_builder.py`.

### Implementation Steps

1. **Open the Loki builder:**
   ```bash
   cd /Users/northpowered/projects/oculus/operator
   ```

2. **Locate the environment variable building method:**
   - Search for `def _build_env_vars` or `EnvVar` constructions
   - Find where Loki containers get their environment configuration

3. **Add AWS credentials using Kubernetes secret references:**
   - Use `EnvVarSource` with `SecretKeySelector`
   - Reference the `minio-credentials` secret
   - Keys should be `access-key` and `secret-key` (verify actual key names in secret)

4. **Verify the secret key names:**
   ```bash
   kubectl get secret -n oculus-01 minio-credentials -o jsonpath='{.data}' | jq 'keys'
   ```

5. **Apply the change to all Loki component builders:**
   - Ensure Compactor, Querier, Distributor, Ingester, and Query Frontend all get credentials

6. **Run linter:**
   ```bash
   poetry run ruff check oculus_operator/builders/loki_builder.py
   ```

7. **Commit the change**

### Required Imports

Make sure the following imports are present in `loki_builder.py`:

```python
from oculus_operator.k8s_models.deployment import (
    EnvVar,
    EnvVarSource,
    SecretKeySelector,
)
```

If not, add them at the top of the file.

### Verification

After making the change:

```bash
# Check that AWS credentials are referenced in loki_builder.py
cd /Users/northpowered/projects/oculus/operator
grep -n "AWS_ACCESS_KEY_ID" oculus_operator/builders/loki_builder.py
grep -n "AWS_SECRET_ACCESS_KEY" oculus_operator/builders/loki_builder.py
```

Expected: Should find 2 occurrences (one for each environment variable).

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

4. **Monitor Loki pod status:**
   ```bash
   watch -n 2 'kubectl get pods -n oculus-01 | grep loki'
   ```

5. **Verify credentials are injected:**
   ```bash
   kubectl get pod -n oculus-01 loki-compactor-0 -o jsonpath='{.spec.containers[0].env}' | jq '.[] | select(.name | contains("AWS"))'
   ```

6. **Check Loki logs for success:**
   ```bash
   kubectl logs -n oculus-01 loki-compactor-0 --tail=30
   kubectl logs -n oculus-01 loki-querier-<pod-id> --tail=30
   ```

### Success Criteria

✅ **Phase 3 Complete when:**
- Loki Compactor pod transitions to `Running` state
- Loki Querier pod transitions to `Running` state
- No `NoCredentialProviders` errors in logs
- Loki components successfully authenticate with MinIO S3
- Loki logs show successful module initialization:
  - Compactor: `msg="compactor started"`
  - Querier: `msg="module 'store' started"` or similar

### Failure Indicators

❌ **If you see:**
- Continued `NoCredentialProviders` errors
- `InvalidAccessKeyId` errors (credentials exist but are wrong)
- `SecretNotFound` errors (secret name is wrong)

**Actions:**
- **NoCredentialProviders:** Verify environment variables are actually set in pod spec
- **InvalidAccessKeyId:** Check MinIO credentials secret has correct values
- **SecretNotFound:** Verify secret name and namespace are correct

### Troubleshooting

1. **Verify secret exists and has correct keys:**
   ```bash
   kubectl get secret -n oculus-01 minio-credentials -o yaml
   kubectl get secret -n oculus-01 minio-credentials -o jsonpath='{.data.access-key}' | base64 -d
   ```

2. **Check if credentials are actually in pod environment:**
   ```bash
   kubectl exec -n oculus-01 loki-compactor-0 -- env | grep AWS
   ```

3. **Test MinIO access with credentials:**
   ```bash
   # Get the credentials
   ACCESS_KEY=$(kubectl get secret -n oculus-01 minio-credentials -o jsonpath='{.data.access-key}' | base64 -d)
   SECRET_KEY=$(kubectl get secret -n oculus-01 minio-credentials -o jsonpath='{.data.secret-key}' | base64 -d)
   
   # Test from within cluster
   kubectl run -it --rm aws-cli --image=amazon/aws-cli --restart=Never -n oculus-01 -- \
     s3 ls --endpoint-url=http://minio.oculus-01.svc.cluster.local:9000 \
     --no-verify-ssl
   ```

## Related Documentation

- [Loki S3 Configuration](https://grafana.com/docs/loki/latest/configure/storage/)
- [AWS SDK Credential Chain](https://docs.aws.amazon.com/sdk-for-go/v1/developer-guide/configuring-sdk.html#specifying-credentials)
- [Kubernetes Secrets as Environment Variables](https://kubernetes.io/docs/concepts/configuration/secret/#using-secrets-as-environment-variables)

## Next Steps

After successfully completing this fix, proceed to:
- `04_verify_deployment.md` - Verify complete platform deployment

