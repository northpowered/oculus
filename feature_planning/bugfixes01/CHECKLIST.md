# Bugfixes #01 - Implementation Checklist

## Pre-Implementation Checklist

- [ ] Current operator version documented
- [ ] Baseline pod status captured
- [ ] Error logs collected from all failing pods
- [ ] Git branch created for bugfixes
- [ ] Backup of current deployment state taken

---

## Phase 1: Fix Mimir S3 Field Naming

### Planning
- [ ] Understand the root cause (Mimir expects `s3forcepathstyle` not `s3_force_path_style`)
- [ ] Identify all affected config templates
- [ ] Review `operator/oculus_operator/templates/mimir_config.py`

### Implementation
- [ ] Open `mimir_config.py` file
- [ ] Replace `s3_force_path_style:` with `s3forcepathstyle:` in:
  - [ ] MimirDistributorConfig
  - [ ] MimirIngesterConfig
  - [ ] MimirQuerierConfig
  - [ ] MimirQueryFrontendConfig
  - [ ] MimirStoreGatewayConfig
  - [ ] MimirCompactorConfig
- [ ] Verify no `s3_force_path_style:` remains in YAML strings
- [ ] Run linter: `poetry run ruff check oculus_operator/templates/mimir_config.py`
- [ ] Commit changes with descriptive message

### Build & Deploy
- [ ] Rebuild operator: `docker build -t northpowered/oculus-operator:latest .`
- [ ] Verify image built successfully
- [ ] Restart operator: `kubectl rollout restart deployment oculus-operator -n oculus-operator`
- [ ] Wait for operator to be ready
- [ ] Delete OculusPlatform: `kubectl delete oculusplatform oculus-local -n oculus-01`
- [ ] Recreate OculusPlatform: `kubectl apply -f examples/tests/oculus-platform.yaml`

### Verification
- [ ] Monitor Mimir pod status: All pods reach `Running` state
- [ ] Check Mimir Distributor logs: No config parsing errors
- [ ] Check Mimir Compactor logs: No config parsing errors
- [ ] Check Mimir Ingester logs: No config parsing errors
- [ ] Check Mimir Querier logs: No config parsing errors
- [ ] Check Mimir Query Frontend logs: No config parsing errors
- [ ] Check Mimir Store Gateway logs: No config parsing errors
- [ ] Test Mimir API: Returns ready status

### Success Criteria
- [ ] ✅ All 6 Mimir pods in `Running` state
- [ ] ✅ No `field s3_force_path_style not found` errors
- [ ] ✅ Mimir components initialize successfully

---

## Phase 2: Fix Tempo MinIO DNS Resolution

### Planning
- [ ] Understand the root cause (Wrong MinIO DNS: `minio.minio` vs `minio.{namespace}`)
- [ ] Locate where Tempo MinIO endpoint is configured
- [ ] Review `operator/oculus_operator/builders/tempo_builder.py`

### Implementation
- [ ] Search for hardcoded `minio.minio` references: `grep -rn "minio.minio" operator/oculus_operator/`
- [ ] Identify the exact location of S3_ENDPOINT configuration
- [ ] Replace hardcoded namespace with dynamic namespace variable
- [ ] Update from `minio.minio.svc.cluster.local` to `minio.{namespace}.svc.cluster.local`
- [ ] Verify similar issues don't exist in other builders
- [ ] Run linter: `poetry run ruff check oculus_operator/builders/tempo_builder.py`
- [ ] Commit changes with descriptive message

### Build & Deploy
- [ ] Rebuild operator: `docker build -t northpowered/oculus-operator:latest .`
- [ ] Verify image built successfully
- [ ] Restart operator: `kubectl rollout restart deployment oculus-operator -n oculus-operator`
- [ ] Wait for operator to be ready
- [ ] Delete OculusPlatform: `kubectl delete oculusplatform oculus-local -n oculus-01`
- [ ] Recreate OculusPlatform: `kubectl apply -f examples/tests/oculus-platform.yaml`

### Verification
- [ ] Monitor Tempo pod status: All pods reach `Running` state
- [ ] Verify DNS resolution: `kubectl exec tempo-distributor-XXX -- nslookup minio.oculus-01.svc.cluster.local`
- [ ] Check Tempo Distributor logs: No DNS errors
- [ ] Check Tempo Compactor logs: No DNS errors
- [ ] Check Tempo Ingester logs: No DNS errors
- [ ] Test Tempo API: Returns ready status
- [ ] Verify S3 connection: Check logs for successful bucket access

