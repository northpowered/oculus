# Prompt 04: Verify Complete Platform Deployment

## Context
After applying all three bugfixes, this prompt guides you through comprehensive verification of the entire Oculus platform deployment to ensure all components are healthy and functioning correctly.

## Prerequisites

All previous fixes must be applied:
- ✅ Fix #1: Mimir S3 field naming corrected
- ✅ Fix #2: Tempo MinIO DNS resolution fixed
- ✅ Fix #3: Loki S3 credentials added

## Complete Verification Checklist

### Step 1: Verify Pod Status

#### Command
```bash
kubectl get pods -n oculus-01 -o wide
```

#### Expected Output
All pods should show:
- **STATUS:** `Running`
- **READY:** Shows correct container counts (e.g., `1/1`)
- **RESTARTS:** 0 (or low number if pods recently started)

#### Expected Pod List (All Running)
```
NAME                                    READY   STATUS    RESTARTS   AGE
consul-0                                1/1     Running   0          Xm
grafana-XXXXX                          1/1     Running   0          Xm
loki-compactor-0                        1/1     Running   0          Xm   ✅ Fixed
loki-distributor-XXXXX                  1/1     Running   0          Xm
loki-ingester-0                         1/1     Running   0          Xm
loki-querier-XXXXX                      1/1     Running   0          Xm   ✅ Fixed
loki-query-frontend-XXXXX               1/1     Running   0          Xm
mimir-compactor-0                       1/1     Running   0          Xm   ✅ Fixed
mimir-distributor-XXXXX                 1/1     Running   0          Xm   ✅ Fixed
mimir-ingester-0                        1/1     Running   0          Xm   ✅ Fixed
mimir-querier-XXXXX                     1/1     Running   0          Xm   ✅ Fixed
mimir-query-frontend-XXXXX              1/1     Running   0          Xm   ✅ Fixed
mimir-store-gateway-0                   1/1     Running   0          Xm   ✅ Fixed
minio-0                                 1/1     Running   0          Xm
oculus-gateway-XXXXX                    1/1     Running   0          Xm
oculus-gateway-XXXXX                    1/1     Running   0          Xm
tempo-compactor-0                       1/1     Running   0          Xm   ✅ Fixed
tempo-distributor-XXXXX                 1/1     Running   0          Xm   ✅ Fixed
tempo-ingester-0                        1/1     Running   0          Xm   ✅ Fixed
tempo-querier-XXXXX                     1/1     Running   0          Xm
```

**Total Expected Pods:** ~20 pods (exact count may vary)

---

### Step 2: Check OculusPlatform Status

#### Command
```bash
kubectl get oculusplatform oculus-local -n oculus-01 -o yaml
```

#### Expected Status Section
```yaml
status:
  phase: Running
  components:
    loki: Ready
    mimir: Ready
    tempo: Ready
    grafana: Ready
    consul: Ready
    minio: Ready
    gateway: Ready
  message: "Platform is fully operational"
  observedGeneration: 1
```

---

### Step 3: Verify Loki Components

#### Check All Loki Pods
```bash
kubectl get pods -n oculus-01 | grep loki
```

#### Check Loki Compactor Logs (Previously Failing)
```bash
kubectl logs -n oculus-01 loki-compactor-0 --tail=20
```

**Expected:** No `NoCredentialProviders` errors, successful initialization:
```
level=info msg="compactor started"
level=info msg="module 'compactor' started"
```

#### Check Loki Querier Logs (Previously Failing)
```bash
POD_NAME=$(kubectl get pods -n oculus-01 -l app=loki-querier -o jsonpath='{.items[0].metadata.name}')
kubectl logs -n oculus-01 $POD_NAME --tail=20
```

**Expected:** No credential errors, successful store initialization:
```
level=info msg="module 'store' started"
level=info msg="server listening on addresses"
```

#### Test Loki API
```bash
kubectl run -it --rm curl-test --image=curlimages/curl --restart=Never -n oculus-01 -- \
  curl -s http://loki-query-frontend.oculus-01.svc.cluster.local:3100/ready
```

