# Agent Prompt: Verify Mimir Deployment

## Context

After applying all fixes to Mimir components, this prompt provides comprehensive verification steps to ensure the entire Mimir observability stack is functional.

## Objective

Verify that all Mimir components are running correctly and can ingest, store, and query metrics end-to-end.

## Prerequisites

All previous fixes should be completed:
- ✅ Querier configuration fixed
- ✅ Store gateway configuration fixed
- ✅ Ingester TSDB volume added
- ✅ Compactor data volume added

## Verification Steps

### Phase 1: Pod Status Verification

#### Step 1.1: Check All Pod Status

```bash
kubectl -n oculus-01 get pods | grep mimir
```

**Expected output**:
```
mimir-compactor-0                       1/1     Running   0          5m
mimir-distributor-6cf7c544df-52gpf      1/1     Running   0          10m
mimir-ingester-0                        1/1     Running   0          5m
mimir-querier-7866cfc99-mpj4j           1/1     Running   0          8m
mimir-query-frontend-6bbd96fbb7-2th4w   1/1     Running   0          10m
mimir-store-gateway-0                   1/1     Running   0          8m
```

**All pods should be**:
- Status: `Running`
- Ready: `1/1`
- Restarts: `0` or low number

#### Step 1.2: Check for CrashLoopBackOff

```bash
kubectl -n oculus-01 get pods -l component=mimir --field-selector status.phase!=Running
```

**Expected output**: `No resources found` (empty result is good!)

#### Step 1.3: Monitor Pod Events

```bash
kubectl -n oculus-01 get events --sort-by='.lastTimestamp' | grep mimir | tail -20
```

**Check for**:
- No "Failed" or "BackOff" events
- Recent "Started" events for all components

### Phase 2: Log Verification

#### Step 2.1: Check Each Component's Logs

```bash
# Distributor
echo "=== DISTRIBUTOR ===" && kubectl -n oculus-01 logs -l microservice=distributor,component=mimir --tail=20 | grep -E "level=error|Application started"

# Ingester
echo "=== INGESTER ===" && kubectl -n oculus-01 logs mimir-ingester-0 --tail=20 | grep -E "level=error|TSDB opened|Application started"

# Querier
echo "=== QUERIER ===" && kubectl -n oculus-01 logs -l microservice=querier,component=mimir --tail=20 | grep -E "level=error|Application started"

# Query Frontend
echo "=== QUERY FRONTEND ===" && kubectl -n oculus-01 logs -l microservice=query-frontend,component=mimir --tail=20 | grep -E "level=error|queriers connected|Application started"

# Store Gateway
echo "=== STORE GATEWAY ===" && kubectl -n oculus-01 logs mimir-store-gateway-0 --tail=20 | grep -E "level=error|Application started"

# Compactor
echo "=== COMPACTOR ===" && kubectl -n oculus-01 logs mimir-compactor-0 --tail=20 | grep -E "level=error|compactor started|Application started"
```

**Expected for each**:
- Log shows "Application started"
- No `level=error` lines (or only old errors from before fixes)
- Specific checks:
  - **Ingester**: "TSDB opened" message
  - **Query Frontend**: Eventually "queriers connected" (may take 30s)
  - **Compactor**: "compactor started"

#### Step 2.2: Check for Common Errors

```bash
# No configuration errors
kubectl -n oculus-01 logs -l component=mimir --tail=100 | grep -i "field.*not found\|unmarshal error\|parse error"

# No permission errors
kubectl -n oculus-01 logs -l component=mimir --tail=100 | grep -i "permission denied"

# No S3 connection errors (some retries are OK initially)
kubectl -n oculus-01 logs -l component=mimir --tail=100 | grep -i "s3.*error\|s3.*failed" | grep -v "retrying"
```

**Expected**: All commands return empty (no matching errors)

### Phase 3: Service Connectivity

#### Step 3.1: Verify Services Exist

```bash
kubectl -n oculus-01 get svc | grep mimir
```

**Expected services**:
- `mimir-distributor` (for ingestion)
- `mimir-ingester` (internal)
- `mimir-querier` (internal)
- `mimir-query-frontend` (for queries)
- `mimir-store-gateway` (internal)
- `mimir-compactor` (internal, may be headless)

#### Step 3.2: Test Service Endpoints

```bash
# Distributor health check
kubectl -n oculus-01 port-forward svc/mimir-distributor 8080:8080 &
sleep 2
curl -s http://localhost:8080/ready && echo "✅ Distributor ready"

# Query Frontend health check
kubectl -n oculus-01 port-forward svc/mimir-query-frontend 8081:8080 &
sleep 2
curl -s http://localhost:8081/ready && echo "✅ Query Frontend ready"

# Kill port forwards
pkill -f "port-forward"
```

### Phase 4: Ring Membership Verification

#### Step 4.1: Check Distributor Ring

```bash
kubectl -n oculus-01 logs -l microservice=distributor,component=mimir --tail=50 | grep -i "ring\|registered"
```

**Expected**: Distributor shows as registered in ring

#### Step 4.2: Check Ingester Ring