### Success Criteria
- [ ] ✅ All 4 Tempo pods in `Running` state
- [ ] ✅ No `no such host` DNS errors
- [ ] ✅ Tempo components connect to MinIO successfully

---

## Phase 3: Fix Loki S3 Credentials

### Planning
- [ ] Understand the root cause (Missing AWS credentials for S3 access)
- [ ] Identify which Loki components need credentials
- [ ] Review `operator/oculus_operator/builders/loki_builder.py`
- [ ] Check how Mimir/Tempo inject credentials (for pattern reference)

### Implementation
- [ ] Verify MinIO credentials secret exists: `kubectl get secret minio-credentials -n oculus-01`
- [ ] Check secret key names: `kubectl get secret minio-credentials -n oculus-01 -o jsonpath='{.data}' | jq 'keys'`
- [ ] Open `loki_builder.py` file
- [ ] Locate environment variable building method
- [ ] Add `AWS_ACCESS_KEY_ID` environment variable (from secret)
- [ ] Add `AWS_SECRET_ACCESS_KEY` environment variable (from secret)
- [ ] Ensure all Loki components get these credentials:
  - [ ] Loki Distributor
  - [ ] Loki Ingester
  - [ ] Loki Querier
  - [ ] Loki Query Frontend
  - [ ] Loki Compactor
- [ ] Verify required imports are present (EnvVar, EnvVarSource, SecretKeySelector)
- [ ] Run linter: `poetry run ruff check oculus_operator/builders/loki_builder.py`
- [ ] Commit changes with descriptive message

### Build & Deploy
- [ ] Rebuild operator: `docker build -t northpowered/oculus-operator:latest .`
- [ ] Verify image built successfully
- [ ] Restart operator: `kubectl rollout restart deployment oculus-operator -n oculus-operator`
- [ ] Wait for operator to be ready
- [ ] Delete OculusPlatform: `kubectl delete oculusplatform oculus-local -n oculus-01`
- [ ] Recreate OculusPlatform: `kubectl apply -f examples/tests/oculus-platform.yaml`

### Verification
- [ ] Monitor Loki pod status: All pods reach `Running` state
- [ ] Verify credentials injected: `kubectl get pod loki-compactor-0 -n oculus-01 -o jsonpath='{.spec.containers[0].env}' | jq`
- [ ] Check Loki Compactor logs: No credential errors
- [ ] Check Loki Querier logs: No credential errors
- [ ] Test credentials work: `kubectl exec loki-compactor-0 -- env | grep AWS`
- [ ] Test Loki API: Returns ready status
- [ ] Verify S3 access: Check logs for successful bucket operations

### Success Criteria
- [ ] ✅ All 5 Loki pods in `Running` state
- [ ] ✅ No `NoCredentialProviders` errors
- [ ] ✅ Loki components authenticate with MinIO successfully

---

## Phase 4: Comprehensive Verification

### Pod Status
- [ ] All pods in namespace `oculus-01` are `Running`
- [ ] No pods in `CrashLoopBackOff` state
- [ ] No pods in `Error` state
- [ ] Restart count is low (<5) for all pods
- [ ] All pods are `Ready` (e.g., 1/1, 2/2)

### Component Verification

#### Loki
- [ ] loki-distributor: Running and healthy
- [ ] loki-ingester: Running and healthy
- [ ] loki-querier: Running and healthy
- [ ] loki-query-frontend: Running and healthy
- [ ] loki-compactor: Running and healthy
- [ ] Loki API responds to health checks
- [ ] Test log ingestion works

#### Mimir
- [ ] mimir-distributor: Running and healthy
- [ ] mimir-ingester: Running and healthy
- [ ] mimir-querier: Running and healthy
- [ ] mimir-query-frontend: Running and healthy
- [ ] mimir-store-gateway: Running and healthy
- [ ] mimir-compactor: Running and healthy
- [ ] Mimir API responds to health checks
- [ ] Test metrics ingestion works

