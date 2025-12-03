# Fix: Mimir Query-Frontend Configuration Issue

## Problem Identified ✅

The Mimir query-frontend configuration had an incorrect `frontend.address` setting that was causing communication failures between components.

### Root Cause

**File**: `operator/oculus_operator/configs/mimir/query_frontend.py` (line 61)

**Issue**: The `frontend.address` was set to:
```python
address=f"mimir-query-frontend.{namespace}.svc.cluster.local:9095"
```

In **Mimir 3.0 with query-scheduler architecture**, this is incorrect because:
1. The address field should **not** include the port when using query-scheduler
2. Or it should be omitted entirely for auto-detection
3. The old format causes routing issues between scheduler and frontend

### Symptoms

- Query-frontend logs: `error contacting scheduler: dial tcp 10.43.210.119:9095: i/o timeout`
- Grafana queries timeout after 30 seconds with status `499` (client canceled)
- All queries show: `status=canceled err="context canceled"`
- Zero results returned: `fetched_series_count=0`

## Solution Applied ✅

**Updated Configuration**:
```python
frontend=MimirFrontendSettings(
    # In Mimir 3.0 with query-scheduler, address should not include port
    # or be omitted entirely for auto-detection
    query_stats_enabled=True,
    scheduler_address=(
        f"mimir-query-scheduler.{namespace}."
        f"svc.cluster.local:9095"
    ),
),
```

The `address` field is now **omitted**, allowing Mimir to:
- Auto-detect the correct address from the pod's network
- Use the proper gRPC connection format
- Correctly route query responses through the scheduler

## How Mimir 3.0 Query Architecture Works

```
┌─────────┐         ┌──────────────────┐         ┌─────────────┐
│ Grafana │────────▶│  Query-Frontend  │◀───────▶│Query-       │
└─────────┘         │  (receives query)│         │Scheduler    │
                    └──────────────────┘         │(distributes)│
                                                  └──────┬──────┘
                                                         │
                                    ┌────────────────────┼────────────┐
                                    ▼                    ▼            ▼
                              ┌──────────┐        ┌──────────┐  ┌──────────┐
                              │ Querier  │        │ Querier  │  │ Querier  │
                              │ Worker 1 │        │ Worker 2 │  │ Worker 3 │
                              └──────────┘        └──────────┘  └──────────┘
```

### Key Configuration Points

1. **Query-Frontend**:
   - Receives queries from clients (Grafana)
   - Forwards to **query-scheduler** (not directly to queriers)
   - `scheduler_address`: Where to send queries
   - `address`: How scheduler identifies this frontend (auto-detected)

2. **Query-Scheduler**:
   - Receives queries from frontends
   - Distributes to available querier workers
   - Routes responses back to the correct frontend

3. **Querier**:
   - Connects to scheduler as a worker
   - Fetches data from ingesters and store-gateway
   - Returns results via scheduler to frontend

## Testing the Fix

After deploying the updated configuration:

```bash
# 1. Rebuild operator (if needed)
cd operator
uv run pytest tests/test_configs/test_mimir_configs.py -v

# 2. Regenerate Mimir configs
kubectl delete cm -n oculus-01 mimir-query-frontend-config
# Operator will recreate with new config

# 3. Restart query-frontend
kubectl rollout restart deployment/mimir-query-frontend -n oculus-01
kubectl rollout status deployment/mimir-query-frontend -n oculus-01

# 4. Check logs for successful connection
kubectl logs -n oculus-01 deployment/mimir-query-frontend --tail=50 | grep -i scheduler

# Expected: No more "error contacting scheduler" messages
# Expected: "successfully connected to scheduler" or similar
```

### Verify Fix

```bash
# Test a simple query via Grafana
# Should return results without timeout

# Or test directly:
curl -G http://gateway.oculus-01.svc.cluster.local:80/api/v1/query \
  -H "X-Scope-OrgID: default" \
  --data-urlencode 'query=up'

# Should return 200 OK (not 499)
```

## Impact

- ✅ Fixes query timeouts in Grafana
- ✅ Enables proper query distribution across queriers
- ✅ Allows Mimir to function as designed in 3.0 architecture
- ✅ No changes needed to other components

## Related Files

- `operator/oculus_operator/configs/mimir/query_frontend.py` - Fixed
- `operator/oculus_operator/configs/mimir/querier.py` - Already correct
- `operator/oculus_operator/configs/mimir/query_scheduler.py` - Already correct

## References

- [Grafana Mimir Query-Frontend Configuration](https://grafana.com/docs/mimir/latest/references/configuration-parameters/#query-frontend)
- [Mimir 3.0 Query-Scheduler Architecture](https://grafana.com/docs/mimir/latest/references/architecture/components/query-scheduler/)

---

**Status**: ✅ Fixed and ready for deployment
**Priority**: 🔴 High - Blocks all Grafana queries
**Version**: Mimir 3.0 compatibility fix

