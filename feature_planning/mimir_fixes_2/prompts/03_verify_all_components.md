# Agent Prompt: Verify All Mimir Components

## Context

After fixing the memberlist syntax and ingester TSDB configuration, verify that all 6 Mimir components are operational and the complete metrics pipeline (ingestion → storage → query) is functional.

## Objective

Perform comprehensive end-to-end verification of the Mimir observability stack.

## Prerequisites

- ✅ Memberlist syntax fixed (all components using `${HOSTNAME}` or `randomize_node_name: true`)
- ✅ Ingester TSDB block removed (no `tsdb:` under `ingester`)
- ✅ All ConfigMaps regenerated
- ✅ All pods restarted

## Verification Phase 1: Component Health

### Step 1.1: Check All Pod Status

```bash
kubectl -n oculus-01 get pods | grep mimir
```

**Expected - ALL Running**:
```
mimir-compactor-0                       1/1     Running   0          5m
mimir-distributor-6cf7c544df-xxxxx      1/1     Running   0          5m
mimir-ingester-0                        1/1     Running   0          5m
mimir-querier-7866cfc99-xxxxx           1/1     Running   0          5m
mimir-query-frontend-6bbd96fbb7-xxxxx   1/1     Running   0          5m
mimir-store-gateway-0                   1/1     Running   0          5m
```

**All should be**:
- Status: `Running`
- Ready: `1/1`
- Restarts: Low or 0

### Step 1.2: Check Logs for Errors

```bash
# Check all components for errors
for component in distributor ingester querier query-frontend compactor store-gateway; do
  echo "=== $component ===" 
  kubectl -n oculus-01 logs -l microservice=$component,component=mimir --tail=10 2>&1 | grep -i "error\|failed" | head -5
done

# Check StatefulSets specifically
for pod in mimir-ingester-0 mimir-compactor-0 mimir-store-gateway-0; do
  echo "=== $pod ===" 
  kubectl -n oculus-01 logs $pod --tail=10 2>&1 | grep -i "error\|failed" | head -5
done
```

**Expected**: No critical errors (some warnings OK)

### Step 1.3: Verify Application Started

```bash
# Check all started successfully
kubectl -n oculus-01 logs -l component=mimir --tail=1000 | grep "Application started" | wc -l
```

**Expected**: Count should equal number of mimir pods (6)

## Verification Phase 2: Configuration Validation

### Step 2.1: Verify No Template Syntax Errors

```bash
# Check all ConfigMaps for proper syntax
for cm in mimir-distributor-config mimir-ingester-config mimir-querier-config \
          mimir-query-frontend-config mimir-store-gateway-config mimir-compactor-config; do
  echo "=== Checking $cm ==="
  kubectl -n oculus-01 get configmap $cm -o yaml | grep "{{ .Env" && echo "❌ Found bad syntax!" || echo "✅ OK"
done
```

**Expected**: All show "✅ OK" (no `{{ .Env` found)

### Step 2.2: Verify Ingester Has No TSDB Block

```bash
kubectl -n oculus-01 get configmap mimir-ingester-config -o yaml | grep -A 5 "ingester:" | grep "tsdb"
```

**Expected**: Empty output (no `tsdb` under `ingester`)

## Verification Phase 3: Ring Membership

### Step 3.1: Check Distributor Ring

```bash
kubectl -n oculus-01 logs -l microservice=distributor,component=mimir | grep -i "ring\|ACTIVE" | tail -5
```

**Expected**: Shows distributor registered and ACTIVE

### Step 3.2: Check Ingester Ring

```bash
kubectl -n oculus-01 logs mimir-ingester-0 | grep -i "ring\|ACTIVE\|registered" | tail -5
```

**Expected**: Shows ingester registered in ring, status ACTIVE

### Step 3.3: Check Query Frontend Querier Connection

```bash
kubectl -n oculus-01 logs -l microservice=query-frontend,component=mimir | tail -20 | grep "queriers connected"
```

**Expected**: Shows "number of queriers connected to query-frontend is 1" (or more)

## Verification Phase 4: End-to-End Ingestion Test

### Step 4.1: Port Forward to Distributor

```bash
kubectl -n oculus-01 port-forward svc/mimir-distributor 8080:8080 &
FORWARD_PID=$!
sleep 3
```

### Step 4.2: Send Test Metric