#### Tempo
- [ ] tempo-distributor: Running and healthy
- [ ] tempo-ingester: Running and healthy
- [ ] tempo-querier: Running and healthy
- [ ] tempo-compactor: Running and healthy
- [ ] Tempo API responds to health checks
- [ ] Test trace ingestion works (optional)

#### Supporting Services
- [ ] consul: Running and forming cluster
- [ ] minio: Running and accessible
- [ ] grafana: Running and accessible
- [ ] oculus-gateway: Running (2 replicas)

### OculusPlatform Status
- [ ] Phase: `Running`
- [ ] All component statuses: `Ready`
- [ ] No error messages in status
- [ ] ObservedGeneration matches expected

### Storage Verification
- [ ] MinIO buckets created:
  - [ ] loki-data bucket exists
  - [ ] mimir-data bucket exists
  - [ ] tempo-data bucket exists
- [ ] Components can read from S3
- [ ] Components can write to S3

### Network Verification
- [ ] All services have endpoints
- [ ] DNS resolution works for all services
- [ ] Inter-component communication works
- [ ] External access works (if Ingress configured)

### Log Analysis
- [ ] No critical errors in any component logs
- [ ] No authentication/authorization errors
- [ ] No configuration parsing errors
- [ ] No DNS resolution errors
- [ ] No S3 access errors

---

## Post-Implementation Checklist

### Documentation
- [ ] Update CHANGELOG.md with bugfixes
- [ ] Update KNOWN_ISSUES.md (remove resolved issues)
- [ ] Update README.md with deployment success notes
- [ ] Create deployment verification report
- [ ] Document any additional findings

### Code Quality
- [ ] All linter checks pass
- [ ] No new warnings introduced
- [ ] Code follows project conventions
- [ ] Commit messages are descriptive

### Testing
- [ ] Manual testing completed
- [ ] Integration tests pass (if available)
- [ ] Performance is acceptable
- [ ] Resource usage is normal

### Git
- [ ] All changes committed
- [ ] Commits have descriptive messages
- [ ] Branch is ready for review/merge
- [ ] Tag created for this bugfix release (optional)

### Rollback Preparation
- [ ] Rollback procedure documented
- [ ] Previous operator image tag recorded
- [ ] Backup of working state available (if needed)

---

## Acceptance Criteria

### Must Have ✅
- [ ] **Zero failing pods** - All pods in `Running` state
- [ ] **No critical errors** - No authentication, DNS, or config errors
- [ ] **All APIs responsive** - Health checks pass for Loki, Mimir, Tempo
- [ ] **Storage accessible** - S3 read/write works
- [ ] **Platform operational** - OculusPlatform status is `Running`

### Should Have ✅
- [ ] **Low restart count** - Pods have <3 restarts
- [ ] **Fast startup time** - All pods ready within 5 minutes
- [ ] **Clean logs** - No warnings or non-critical errors
- [ ] **Resource efficiency** - CPU/Memory usage within limits

### Nice to Have ✅
- [ ] **Performance benchmarks** - Data ingestion rates measured
- [ ] **Monitoring dashboards** - Grafana dashboards configured
- [ ] **Alerting rules** - Basic alerts configured
- [ ] **Documentation complete** - All docs updated

---

## Sign-Off

### Phase 1: Mimir S3 Field Naming
- **Status:** [ ] Complete
- **Verified by:** _______________
- **Date:** _______________
- **Notes:** _______________

### Phase 2: Tempo DNS Resolution
- **Status:** [ ] Complete
- **Verified by:** _______________
- **Date:** _______________
- **Notes:** _______________

### Phase 3: Loki S3 Credentials
- **Status:** [ ] Complete
- **Verified by:** _______________
- **Date:** _______________
- **Notes:** _______________

### Phase 4: Final Verification
- **Status:** [ ] Complete
- **Verified by:** _______________
- **Date:** _______________
- **Notes:** _______________

---

## Final Approval

- **All phases complete:** [ ] Yes
- **Platform operational:** [ ] Yes
- **Documentation updated:** [ ] Yes
- **Ready for production:** [ ] Yes / [ ] No

**Approved by:** _______________
**Date:** _______________
**Signature:** _______________

---

🎉 **Bugfixes #01 Complete!**

The Oculus platform is now fully operational with all critical deployment issues resolved.

