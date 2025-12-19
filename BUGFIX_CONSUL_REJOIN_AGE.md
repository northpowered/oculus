# Bugfix: Consul "Server Rejoin Age Too Old" Issue

**Date**: December 19, 2025  
**Namespace**: `oculus-01`  
**Severity**: Critical - Cascading failure affecting Loki and Mimir  

---

## Problem Summary

All Loki and Mimir components in the `oculus-01` namespace were in `CrashLoopBackOff`/`Error` state due to a failed Consul cluster.

### Symptoms

```bash
$ kubectl get pods -n oculus-01
# All Loki components: CrashLoopBackOff (80+ restarts)
# All Mimir components: CrashLoopBackOff (80+ restarts)
# Consul pods (0/3): Running but not ready (4 restarts each)
# Tempo, Grafana, Gateway: Working normally ✅
```

### Error Messages

**Consul Logs:**
```
[ERROR] agent: startup error: error="refusing to rejoin cluster because server has been 
offline for more than the configured server_rejoin_age_max (168h0m0s) - consider wiping 
your data dir"
```

**Loki/Mimir Logs:**
```
level=error msg="unable to initialise ring state: Get \"http://consul.oculus-01.svc.cluster.local:8500/v1/kv/loki/ring?consistent=\": 
dial tcp 10.43.154.52:8500: connect: connection refused"
```

---

## Root Cause Analysis

### Primary Failure: Consul Cluster State

1. **Consul has persistent storage** via StatefulSet PVCs (data-consul-0, data-consul-1, data-consul-2)
2. **Cluster was offline for >7 days** (168 hours = default `server_rejoin_age_max`)
3. **Stale cluster membership data** in PVCs prevented cluster reformation
4. **Consul's safety mechanism** refuses to rejoin with very old state to prevent data inconsistencies

### Cascading Failures: Loki & Mimir

**Architecture Context:**
- Loki and Mimir use **distributed hash rings** for data sharding and replication
- Ring membership is stored in **Consul KV store** for coordination
- Without Consul, components cannot:
  - Join the ring
  - Discover other instances
  - Coordinate data placement
  - Handle failover

**Dependency Chain:**
```
Consul Cluster Failed
    ↓
Ring KV Store Unavailable
    ↓
Loki Components: distributor, ingester, querier, compactor → CrashLoopBackOff
Mimir Components: distributor, ingester, querier, compactor → CrashLoopBackOff
```

**Components NOT Affected:**
- ✅ **Tempo**: Uses memberlist (gossip protocol) instead of Consul
- ✅ **Grafana**: Frontend, doesn't depend on Consul
- ✅ **Gateway**: API gateway, independent service
- ✅ **MinIO**: Object storage, independent service

---

## Solution

### Immediate Fix (Applied)

**Script**: `scripts/fix-consul-rejoin-issue.sh`

```bash
# Run the automated fix script
./scripts/fix-consul-rejoin-issue.sh oculus-01
```

**Manual Steps** (if script fails):
```bash
# 1. Scale down Consul
kubectl scale statefulset consul -n oculus-01 --replicas=0

# 2. Wait for pods to terminate
kubectl wait --for=delete pod -l app=consul -n oculus-01 --timeout=120s

# 3. Delete stale PVCs (wipes old cluster state)
kubectl delete pvc -n oculus-01 data-consul-0 data-consul-1 data-consul-2

# 4. Scale up Consul
kubectl scale statefulset consul -n oculus-01 --replicas=3

# 5. Wait for Consul cluster to bootstrap
kubectl wait --for=condition=ready pod/consul-0 -n oculus-01 --timeout=300s
kubectl wait --for=condition=ready pod/consul-1 -n oculus-01 --timeout=300s
kubectl wait --for=condition=ready pod/consul-2 -n oculus-01 --timeout=300s

# 6. Verify cluster formation
kubectl exec -n oculus-01 consul-0 -- consul members

# 7. Monitor dependent components
kubectl get pods -n oculus-01 -w
```

### Configuration Fix (Applied)

**File**: `operator/oculus_operator/templates/consul_config.py`

Added settings to improve cluster resilience:

```python
config = {
    # ... existing config ...
    "acl": {
        "enabled": False,
        "default_policy": "allow",
        "enable_token_persistence": False  # NEW
    },
    "telemetry": {  # NEW
        "prometheus_retention_time": "60s",
        "disable_hostname": True
    },
    # Prevent "rejoin age too old" errors
    "leave_on_terminate": False,        # NEW
    "skip_leave_on_interrupt": True,    # NEW
    "rejoin_after_leave": True          # NEW
}
```

**What These Settings Do:**

1. **`leave_on_terminate: false`**
   - Prevents Consul from sending "leave" on graceful shutdown
   - Allows faster rejoin after restart

2. **`skip_leave_on_interrupt: true`**
   - On SIGINT/SIGTERM, don't send leave message
   - Treats shutdown as temporary failure, not permanent departure

