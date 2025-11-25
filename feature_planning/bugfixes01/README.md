# Bugfixes #01 - Oculus Platform Deployment Issues

## Overview
This plan addresses critical deployment issues discovered during the first test deployment of the Oculus platform in namespace `oculus-01`.

## Deployment Status Summary

### Working Pods ✅
- **consul-0**: Running (1/1)
- **grafana**: Running (1/1)
- **oculus-gateway**: Running (2/2 replicas)
- **minio-0**: Running (1/1)
- **loki-distributor**: Running with 3 restarts (stabilized)
- **loki-ingester**: Running with 3 restarts (stabilized)
- **loki-query-frontend**: Running with 3 restarts (stabilized)
- **tempo-querier**: Running with 4 restarts (stabilized)

### Failed Pods ❌
- **loki-compactor**: CrashLoopBackOff
- **loki-querier**: CrashLoopBackOff
- **mimir-compactor**: CrashLoopBackOff
- **mimir-distributor**: CrashLoopBackOff
- **mimir-ingester**: CrashLoopBackOff
- **mimir-querier**: Error
- **mimir-query-frontend**: CrashLoopBackOff
- **mimir-store-gateway**: CrashLoopBackOff
- **tempo-compactor**: CrashLoopBackOff
- **tempo-distributor**: CrashLoopBackOff
- **tempo-ingester**: CrashLoopBackOff

## Root Causes Identified

### Issue #1: Loki S3 Credentials Missing
**Affected Components:**
- loki-compactor-0
- loki-querier

**Error:**
```
NoCredentialProviders: no valid providers in chain. Deprecated.
For verbose messaging see aws.Config.CredentialsChainVerboseErrors
```

**Root Cause:**
Loki components are unable to authenticate with MinIO S3 storage. AWS SDK credentials are not being passed to the Loki containers.

**Impact:** Critical - Compactor and Querier cannot access S3 storage.

---

### Issue #2: Mimir S3 Field Naming Error
**Affected Components:**
- mimir-compactor-0
- mimir-distributor
- mimir-ingester
- mimir-querier
- mimir-query-frontend
- mimir-store-gateway

**Error Examples:**
```
error loading config from /etc/mimir/mimir.yaml: Error parsing config file: 
can't unmarshal common config: key "blocks_storage": yaml: unmarshal errors:
  line 33: field s3_force_path_style not found in type s3.Config
```

**Root Cause:**
Mimir expects `s3forcepathstyle` (no underscores) in S3 configuration, but the operator is generating configs with `s3_force_path_style` (with underscores).

**Impact:** Critical - ALL Mimir components fail to start due to config parsing error.

---

### Issue #3: Tempo MinIO DNS Resolution Error
**Affected Components:**
- tempo-compactor-0
- tempo-distributor
- tempo-ingester

**Error:**
```
failed to create store: unexpected error from ListObjects on tempo-data: 
Get "https://minio.minio.svc.cluster.local:9000/tempo-data/?delimiter=%2F&encoding-type=url&prefix=": 
dial tcp: lookup minio.minio.svc.cluster.local on 10.43.0.10:53: no such host
```

**Root Cause:**
Tempo components are trying to connect to MinIO at `minio.minio.svc.cluster.local` (expecting MinIO in the `minio` namespace), but MinIO is actually deployed in the `oculus-01` namespace at `minio.oculus-01.svc.cluster.local`.

**Impact:** Critical - Tempo components cannot connect to S3 storage.

---

## Implementation Priority

### Phase 1: Fix Mimir S3 Field Naming (Highest Priority)
**Reason:** Simple config change affecting all Mimir components
**Estimated Time:** 15 minutes
**Files to Modify:** 1 file
**Testing:** Rebuild operator, restart deployment

### Phase 2: Fix Tempo MinIO DNS Resolution (High Priority)
**Reason:** DNS configuration error preventing Tempo from accessing storage
**Estimated Time:** 20 minutes
**Files to Modify:** 1-2 files
**Testing:** Rebuild operator, restart deployment, verify DNS resolution

### Phase 3: Fix Loki S3 Credentials (High Priority)
**Reason:** Missing environment variables for S3 authentication
**Estimated Time:** 30 minutes
**Files to Modify:** 1-2 files
**Testing:** Rebuild operator, restart deployment, verify S3 access

---

## Success Criteria

### Phase 1 Complete ✅
- All Mimir pods start successfully (0 restarts or minimal restarts)
- No config parsing errors in Mimir logs
- Mimir components can initialize their modules