```bash
TIMESTAMP=$(date +%s)000

curl -s -X POST http://localhost:8080/api/v1/push \
  -H "Content-Type: application/json" \
  -H "X-Scope-OrgID: test" \
  -d "{
    \"series\": [{
      \"labels\": [
        {\"name\":\"__name__\",\"value\":\"mimir_test_metric\"},
        {\"name\":\"job\",\"value\":\"verification\"},
        {\"name\":\"test_id\",\"value\":\"$(date +%s)\"}
      ],
      \"samples\": [{\"timestamp\":$TIMESTAMP,\"value\":42.5}]
    }]
  }"

echo ""
echo "✅ Test metric sent at timestamp $TIMESTAMP"
```

### Step 4.3: Verify Ingestion in Logs

```bash
# Check distributor
echo "=== Distributor ==="
kubectl -n oculus-01 logs -l microservice=distributor,component=mimir --tail=20 | grep -i "push\|sample" | tail -3

# Check ingester
echo "=== Ingester ==="
kubectl -n oculus-01 logs mimir-ingester-0 --tail=20 | grep -i "sample\|series" | tail -3
```

**Expected**: Logs showing successful metric processing

### Step 4.4: Verify Data in Ingester Directory

```bash
kubectl -n oculus-01 exec mimir-ingester-0 -- ls -lah /data/
```

**Expected**: Shows `tsdb/` or `wal/` directories created by Mimir

## Verification Phase 5: End-to-End Query Test

### Step 5.1: Port Forward to Query Frontend

```bash
# Kill previous forward
kill $FORWARD_PID 2>/dev/null

# Forward to query frontend
kubectl -n oculus-01 port-forward svc/mimir-query-frontend 8081:8080 &
FORWARD_PID=$!
sleep 3
```

### Step 5.2: Query Test Metric

```bash
# Query the metric we just sent
curl -s "http://localhost:8081/prometheus/api/v1/query?query=mimir_test_metric" | jq

# Query with better formatting
curl -s "http://localhost:8081/prometheus/api/v1/query?query=mimir_test_metric" | jq '.data.result[0].value'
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
          "__name__": "mimir_test_metric",
          "job": "verification",
          "test_id": "..."
        },
        "value": [timestamp, "42.5"]
      }
    ]
  }
}
```

### Step 5.3: Verify Query Execution in Logs

```bash
echo "=== Querier ==="
kubectl -n oculus-01 logs -l microservice=querier,component=mimir --tail=20 | grep -i "query" | tail -3

echo "=== Query Frontend ==="
kubectl -n oculus-01 logs -l microservice=query-frontend,component=mimir --tail=20 | grep -i "query" | tail -3
```

**Expected**: Logs showing query execution

### Step 5.4: Clean Up Port Forwards

```bash
kill $FORWARD_PID 2>/dev/null
pkill -f "port-forward.*mimir" 2>/dev/null
```

## Verification Phase 6: Storage and S3

### Step 6.1: Verify S3 Connectivity

```bash
# Check all components can reach S3
for pod in mimir-ingester-0 mimir-compactor-0 mimir-store-gateway-0; do
  echo "=== $pod S3 connectivity ==="
  kubectl -n oculus-01 logs $pod | grep -i "s3\|storage" | grep -v "secret" | tail -3
done
```

**Expected**: No S3 connection errors

### Step 6.2: Check MinIO Bucket

```bash
# Port forward to MinIO
kubectl -n oculus-01 port-forward svc/minio 9000:9000 &
sleep 2

# Check bucket exists (using MinIO client if available in cluster)
kubectl -n oculus-01 exec -it deploy/minio -- mc ls local/custom-mimir/ 2>/dev/null | head -10

pkill -f "port-forward.*minio"
```