3. **`rejoin_after_leave: true`**
   - Allows server to rejoin cluster even after it left
   - More permissive for development/testing environments

4. **`enable_token_persistence: false`**
   - Disables ACL token caching to disk
   - Reduces state that can become stale

**Note**: These settings make Consul more resilient to restarts but don't prevent the `server_rejoin_age_max` issue if offline >7 days. For production, consider:
- Monitoring cluster health
- Automated backups
- Disaster recovery procedures

---

## Impact Analysis

### Data Loss Assessment

**Consul KV Store:**
- ✅ **Safe to wipe**: Ring membership is ephemeral state
- ✅ **Rebuilt automatically**: Loki/Mimir re-register with rings on startup
- ⚠️ **Temporary impact**: Brief unavailability during cluster reformation

**Loki Data:**
- ✅ **No data loss**: Logs stored in MinIO (object storage)
- ✅ **Ring rebuilds**: Ingesters rejoin with existing data

**Mimir Data:**
- ✅ **No data loss**: Metrics stored in MinIO (object storage)  
- ✅ **Ring rebuilds**: Ingesters rejoin with existing data

**Why This is Safe:**
- Consul stores **coordination metadata** only (ring membership, token ranges)
- Actual observability data lives in **MinIO** (persistent)
- Components **reconstruct ring state** from their local data on startup

---

## Prevention Measures

### Short-Term (Implemented)

1. ✅ **Configuration improvements** to reduce cluster state sensitivity
2. ✅ **Automated fix script** for quick recovery
3. ✅ **Documentation** for operational procedures

### Long-Term (Recommended)

1. **Monitoring**:
   ```bash
   # Add alerts for Consul cluster health
   - alert: ConsulClusterDown
     expr: up{job="consul"} == 0
     for: 5m
   ```

2. **Alternative Coordination**:
   - Consider switching to **memberlist** (gossip-based) like Tempo uses
   - Pros: No external dependencies, more resilient
   - Cons: Different tradeoffs for consistency

3. **Backup/Restore**:
   ```bash
   # Automated Consul snapshots (if using ACL/config data)
   consul snapshot save backup.snap
   consul snapshot restore backup.snap
   ```

4. **Chaos Testing**:
   - Regularly test extended downtime scenarios
   - Validate recovery procedures

---

## Related Issues

- **Initial Consul Implementation**: `aimd/operator/docs/CONSUL_IMPLEMENTATION_REVIEW.md`
- **PVC Setup**: `aimd/operator/docs/CONSUL_IMPROVEMENTS_APPLIED.md`
- **Headless Service**: `aimd/operator/docs/CONSUL_HEADLESS_SERVICE_FIX.md`

---

## Verification Commands

```bash
# Check Consul cluster health
kubectl exec -n oculus-01 consul-0 -- consul members

# Expected output:
# Node      Address          Status  Type    Build   Protocol  DC      Partition  Segment
# consul-0  10.42.x.x:8301  alive   server  1.20.1  2         oculus  default    <all>
# consul-1  10.42.x.x:8301  alive   server  1.20.1  2         oculus  default    <all>
# consul-2  10.42.x.x:8301  alive   server  1.20.1  2         oculus  default    <all>

# Check Loki ring
kubectl exec -n oculus-01 loki-ingester-0 -- wget -qO- http://localhost:3100/ring | grep -o "ACTIVE" | wc -l
# Should output: 3 (number of ingesters)

# Check Mimir ring  
kubectl exec -n oculus-01 mimir-ingester-0 -- wget -qO- http://localhost:8080/ingester/ring | grep -o "ACTIVE" | wc -l
# Should output: 3 (number of ingesters)

# Check all pods
kubectl get pods -n oculus-01
# All pods should be Running/Ready
```

---

## Lessons Learned

1. **Persistent state + long downtime = cluster coordination challenges**
2. **Consul's safety mechanisms** can prevent automatic recovery (by design)
3. **Understanding dependency chains** is critical for debugging cascading failures
4. **Tempo's memberlist approach** avoided this issue entirely
5. **Documentation and automation** reduce MTTR (Mean Time To Recovery)

---

## Action Items

- [x] Fix immediate Consul cluster failure
- [x] Update Consul configuration template
- [x] Create automated recovery script
- [x] Document root cause and solution
- [ ] Add Consul health monitoring alerts
- [ ] Evaluate memberlist migration for Loki/Mimir
- [ ] Create disaster recovery playbook
- [ ] Add chaos testing to CI/CD

---

## References

- [Consul Server Rejoin Age Max](https://developer.hashicorp.com/consul/docs/agent/config/config-files#server_rejoin_age_max)
- [Consul Autopilot](https://developer.hashicorp.com/consul/docs/architecture/autopilot)
- [Loki Hash Ring](https://grafana.com/docs/loki/latest/fundamentals/architecture/rings/)
- [Mimir Hash Ring](https://grafana.com/docs/mimir/latest/references/architecture/hash-ring/)


