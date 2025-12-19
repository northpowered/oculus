# Bugfix: Loki Component Unavailability

## Issue Description

Loki was unavailable and not responding to queries from Grafana. Requests to Loki API endpoints were timing out or failing completely.

## Root Cause Analysis

### Investigation Steps

1. **Pod Status Check**: Verified all Loki pods were running but had multiple restarts
2. **Log Analysis**: Found "empty ring" errors in both querier and query-frontend logs
3. **API Testing**: Direct API calls to Loki endpoints timed out
4. **Configuration Review**: Analyzed ConfigMaps for all Loki microservices

### Root Causes Identified

#### 1. Query-Scheduler Missing
Both the Loki querier and query-frontend were trying to connect to a non-existent query-scheduler component:

**Querier Logs**:
```
level=error caller=ring_watcher.go:56 component=querier-scheduler-worker 
msg="error getting addresses from ring" err="empty ring"
```

**Query-Frontend Logs**:
```
level=info caller=frontend.go:316 msg="not ready: number of schedulers 
this worker is connected to is 0"
level=error caller=ring_watcher.go:56 component=frontend-scheduler-worker 
msg="error getting addresses from ring" err="empty ring"
```

The Loki deployment didn't include a query-scheduler component, but the querier and query-frontend were configured to use one by default.

#### 2. Replication Factor Mismatch
All Loki components had `replication_factor: 3` configured, but only 1 ingester was deployed:

```bash
$ kubectl get pods -n oculus-01 | grep loki-ingester | wc -l
1
```

When testing the querier directly (bypassing query-frontend):
```bash
$ curl http://loki-querier.oculus-01.svc.cluster.local:3100/loki/api/v1/labels
too many unhealthy instances in the ring
```

Loki requires at least `replication_factor` number of healthy ingesters to serve queries. With RF=3 and only 1 ingester, the ring was considered unhealthy.

## Solutions Applied

### 1. Removed Query-Scheduler Dependency

Updated the Loki querier configuration to remove `frontend_worker` configuration, allowing it to work without a query-scheduler:

```yaml
# Before (trying to connect to non-existent query-scheduler)
frontend_worker:
  frontend_address: loki-query-frontend.oculus-01.svc.cluster.local:9096
  parallelism: 10

# After (removed - querier works standalone)
# No frontend_worker configuration
```

**Note**: The query-frontend still expects a query-scheduler, so direct querier access should be used until query-scheduler is deployed or query-frontend is properly configured.

### 2. Fixed Replication Factor

Updated all Loki component configurations to use `replication_factor: 1`:

**Files Updated in Cluster**:
```bash
for component in querier query-frontend distributor ingester compactor; do
  kubectl get configmap loki-${component}-config -n oculus-01 -o yaml | \
    sed 's/replication_factor: 3/replication_factor: 1/g' | \
    kubectl apply -f -
done
```

**Pydantic Models Updated**:
- `operator/oculus_operator/configs/loki/compactor.py`
- `operator/oculus_operator/configs/loki/distributor.py`
- `operator/oculus_operator/configs/loki/ingester.py`
- `operator/oculus_operator/configs/loki/querier.py`
- `operator/oculus_operator/configs/loki/query_frontend.py`

Changed from:
```python
common=LokiCommonConfig(
    ...
    replication_factor=3,
    ...
)
```

To:
```python
common=LokiCommonConfig(
    ...
    replication_factor=1,
    ...
)
```

### 3. Restarted All Loki Components

```bash
kubectl rollout restart \
  deployment/loki-querier \
  deployment/loki-query-frontend \
  deployment/loki-distributor \
  statefulset/loki-ingester \
  statefulset/loki-compactor \
  -n oculus-01
```

## Verification

### Before Fix
```bash
$ kubectl exec -n oculus-01 deployment/grafana -- timeout 5 curl -s \
  -H "X-Scope-OrgID: default" \
  http://loki-query-frontend.oculus-01.svc.cluster.local:3100/loki/api/v1/labels
  
command terminated with exit code 143
Request timed out
```

### After Fix

**Querier (Direct Access)**:
```bash
$ kubectl exec -n oculus-01 deployment/grafana -- curl -s \
  -H "X-Scope-OrgID: default" \
  http://loki-querier.oculus-01.svc.cluster.local:3100/loki/api/v1/labels
  
{"status":"success"}
```

**Pod Status**:
```bash
$ kubectl get pods -n oculus-01 | grep loki
loki-compactor-0                          1/1     Running   0             80s
loki-distributor-5bbfd9c76d-zbhvt         1/1     Running   0             80s
loki-ingester-0                           1/1     Running   0             80s
loki-querier-667f6ff544-4sntl             1/1     Running   0             80s
loki-query-frontend-cb8488846-h8zkr       1/1     Running   0             80s
```

All pods running without restarts!

## Known Limitations

### Query-Frontend Still Unavailable
The query-frontend is still trying to connect to a query-scheduler that doesn't exist. Queries work when accessing the querier directly, but not through the query-frontend.

**Workarounds**:
1. **Use querier directly**: Configure Grafana datasource to point to `http://loki-querier:3100` instead of `http://loki-query-frontend:3100`
2. **Deploy query-scheduler** (recommended for production): Add a Loki query-scheduler component to the deployment
3. **Configure direct worker connection**: Update query-frontend to accept direct worker connections without scheduler

## Architecture Notes

### Loki 2.9.0 Query Architecture

Loki supports two query patterns:

1. **With Query-Scheduler (Recommended for Scale)**:
   ```
   Grafana → Query-Frontend → Query-Scheduler → Querier → Ingester/Store
   ```
   - Query-scheduler load-balances queries across queriers
   - Better for high-volume deployments

2. **Without Query-Scheduler (Simpler)**:
   ```
   Grafana → Querier → Ingester/Store
   ```
   - Direct querier access
   - Simpler for small deployments
   - Currently working configuration

### Replication Factor Guidelines

- **Development**: `replication_factor: 1` (current setting)
  - Single ingester
  - No data redundancy
  - Suitable for testing

- **Production**: `replication_factor: 3`
  - Requires 3+ ingesters
  - Data replicated across instances
  - High availability

## Next Steps

1. ✅ Fix querier configuration (completed)
2. ✅ Fix replication factor mismatch (completed)
3. 🔄 Deploy Loki query-scheduler component (optional)
4. 📝 Update Grafana datasource to use querier directly
5. 📚 Document Loki architecture and query patterns
6. 🔍 Consider adding query-scheduler for production deployments

## Related Issues

- Similar to Mimir "empty ring" issue (fixed separately)
- Both Mimir and Loki had misconfigured replication factors
- Mimir uses query-scheduler (deployed), Loki does not (yet)

## Impact

- **Before**: Loki completely unavailable, no log queries possible
- **After**: Loki queries work via direct querier access
- **Logs**: Can now query logs from Grafana (via querier endpoint)