**Expected:** `ready` response

---

### Step 4: Verify Mimir Components

#### Check All Mimir Pods
```bash
kubectl get pods -n oculus-01 | grep mimir
```

#### Check Mimir Distributor Logs (Previously Failing)
```bash
POD_NAME=$(kubectl get pods -n oculus-01 -l app=mimir-distributor -o jsonpath='{.items[0].metadata.name}')
kubectl logs -n oculus-01 $POD_NAME --tail=20
```

**Expected:** No `field s3_force_path_style not found` errors:
```
level=info msg="Mimir is running"
level=info msg="module 'distributor' started"
```

#### Check Mimir Compactor Logs (Previously Failing)
```bash
kubectl logs -n oculus-01 mimir-compactor-0 --tail=20
```

**Expected:** Successful config parsing and module start:
```
level=info msg="module 'compactor' started"
```

#### Check Mimir Ingester Logs (Previously Failing)
```bash
kubectl logs -n oculus-01 mimir-ingester-0 --tail=20
```

**Expected:** Successful initialization:
```
level=info msg="module 'ingester' started"
```

#### Test Mimir API
```bash
kubectl run -it --rm curl-test --image=curlimages/curl --restart=Never -n oculus-01 -- \
  curl -s http://mimir-query-frontend.oculus-01.svc.cluster.local:8080/ready
```

**Expected:** `ready` or HTTP 200 response

---

### Step 5: Verify Tempo Components

#### Check All Tempo Pods
```bash
kubectl get pods -n oculus-01 | grep tempo
```

#### Check Tempo Compactor Logs (Previously Failing)
```bash
kubectl logs -n oculus-01 tempo-compactor-0 --tail=20
```

**Expected:** No `no such host` DNS errors:
```
level=info msg="Starting Tempo"
level=info msg="server listening on addresses"
```

#### Check Tempo Distributor Logs (Previously Failing)
```bash
POD_NAME=$(kubectl get pods -n oculus-01 -l app=tempo-distributor -o jsonpath='{.items[0].metadata.name}')
kubectl logs -n oculus-01 $POD_NAME --tail=20
```

**Expected:** No DNS resolution errors:
```
level=info msg="Starting Tempo"
level=info msg="module 'distributor' started"
```

#### Check Tempo Ingester Logs (Previously Failing)
```bash
kubectl logs -n oculus-01 tempo-ingester-0 --tail=20
```

**Expected:** Successful S3 connection:
```
level=info msg="Starting Tempo"
level=info msg="module 'ingester' started"
```

#### Test Tempo API
```bash
kubectl run -it --rm curl-test --image=curlimages/curl --restart=Never -n oculus-01 -- \
  curl -s http://tempo-querier.oculus-01.svc.cluster.local:3200/ready
```

**Expected:** `ready` or HTTP 200 response

---

### Step 6: Verify Supporting Services

#### Check Consul
```bash
kubectl logs -n oculus-01 consul-0 --tail=10
```

**Expected:** Consul running, no errors:
```
[INFO] agent: Synced node info
[INFO] agent: Consul agent running
```

#### Check MinIO
```bash
kubectl logs -n oculus-01 minio-0 --tail=10
```

**Expected:** MinIO API ready:
```
API: http://10.x.x.x:9000
```

#### Check Grafana
```bash
POD_NAME=$(kubectl get pods -n oculus-01 -l app=grafana -o jsonpath='{.items[0].metadata.name}')
kubectl logs -n oculus-01 $POD_NAME --tail=10
```

**Expected:** Grafana started:
```
logger=settings msg="Starting Grafana"
```

#### Check Gateway
```bash
POD_NAME=$(kubectl get pods -n oculus-01 -l app=oculus-gateway -o jsonpath='{.items[0].metadata.name}')
kubectl logs -n oculus-01 $POD_NAME --tail=10
```

**Expected:** Traefik gateway running

---

### Step 7: Verify Services and Endpoints

#### List All Services
```bash
kubectl get svc -n oculus-01
```