### Phase 2 Complete ✅
- All Tempo pods start successfully
- Tempo components can resolve MinIO DNS
- Tempo can connect to S3 storage buckets

### Phase 3 Complete ✅
- Loki Compactor and Querier start successfully
- No AWS credential errors in Loki logs
- Loki can access S3 for storage operations

### Overall Success ✅
- All pods in namespace `oculus-01` are in `Running` status
- No CrashLoopBackOff or Error pod states
- Platform is fully operational and ready for testing

---

## Files to Modify

### Phase 1: Mimir S3 Field Naming
1. `operator/oculus_operator/templates/mimir_config.py`
   - Change all occurrences of `s3_force_path_style` to `s3forcepathstyle` (no underscores)

### Phase 2: Tempo MinIO DNS
1. `operator/oculus_operator/templates/tempo_config.py`
   - Update S3 endpoint generation to use correct namespace
2. `operator/oculus_operator/builders/tempo_builder.py`
   - Verify S3_ENDPOINT environment variable generation

### Phase 3: Loki S3 Credentials
1. `operator/oculus_operator/builders/loki_builder.py`
   - Add AWS_ACCESS_KEY_ID environment variable
   - Add AWS_SECRET_ACCESS_KEY environment variable
   - Verify credential injection for all Loki components

---

## Testing Plan

### Test 1: Mimir Components
```bash
kubectl get pods -n oculus-01 | grep mimir
kubectl logs -n oculus-01 mimir-distributor-<pod-id>
kubectl logs -n oculus-01 mimir-compactor-0
```

### Test 2: Tempo Components
```bash
kubectl get pods -n oculus-01 | grep tempo
kubectl logs -n oculus-01 tempo-distributor-<pod-id>
kubectl logs -n oculus-01 tempo-compactor-0
```

### Test 3: Loki Components
```bash
kubectl get pods -n oculus-01 | grep loki
kubectl logs -n oculus-01 loki-compactor-0
kubectl logs -n oculus-01 loki-querier-<pod-id>
```

### Test 4: Full Platform Status
```bash
kubectl get pods -n oculus-01
kubectl get oculusplatform oculus-local -o yaml
```

---

## Rollback Plan

If any phase introduces new issues:

1. **Identify the problematic change:**
   ```bash
   git diff HEAD~1 operator/oculus_operator/
   ```

2. **Revert the specific file:**
   ```bash
   git checkout HEAD~1 -- <problematic-file>
   ```

3. **Rebuild and redeploy:**
   ```bash
   cd operator
   docker build -t northpowered/oculus-operator:latest .
   kubectl rollout restart deployment oculus-operator -n oculus-operator
   ```

4. **Monitor the rollback:**
   ```bash
   kubectl get pods -n oculus-01 -w
   ```

---

## Notes and Observations

### Observation 1: Field Naming Inconsistency
- **Loki** uses `s3forcepathstyle` (no underscores)
- **Mimir** uses `s3forcepathstyle` (no underscores)
- **Tempo** uses environment variable `${S3_ENDPOINT}` (no direct S3 config field)

This inconsistency in upstream projects requires careful attention in operator implementation.

### Observation 2: Some Components Stabilized
Several components (Loki Distributor, Ingester, Query Frontend, and Tempo Querier) initially restarted 3-4 times but eventually stabilized. This suggests:
- Retry logic is working
- Some components are more resilient to transient failures
- Components that read/write less frequently can start despite storage issues

### Observation 3: MinIO Namespace Convention
The operator deploys MinIO in the same namespace as the Oculus platform (`oculus-01`), not in a dedicated `minio` namespace. This is correct for multi-tenancy but requires proper service discovery configuration in all components.

---

## Related Documentation

- [Loki S3 Configuration](https://grafana.com/docs/loki/latest/configure/storage/)
- [Mimir S3 Configuration](https://grafana.com/docs/mimir/latest/configure/configure-s3-object-storage/)
- [Tempo S3 Configuration](https://grafana.com/docs/tempo/latest/configuration/s3/)
- [Kubernetes Service DNS](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/)

---

## Implementation Sequence

See the `prompts/` directory for detailed step-by-step implementation instructions:

1. `01_fix_mimir_s3_field.md` - Fix Mimir S3 field naming
2. `02_fix_tempo_dns.md` - Fix Tempo MinIO DNS resolution
3. `03_fix_loki_credentials.md` - Fix Loki S3 credentials
4. `04_verify_deployment.md` - Verify complete platform deployment