**Expected**: Bucket exists (may be empty initially - that's OK)

### Step 6.3: Monitor Compactor

```bash
kubectl -n oculus-01 logs mimir-compactor-0 --tail=50 | grep -i "compact\|blocks"
```

**Expected**: 
- Initially: "waiting for blocks" or "no blocks to compact" - **NORMAL**
- After hours/days: Will show actual compaction activity

## Verification Phase 7: Resource Utilization

### Step 7.1: Check CPU and Memory

```bash
kubectl -n oculus-01 top pods | grep mimir
```

**Expected ranges**:
- Distributor: 20-100m CPU, 50-200MB RAM
- Ingester: 100-500m CPU, 200MB-1GB RAM
- Querier: 50-200m CPU, 100-500MB RAM
- Query Frontend: 20-100m CPU, 50-200MB RAM
- Store Gateway: 50-200m CPU, 100-500MB RAM
- Compactor: 100m-1000m CPU, 200MB-2GB RAM (spiky)

### Step 7.2: Check Disk Usage

```bash
for pod in mimir-ingester-0 mimir-compactor-0; do
  echo "=== $pod disk usage ==="
  kubectl -n oculus-01 exec $pod -- df -h /data 2>/dev/null || echo "No /data mount"
done
```

**Expected**: Reasonable usage, not at 100%

## Success Criteria - Complete Checklist

### Critical (Must Pass)

- [ ] All 6 Mimir pods in `Running` state
- [ ] All pods show `1/1` Ready
- [ ] No ConfigMaps contain `{{ .Env.HOSTNAME }}` syntax
- [ ] Ingester config has no `tsdb` block under `ingester`
- [ ] All components show "Application started" in logs
- [ ] No YAML parse errors in any logs
- [ ] No "field not found" errors in any logs
- [ ] Test metric successfully sent to distributor
- [ ] Test metric visible in ingester data directory
- [ ] Test metric successfully queried from query frontend
- [ ] Query returns correct value (42.5)

### Important (Should Pass)

- [ ] Distributor registered in ring
- [ ] Ingester registered in ring and ACTIVE
- [ ] Query frontend shows queriers connected
- [ ] No S3 connection errors
- [ ] All components can reach MinIO/S3
- [ ] Resource usage is reasonable
- [ ] No pods restarting continuously

### Optional (Nice to Have)

- [ ] Compactor showing activity (may take hours)
- [ ] Blocks visible in S3 (may take 24h)
- [ ] Store gateway loaded blocks from S3 (needs blocks first)
- [ ] Query performance is acceptable
- [ ] Grafana dashboards showing Mimir metrics

## One-Command Full Verification

```bash
#!/bin/bash
echo "🔍 MIMIR VERIFICATION REPORT"
echo "================================"
echo ""

echo "📊 Pod Status:"
kubectl -n oculus-01 get pods | grep mimir
echo ""

echo "✅ Application Started Count:"
kubectl -n oculus-01 logs -l component=mimir --tail=500 | grep "Application started" | wc -l
echo "   (Should be 6)"
echo ""

echo "❌ Error Count:"
kubectl -n oculus-01 logs -l component=mimir --tail=500 | grep -i "level=error" | wc -l
echo "   (Should be 0 or low)"
echo ""

echo "🔗 Query Frontend Queriers:"
kubectl -n oculus-01 logs -l microservice=query-frontend,component=mimir | grep "queriers connected" | tail -1
echo ""

echo "💾 Ingester Data Directory:"
kubectl -n oculus-01 exec mimir-ingester-0 -- ls -lah /data/ 2>/dev/null || echo "   Could not access"
echo ""

echo "🎯 Ready for testing!"
```

## Troubleshooting Summary

| Issue | Check | Fix |
|-------|-------|-----|
| Pod CrashLoopBackOff | `kubectl logs <pod>` | Check for config errors, redeploy |
| Parse errors | `kubectl get cm <name> -o yaml` | Regenerate ConfigMap |
| Query returns empty | Check ingester logs | Verify metric was ingested |
| S3 errors | Check MinIO pod | Verify credentials, endpoint |
| High resource usage | `kubectl top pods` | Adjust resource limits |

## Next Steps After Verification

1. **Document the fixes** - Update `CHANGES.md` with all modifications
2. **Create monitoring** - Set up alerts for component failures
3. **Load testing** - Test with realistic metric volume
4. **Grafana integration** - Create dashboards for Mimir metrics
5. **Production readiness** - Review HA setup, backup strategy

## Related Documentation

- [Mimir Operations Guide](https://grafana.com/docs/mimir/latest/operators-guide/)
- [Mimir Troubleshooting](https://grafana.com/docs/mimir/latest/operators-guide/run-production-environment/troubleshooting/)
- [Mimir Architecture](https://grafana.com/docs/mimir/latest/references/architecture/)

---

**🎉 Congratulations!** If all checks pass, your Mimir deployment is fully operational!
