# Mimir Fixes Implementation Checklist

## Overview

Track progress of all Mimir component fixes. Check off items as they are completed.

## Pre-Implementation Checklist

- [ ] Operator code backed up (committed to git)
- [ ] Current deployment state documented
- [ ] MinIO/S3 storage verified as operational
- [ ] Consul service mesh verified as operational
- [ ] Have access to kubectl and operator rebuild tools

## Phase 1: Configuration Fixes (Priority: P0)

### Fix 1: Querier Configuration

**Status**: ⬜ Not Started | ⏳ In Progress | ✅ Complete | ❌ Failed

- [ ] Read current `MimirQuerierConfig` in `mimir_config.py`
- [ ] Remove `query_timeout` field from querier block
- [ ] Remove `engine` block from querier block
- [ ] Remove `ring` block from querier block
- [ ] Update `limits` block (remove deprecated fields)
- [ ] Verify remaining configuration is valid
- [ ] Rebuild operator: `cd operator && make build`
- [ ] Delete querier ConfigMap: `kubectl -n oculus-01 delete configmap mimir-querier-config`
- [ ] Restart operator pod
- [ ] Trigger reconciliation
- [ ] Delete querier pod to reload config
- [ ] Verify querier pod starts successfully
- [ ] Check logs for "Application started"
- [ ] Verify no configuration errors in logs

**Verification**:
```bash
kubectl -n oculus-01 get pod -l microservice=querier,component=mimir
kubectl -n oculus-01 logs -l microservice=querier,component=mimir --tail=50
```

**Expected**: Pod Running, logs show "Application started", no parse errors

---

### Fix 2: Store Gateway Configuration

**Status**: ⬜ Not Started | ⏳ In Progress | ✅ Complete | ❌ Failed

- [ ] Read current `MimirStoreGatewayConfig` in `mimir_config.py`
- [ ] Remove `max_chunks_per_query` from limits block
- [ ] Remove `max_query_length` from limits block
- [ ] Verify rest of configuration is intact
- [ ] Rebuild operator: `cd operator && make build`
- [ ] Delete store gateway ConfigMap
- [ ] Restart operator pod
- [ ] Trigger reconciliation
- [ ] Delete store gateway pod
- [ ] Verify store gateway pod starts successfully
- [ ] Check logs for "Application started"
- [ ] Verify S3 connection successful

**Verification**:
```bash
kubectl -n oculus-01 get pod mimir-store-gateway-0
kubectl -n oculus-01 logs mimir-store-gateway-0 --tail=50
```

**Expected**: Pod Running, logs show "Application started", S3 sync successful

---

## Phase 2: Volume Fixes (Priority: P0/P1)

### Fix 3: Ingester TSDB Volume

**Status**: ⬜ Not Started | ⏳ In Progress | ✅ Complete | ❌ Failed

- [ ] Modify `_build_statefulset` in `mimir_builder.py`
- [ ] Add conditional logic for microservice-specific volumes
- [ ] Add data volume for ingester: `VolumeSpec(name="data", empty_dir=...)`
- [ ] Modify `_create_container` in `mimir_builder.py`
- [ ] Add data volume mount: `VolumeMountSpec(name="data", mount_path="/data")`
- [ ] Update `MimirIngesterConfig` in `mimir_config.py`
- [ ] Add `tsdb.dir: /data/tsdb` configuration
- [ ] Rebuild operator: `cd operator && make build`
- [ ] Delete ingester ConfigMap
- [ ] Restart operator pod
- [ ] Trigger reconciliation
- [ ] Delete ingester StatefulSet: `kubectl -n oculus-01 delete sts mimir-ingester`
- [ ] Wait for StatefulSet recreation (30s)
- [ ] Verify ingester pod starts successfully
- [ ] Check logs for "TSDB opened"
- [ ] Verify `/data` volume is mounted and writable

**Verification**:
```bash
kubectl -n oculus-01 get pod mimir-ingester-0
kubectl -n oculus-01 logs mimir-ingester-0 --tail=50 | grep TSDB
kubectl -n oculus-01 exec mimir-ingester-0 -- ls -la /data
kubectl -n oculus-01 exec mimir-ingester-0 -- touch /data/test
```

**Expected**: Pod Running, "TSDB opened" in logs, `/data` writable

---

### Fix 4: Compactor Data Volume

**Status**: ⬜ Not Started | ⏳ In Progress | ✅ Complete | ❌ Failed

- [ ] Verify `_build_statefulset` has conditional volume logic (from Fix 3)
- [ ] Add data volume for compactor in volumes list
- [ ] Verify `_create_container` has data mount (from Fix 3)
- [ ] Update `MimirCompactorConfig` in `mimir_config.py`
- [ ] Add `data_dir: /data/compactor` configuration
- [ ] Rebuild operator: `cd operator && make build`
- [ ] Delete compactor ConfigMap
- [ ] Restart operator pod
- [ ] Trigger reconciliation
- [ ] Delete compactor StatefulSet: `kubectl -n oculus-01 delete sts mimir-compactor`
- [ ] Wait for StatefulSet recreation (30s)
- [ ] Verify compactor pod starts successfully
- [ ] Check logs for "compactor started"
- [ ] Verify `/data` volume is mounted and writable