```bash
kubectl -n oculus-01 logs mimir-ingester-0 --tail=50 | grep -i "ring\|registered\|ACTIVE"
```

**Expected**: 
- Ingester registered in ring
- Status: ACTIVE
- Shows replica count (should match replicas in deployment)

#### Step 4.3: Check Querier Connection to Query Frontend

```bash
kubectl -n oculus-01 logs -l microservice=query-frontend,component=mimir --tail=30
```

**Expected**: 
- Message like: `number of queriers connected to query-frontend is 1` (or more)
- No longer showing "0 queriers connected"

### Phase 5: End-to-End Ingestion Test

#### Step 5.1: Port Forward to Distributor

```bash
kubectl -n oculus-01 port-forward svc/mimir-distributor 8080:8080 &
FORWARD_PID=$!
sleep 3
```

#### Step 5.2: Send Test Metric

```bash
# Generate test metric
TIMESTAMP_MS=$(date +%s)000  # Current time in milliseconds

# Send via Prometheus remote write
curl -X POST http://localhost:8080/api/v1/push \
  -H "Content-Type: application/x-protobuf" \
  -H "X-Prometheus-Remote-Write-Version: 0.1.0" \
  --data-binary @- <<EOF
$(cat <<'PROTO' | base64 -d
# This is a simplified test - in practice use actual protobuf
PROTO
)
EOF

# Or use simple HTTP push (if supported)
cat <<EOF | curl -X POST http://localhost:8080/api/v1/push \
  -H "Content-Type: application/json" --data @-
{
  "series": [{
    "labels": [
      {"name": "__name__", "value": "oculus_test_metric"},
      {"name": "job", "value": "test"},
      {"name": "instance", "value": "test-1"}
    ],
    "samples": [
      {"timestamp": $TIMESTAMP_MS, "value": 42}
    ]
  }]
}
EOF

echo "✅ Test metric sent"
```

#### Step 5.3: Verify Ingestion in Distributor

```bash
# Check distributor logs for successful write
kubectl -n oculus-01 logs -l microservice=distributor,component=mimir --tail=20 | grep -i "sample\|push\|write"
```

**Expected**: Logs showing received samples/series

#### Step 5.4: Verify Storage in Ingester

```bash
# Check ingester logs
kubectl -n oculus-01 logs mimir-ingester-0 --tail=30 | grep -i "sample\|write\|commit"

# Verify TSDB directory has data
kubectl -n oculus-01 exec mimir-ingester-0 -- ls -lah /data/tsdb/
```

**Expected**:
- Logs showing commits to TSDB
- `/data/tsdb/` contains directories for tenants and WAL

### Phase 6: End-to-End Query Test

#### Step 6.1: Port Forward to Query Frontend

```bash
kubectl -n oculus-01 port-forward svc/mimir-query-frontend 8081:8080 &
sleep 3
```

#### Step 6.2: Query Test Metric

```bash
# Query the test metric sent earlier
curl -s "http://localhost:8081/prometheus/api/v1/query?query=oculus_test_metric" | jq

# Or query with time range
CURRENT_TIME=$(date +%s)
START_TIME=$((CURRENT_TIME - 3600))

curl -s "http://localhost:8081/prometheus/api/v1/query_range?query=oculus_test_metric&start=$START_TIME&end=$CURRENT_TIME&step=60" | jq
```

**Expected response**:
```json
{
  "status": "success",
  "data": {
    "resultType": "vector",
    "result": [
      {
        "metric": {
          "__name__": "oculus_test_metric",
          "job": "test",
          "instance": "test-1"
        },
        "value": [timestamp, "42"]
      }
    ]
  }
}
```

#### Step 6.3: Verify Query Path

```bash
# Check querier processed query
kubectl -n oculus-01 logs -l microservice=querier,component=mimir --tail=20 | grep -i "query\|execute"

# Check query frontend logs
kubectl -n oculus-01 logs -l microservice=query-frontend,component=mimir --tail=20 | grep -i "query"
```

**Expected**: Logs showing query execution

#### Step 6.4: Clean Up Port Forwards

```bash
pkill -f "port-forward"
```

### Phase 7: Storage and Compaction

#### Step 7.1: Verify S3 Bucket Contents

```bash
# Port forward to MinIO
kubectl -n oculus-01 port-forward svc/minio 9000:9000 &
sleep 2

# List blocks in S3 (using MinIO mc client if available)
kubectl -n oculus-01 exec -it $(kubectl -n oculus-01 get pod -l app=minio -o jsonpath='{.items[0].metadata.name}') -- \
  mc ls minio/custom-mimir/ --recursive | head -20

# Or via curl
curl -s http://localhost:9000/custom-mimir/ | head -20

pkill -f "port-forward"
```

**Expected**: 
- Bucket exists
- May show uploaded blocks (if ingester has flushed)
- Initially may be empty - this is OK

#### Step 7.2: Monitor Compactor Activity

```bash
# Watch compactor logs
kubectl -n oculus-01 logs mimir-compactor-0 --tail=50 -f &
LOGS_PID=$!

# Wait 2 minutes to see activity
sleep 120

# Stop watching
kill $LOGS_PID
```