**Expected Services:**
- consul
- consul-headless (for StatefulSet DNS)
- grafana
- loki-compactor
- loki-distributor
- loki-ingester
- loki-querier
- loki-query-frontend
- mimir-compactor
- mimir-distributor
- mimir-ingester
- mimir-querier
- mimir-query-frontend
- mimir-store-gateway
- minio
- oculus-gateway
- tempo-compactor
- tempo-distributor
- tempo-ingester
- tempo-querier

#### Check Service Endpoints
```bash
kubectl get endpoints -n oculus-01
```

**Expected:** Each service should have at least one endpoint (IP address)

---

### Step 8: Verify Storage (MinIO Buckets)

#### Access MinIO UI or CLI
```bash
# Port-forward MinIO
kubectl port-forward -n oculus-01 svc/minio 9000:9000 &

# In another terminal, check buckets
kubectl run -it --rm mc-test --image=minio/mc --restart=Never -n oculus-01 -- \
  ls minio.oculus-01.svc.cluster.local:9000
```

**Expected Buckets:**
- `loki-data` (or `loki-data-oculus-01`)
- `mimir-data` (or `mimir-data-oculus-01`)
- `tempo-data` (or `tempo-data-oculus-01`)

---

### Step 9: Integration Test - Send Sample Data

#### Send Sample Logs to Loki
```bash
kubectl run -it --rm loggen --image=curlimages/curl --restart=Never -n oculus-01 -- \
  sh -c 'echo -e "{\"streams\": [{\"stream\": {\"job\": \"test\"}, \"values\": [[\"$(date +%s)000000000\", \"test log message\"]]}]}" | \
  curl -X POST -H "Content-Type: application/json" \
  --data-binary @- \
  http://loki-distributor.oculus-01.svc.cluster.local:3100/loki/api/v1/push'
```

#### Send Sample Metrics to Mimir
```bash
kubectl run -it --rm promgen --image=curlimages/curl --restart=Never -n oculus-01 -- \
  sh -c 'echo "test_metric 123 $(date +%s)" | \
  curl -X POST -H "Content-Type: text/plain" \
  --data-binary @- \
  http://mimir-distributor.oculus-01.svc.cluster.local:8080/api/v1/push'
```

---

### Step 10: Final Health Summary

#### Run All Health Checks
```bash
# Create a comprehensive health check script
cat <<'EOF' > /tmp/health-check.sh
#!/bin/bash

echo "=== Pod Status ==="
kubectl get pods -n oculus-01 | grep -v Running | wc -l
echo "Non-running pods: $(kubectl get pods -n oculus-01 | grep -v Running | wc -l)"

echo ""
echo "=== CrashLoopBackOff Pods ==="
kubectl get pods -n oculus-01 | grep CrashLoopBackOff || echo "None ✅"

echo ""
echo "=== Error Pods ==="
kubectl get pods -n oculus-01 | grep Error || echo "None ✅"

echo ""
echo "=== High Restart Count (>3) ==="
kubectl get pods -n oculus-01 --field-selector=status.phase=Running \
  -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{range .status.containerStatuses[*]}{.restartCount}{end}{"\n"}{end}' | \
  awk '$2 > 3 {print $0}' || echo "None ✅"

echo ""
echo "=== OculusPlatform Status ==="
kubectl get oculusplatform oculus-local -n oculus-01 -o jsonpath='{.status.phase}' && echo ""

echo ""
echo "=== Component Status ==="
kubectl get oculusplatform oculus-local -n oculus-01 -o jsonpath='{.status.components}' | jq
EOF

chmod +x /tmp/health-check.sh
bash /tmp/health-check.sh
```

---

## Success Criteria Summary

✅ **Deployment is SUCCESSFUL when:**

1. **All pods are Running:** 0 pods in CrashLoopBackOff or Error state
2. **OculusPlatform status is Running:** Phase shows `Running`
3. **No critical errors in logs:** No authentication, DNS, or config parsing errors
4. **All APIs respond:** Loki, Mimir, Tempo APIs return ready/healthy status
5. **Storage is accessible:** Components can read/write to MinIO S3 buckets
6. **Services have endpoints:** All services have active backend pods
7. **Data ingestion works:** Test logs/metrics can be pushed successfully

