# Fix: Mimir Memberlist Communication Issue (K3d)

## Problem Identified ✅

**Root Cause**: Mimir services are **missing port 7946** (memberlist gossip protocol).

### Evidence from Logs

```
line 945: Failed to join 10.43.32.131:7946: dial tcp i/o timeout
```

### Current Service Configuration

```bash
$ kubectl get svc -n oculus-01 | grep mimir
mimir-ingester           ClusterIP  10.43.36.83   <none>  8080/TCP,9095/TCP   # ❌ Missing 7946!
mimir-querier            ClusterIP  10.43.32.131  <none>  8080/TCP,9095/TCP   # ❌ Missing 7946!
mimir-store-gateway      ClusterIP  10.43.165.179 <none>  8080/TCP,9095/TCP   # ❌ Missing 7946!
```

**Should be**:
```
8080/TCP,9095/TCP,7946/TCP
```

## What is Memberlist?

Memberlist is Hashicorp's gossip protocol used by Mimir for:
- Ring membership discovery
- Component coordination
- Distributed state synchronization
- Service discovery without Consul

### Ports Used by Mimir

| Port | Protocol | Purpose |
|------|----------|---------|
| 8080 | HTTP | REST API, metrics, health checks |
| 9095 | gRPC | Component-to-component communication |
| 7946 | TCP/UDP | Memberlist gossip protocol |

## Solution: Add Port 7946 to All Mimir Services

### Services That Need memberlist Port

1. ✅ **mimir-distributor** - Needs to discover ingesters
2. ✅ **mimir-ingester** - Needs to join ingester ring  
3. ✅ **mimir-querier** - Needs to discover ingesters/store-gateways
4. ✅ **mimir-store-gateway** - Needs to join store-gateway ring
5. ✅ **mimir-compactor** - Needs to coordinate compaction
6. ⚠️ **mimir-query-frontend** - Optional (doesn't use memberlist directly)
7. ⚠️ **mimir-query-scheduler** - Optional (doesn't use memberlist directly)

### Code Changes Required

**File**: `operator/oculus_operator/builders/mimir_builder.py`

**Update ALL service definitions** (7 occurrences at lines: 172, 201, 230, 259, 306, 335, 364):

```python
# OLD (missing memberlist port)
ports=[
    {"name": "http", "port": 8080, "targetPort": 8080},
    {"name": "grpc", "port": 9095, "targetPort": 9095},
]

# NEW (with memberlist port)
ports=[
    {"name": "http", "port": 8080, "targetPort": 8080},
    {"name": "grpc", "port": 9095, "targetPort": 9095},
    {"name": "memberlist", "port": 7946, "targetPort": 7946},
]
```

### Components to Update

1. **Distributor** (line ~170-173)
2. **Ingester** (line ~199-202) 
3. **Querier** (line ~228-231)
4. **Query-Frontend** (line ~257-260)
5. **Query-Scheduler** (line ~304-307)
6. **Store-Gateway** (line ~333-336)
7. **Compactor** (line ~362-365)

## Why This Matters for K3d

In **K3d** (Docker-based Kubernetes):
- Pod-to-pod communication goes through Docker bridge network
- Services act as DNS endpoints with port forwarding
- If a port isn't in the service definition, **Kubernetes won't route it**
- Even though pods listen on 7946, the service doesn't expose it

### K3d Specifics

Unlike cloud Kubernetes where CNI handles all pod networking:
- K3d uses Docker's network stack
- Services are essential for inter-pod discovery
- Missing service ports = connection refused/timeout

## Testing After Fix

### 1. Verify Services Have Port 7946

```bash
kubectl get svc -n oculus-01 -o wide | grep mimir
# Should show: 8080/TCP,9095/TCP,7946/TCP
```

### 2. Check Memberlist Joins Successfully

```bash
kubectl logs -n oculus-01 mimir-querier-<pod> | grep -i memberlist
# Should see: "successfully joined memberlist cluster"
# Should NOT see: "i/o timeout" on port 7946
```

### 3. Verify Ring Membership

```bash
# Check ingester ring
curl http://mimir-ingester.oculus-01:8080/ring

# Check store-gateway ring  
curl http://mimir-store-gateway.oculus-01:8080/store-gateway/ring
```

## Impact

### Before Fix
- ❌ Memberlist can't communicate
- ❌ Pods can't discover each other via gossip
- ⚠️ Some queries may fail
- ⚠️ Ring membership incomplete

### After Fix
- ✅ Memberlist gossip works
- ✅ Full ring discovery
- ✅ All queries work correctly
- ✅ Distributed coordination functional

## Implementation Steps

1. Update `mimir_builder.py` - Add port 7946 to all services
2. Rebuild operator (if needed) or patch existing services:
   ```bash
   # Option 1: Update operator and redeploy
   # Option 2: Patch services directly
   kubectl patch svc mimir-ingester -n oculus-01 -p '
   {
     "spec": {
       "ports": [
         {"name": "http", "port": 8080, "targetPort": 8080},
         {"name": "grpc", "port": 9095, "targetPort": 9095},
         {"name": "memberlist", "port": 7946, "targetPort": 7946}
       ]
     }
   }'
   ```

3. Restart affected pods:
   ```bash
   kubectl rollout restart statefulset/mimir-ingester -n oculus-01
   kubectl rollout restart deployment/mimir-querier -n oculus-01
   kubectl rollout restart statefulset/mimir-store-gateway -n oculus-01
   ```

4. Verify logs show successful memberlist join

---

**Status**: 🔴 Critical Fix Required
**Priority**: High - Blocks full Mimir functionality  
**Environment**: K3d (Docker-based Kubernetes)
**Root Cause**: Missing service port definitions