**Expected**:
- Initially: "waiting for blocks" or "no blocks to compact" - **THIS IS NORMAL**
- After data accumulates (hours/days): "compaction started", "blocks compacted"

### Phase 8: Resource Utilization

#### Step 8.1: Check CPU/Memory Usage

```bash
# Get resource usage
kubectl -n oculus-01 top pods | grep mimir
```

**Expected**:
- All components using reasonable resources
- No pod at 100% CPU constantly
- Memory usage stable (not growing unbounded)

**Typical values**:
- Distributor: 50-200MB, 20-100m CPU
- Ingester: 200MB-1GB, 100-500m CPU
- Querier: 100-500MB, 50-200m CPU
- Compactor: 200MB-2GB, 100m-1000m CPU (spiky)

#### Step 8.2: Check Volume Usage

```bash
# Check data volumes
for pod in mimir-ingester-0 mimir-compactor-0; do
  echo "=== $pod ==="
  kubectl -n oculus-01 exec $pod -- df -h /data 2>/dev/null || echo "No /data mount"
done
```

**Expected**:
- Ingester: `/data` usage growing slowly as data accumulates
- Compactor: `/data` usage fluctuating (temporary files)

### Phase 9: Integration Verification

#### Step 9.1: Check Grafana Integration (if Grafana deployed)

```bash
# Port forward to Grafana
kubectl -n oculus-01 port-forward svc/grafana 3000:80 &
sleep 2

echo "✅ Grafana accessible at http://localhost:3000"
echo "   Default credentials: admin/admin"
echo "   Check data source: Configuration > Data sources > Mimir"

# Open browser or test with curl
curl -s http://localhost:3000/api/health | jq

pkill -f "port-forward.*grafana"
```

**Manual verification in Grafana**:
- Data source connection successful
- Can execute test queries
- Can see metrics from Mimir

## Success Criteria Summary

### ✅ All Must Pass

- [ ] All 6 Mimir pods in `Running` state
- [ ] No `CrashLoopBackOff` or error states
- [ ] All logs show "Application started"
- [ ] No configuration parse errors in any logs
- [ ] No permission denied errors in any logs
- [ ] Ingester logs show "TSDB opened"
- [ ] Query frontend shows queriers connected
- [ ] Test metric successfully ingested (distributor logs)
- [ ] Test metric visible in ingester TSDB directory
- [ ] Test metric successfully queried via query frontend
- [ ] Query returns correct value (42)
- [ ] S3 bucket accessible (no connection errors)
- [ ] Resource usage stable (no memory leaks)

### 🟡 Nice to Have (May Take Time)

- [ ] Compactor showing compaction activity (requires data accumulation)
- [ ] Blocks visible in S3 bucket (requires ingester flush - 24h)
- [ ] Store gateway loading blocks (requires blocks in S3)
- [ ] Grafana dashboards showing Mimir metrics

## Troubleshooting Matrix

| Issue | Possible Cause | Solution |
|-------|---------------|----------|
| Pod stuck in Pending | Resource constraints | Check `kubectl describe pod` for scheduling issues |
| ConfigMap not updated | Operator not redeployed | Delete ConfigMap, restart operator, trigger reconcile |
| Permission denied persists | Volume not mounted | Check pod volumes, verify security context |
| Query returns empty | Metric not ingested | Check distributor/ingester logs, verify timestamp |
| S3 connection fails | Credentials missing | Check secret `mimir-secret`, verify MinIO running |
| Query Frontend shows 0 queriers | Querier not connecting | Check querier logs for connection errors |

## Rollback Procedure

If verification fails and system is broken:

```bash
# 1. Save current state for analysis
kubectl -n oculus-01 get pods -o yaml > /tmp/mimir-pods-broken.yaml
kubectl -n oculus-01 logs -l component=mimir --tail=1000 > /tmp/mimir-logs-broken.txt

# 2. Revert operator to previous version
kubectl -n oculus-operator set image deployment/oculus-operator \
  oculus-operator=northpowered/oculus-operator:previous-tag

# 3. Delete broken resources
kubectl -n oculus-01 delete statefulset mimir-ingester mimir-compactor mimir-store-gateway
kubectl -n oculus-01 delete deployment -l component=mimir

# 4. Wait for operator to recreate with old config
sleep 60

# 5. Verify rollback
kubectl -n oculus-01 get pods | grep mimir
```

## Next Steps

After successful verification:

1. **Document the fixes** in `CHANGES.md`
2. **Update deployment guides** with new requirements
3. **Create monitoring dashboards** for Mimir components
4. **Set up alerts** for component failures
5. **Plan for PersistentVolume** migration for ingester (if using emptyDir)
6. **Load testing** to verify performance under realistic workload

## Related Documentation

- [Mimir Architecture](https://grafana.com/docs/mimir/latest/references/architecture/)
- [Mimir Operations Guide](https://grafana.com/docs/mimir/latest/operators-guide/)
- [Troubleshooting Guide](https://grafana.com/docs/mimir/latest/operators-guide/run-production-environment/troubleshooting/)

---

**Congratulations!** If all checks pass, your Mimir deployment is fully operational! 🎉