---

## Troubleshooting Guide

### If Pods Still Failing

1. **Identify the failing component:**
   ```bash
   kubectl get pods -n oculus-01 | grep -E 'CrashLoopBackOff|Error'
   ```

2. **Get detailed error logs:**
   ```bash
   kubectl logs -n oculus-01 <pod-name> --tail=50
   ```

3. **Check pod events:**
   ```bash
   kubectl describe pod -n oculus-01 <pod-name>
   ```

4. **Check resource constraints:**
   ```bash
   kubectl top pods -n oculus-01
   kubectl describe nodes
   ```

### Common Issues After Fixes

| Issue | Symptoms | Solution |
|-------|----------|----------|
| **Stale pod state** | Old pods with old config | Delete OculusPlatform and recreate |
| **Image not updated** | Old operator code running | Verify image tag, rebuild, restart operator |
| **Secret not found** | Credential errors persist | Check MinIO secret exists and is correct |
| **DNS propagation delay** | Intermittent DNS errors | Wait 30-60 seconds, DNS resolvers need time |
| **Resource exhaustion** | Pods pending or OOMKilled | Check node resources, scale down or add nodes |

---

## Performance Benchmarks

After successful deployment, optionally run performance tests:

### Loki Ingestion Rate
```bash
# Send 1000 log lines
for i in {1..1000}; do
  kubectl run -it --rm loggen-$i --image=curlimages/curl --restart=Never -n oculus-01 -- \
    curl -X POST http://loki-distributor:3100/loki/api/v1/push ...
done
```

### Mimir Metrics Ingestion
```bash
# Send sample metrics
kubectl run -it --rm promgen --image=prom/prometheus:latest --restart=Never -n oculus-01 -- \
  remote_write test
```

---

## Documentation Updates

After successful verification, update the following documentation:

1. **DEPLOYMENT_STATUS.md** - Mark bugfixes01 as complete
2. **KNOWN_ISSUES.md** - Remove the three resolved issues
3. **CHANGELOG.md** - Add entries for the three bugfixes
4. **README.md** - Update deployment success rate

---

## Next Steps

With all components running successfully:

1. **Implement monitoring dashboards** in Grafana
2. **Set up alerting rules** for component health
3. **Configure multi-tenancy** (if required)
4. **Implement Ingress** (from feature_planning/ingress)
5. **Performance tuning** based on workload
6. **Backup and disaster recovery** procedures

---

## Reporting

### Success Report Template

```markdown
# Bugfixes #01 - Deployment Verification Report

**Date:** YYYY-MM-DD
**Operator Version:** v1.0.0 (or git commit hash)
**Kubernetes Version:** vX.XX.X
**Deployment Namespace:** oculus-01

## Summary
✅ All bugfixes applied successfully
✅ All pods running (XX/XX pods healthy)
✅ Platform is fully operational

## Details
- Fix #1 (Mimir S3): ✅ Applied
- Fix #2 (Tempo DNS): ✅ Applied
- Fix #3 (Loki Creds): ✅ Applied

## Metrics
- Total pods: XX
- Running pods: XX
- Failed pods: 0
- Total restarts: XX
- Deployment time: XX minutes

## Test Results
- Loki API: ✅ Responding
- Mimir API: ✅ Responding
- Tempo API: ✅ Responding
- Data ingestion: ✅ Working

## Issues Encountered
[None | List any issues and resolutions]

## Notes
[Any additional observations]
```

---

## Completion Checklist

- [ ] All pods in Running state
- [ ] No CrashLoopBackOff pods
- [ ] OculusPlatform status shows Running
- [ ] Loki components healthy
- [ ] Mimir components healthy
- [ ] Tempo components healthy
- [ ] APIs responding correctly
- [ ] Storage accessible
- [ ] Test data ingestion successful
- [ ] Documentation updated
- [ ] Report generated

🎉 **Congratulations! The Oculus platform is now fully operational!**