**Verification**:
```bash
kubectl -n oculus-01 get pod mimir-compactor-0
kubectl -n oculus-01 logs mimir-compactor-0 --tail=50 | grep compactor
kubectl -n oculus-01 exec mimir-compactor-0 -- ls -la /data
```

**Expected**: Pod Running, "compactor started" in logs, `/data` writable

---

## Phase 3: End-to-End Verification (Priority: P0)

### Verification Tasks

**Status**: ⬜ Not Started | ⏳ In Progress | ✅ Complete | ❌ Failed

- [ ] All pods in Running state
- [ ] No CrashLoopBackOff errors
- [ ] All logs show "Application started"
- [ ] No configuration errors in any logs
- [ ] No permission denied errors
- [ ] Ingester has TSDB open
- [ ] Query frontend shows queriers connected
- [ ] Services are accessible
- [ ] Health endpoints respond
- [ ] Ring membership correct (all components registered)

**Ingestion Test**:
- [ ] Port forward to distributor
- [ ] Send test metric
- [ ] Verify in distributor logs
- [ ] Verify in ingester logs
- [ ] Check TSDB directory for data

**Query Test**:
- [ ] Port forward to query frontend
- [ ] Query test metric
- [ ] Verify response contains data
- [ ] Check querier logs for query execution
- [ ] Verify query frontend routed request

**Storage Test**:
- [ ] Check S3/MinIO for blocks (may be empty initially - OK)
- [ ] Verify compactor can access S3
- [ ] Monitor compactor logs for activity
- [ ] Check resource utilization is stable

**Checklist**: See [`prompts/05_verify_deployment.md`](./prompts/05_verify_deployment.md) for detailed steps

---

## Post-Implementation Tasks

### Documentation

- [ ] Update `CHANGES.md` with all modifications
- [ ] Document new volume requirements
- [ ] Update deployment guide
- [ ] Add troubleshooting notes
- [ ] Create runbook for common issues

### Monitoring

- [ ] Create Grafana dashboard for Mimir metrics
- [ ] Set up alerts for component failures
- [ ] Set up alerts for ingestion lag
- [ ] Set up alerts for query performance
- [ ] Monitor storage growth

### Future Enhancements

- [ ] Plan ingester PersistentVolume migration (if using emptyDir)
- [ ] Evaluate compactor resource requirements
- [ ] Tune retention policies
- [ ] Performance testing with realistic load
- [ ] HA configuration (multi-replica)

---

## Success Criteria

### Must Have (Blocking)

- [x] All 6 Mimir pods Running
- [x] No configuration errors
- [x] No permission errors
- [x] Metrics can be ingested
- [x] Metrics can be queried
- [x] Data persists (TSDB functional)

### Should Have (Important)

- [x] Query Frontend shows queriers connected
- [x] Compactor starts successfully
- [x] S3 connectivity verified
- [x] Resource usage stable

### Nice to Have (Can Wait)

- [ ] Blocks compacted in S3
- [ ] Historical queries working
- [ ] Grafana integration verified
- [ ] Performance benchmarks done

---

## Rollback Information

### If Fixes Fail

**Revert Command**:
```bash
git checkout HEAD~1 operator/oculus_operator/templates/mimir_config.py
git checkout HEAD~1 operator/oculus_operator/builders/mimir_builder.py
cd operator && make build
kubectl -n oculus-operator delete pod -l app=oculus-operator
```

**Verify Rollback**:
```bash
kubectl -n oculus-01 get pods | grep mimir
kubectl -n oculus-01 logs -l component=mimir --tail=20
```

### Backup Before Starting

```bash
# Save current state
kubectl -n oculus-01 get all -l component=mimir -o yaml > mimir-backup-$(date +%s).yaml
kubectl -n oculus-01 get configmap -l component=mimir -o yaml >> mimir-backup-$(date +%s).yaml

# Save operator code
cd operator
git add -A
git commit -m "Backup before Mimir fixes"
git tag before-mimir-fixes-$(date +%s)
```

---

## Progress Tracking

### Overall Status

| Phase | Status | Completion | Notes |
|-------|--------|------------|-------|
| Phase 1: Config Fixes | ⬜ Not Started | 0/2 | Querier + Store Gateway |
| Phase 2: Volume Fixes | ⬜ Not Started | 0/2 | Ingester + Compactor |
| Phase 3: Verification | ⬜ Not Started | 0/1 | E2E testing |
| **Total** | **⬜ Not Started** | **0/5** | **0%** |

### Time Tracking

| Phase | Estimated | Actual | Delta |
|-------|-----------|--------|-------|
| Phase 1 | 30 min | - | - |
| Phase 2 | 40 min | - | - |
| Phase 3 | 20 min | - | - |
| **Total** | **90 min** | **-** | **-** |

---

## Notes

### Lessons Learned

_(Fill in after implementation)_

- What went well:
- What could be improved:
- Unexpected issues:
- Time estimates accuracy:

### Related Issues

- Link to GitHub issues:
- Link to discussion:
- Link to previous fixes:

---

**Last Updated**: 2025-11-12  
**Status**: Planning Complete, Implementation Pending  
**Next Action**: Start with Phase 1, Fix 1 (Querier Configuration)

