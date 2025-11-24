# Mimir Deployment Issues - Executive Summary

## Current Situation

**Date**: 2025-11-12  
**Status**: 🔴 **CRITICAL** - Mimir metrics system is non-functional

### Impact Assessment

| Capability | Status | Business Impact |
|------------|--------|-----------------|
| Metric Ingestion | ❌ Broken | Cannot collect any metrics from applications |
| Metric Queries | ❌ Broken | Cannot view dashboards or create alerts |
| Historical Data | ❌ Broken | Cannot access long-term metrics storage |
| Storage Compaction | ❌ Broken | Storage will grow unbounded |

**Bottom Line**: The entire observability metrics pipeline is down.

## Problem Breakdown

### Critical Path Blockers

1. **Ingester (P0 - Critical)**
   - **Problem**: Cannot write to `/tsdb/` directory
   - **Consequence**: No metrics are being stored - **complete data loss**
   - **Time to Fix**: 15-20 minutes
   - **Complexity**: Medium (volume mounting)

2. **Querier (P0 - Critical)**
   - **Problem**: Invalid configuration fields for Mimir 2.15.0
   - **Consequence**: No queries can be executed - **no dashboards work**
   - **Time to Fix**: 10-15 minutes
   - **Complexity**: Low (config update)

### Secondary Failures

3. **Store Gateway (P1 - High)**
   - **Problem**: Invalid configuration fields for Mimir 2.15.0
   - **Consequence**: Cannot access historical metrics beyond 24h
   - **Time to Fix**: 5-10 minutes
   - **Complexity**: Low (config update)

4. **Compactor (P1 - High)**
   - **Problem**: Cannot write to `/data-compactor/` directory
   - **Consequence**: Block storage not compacted - **storage bloat**
   - **Time to Fix**: 10-15 minutes
   - **Complexity**: Medium (volume mounting)

### Working Components

✅ **Distributor**: Operational (receives metrics, forwards to ingesters - but ingesters are down)  
✅ **Query Frontend**: Operational (accepts queries, forwards to queriers - but queriers are down)

## Root Causes

### 1. Configuration Schema Changes (Mimir 2.15.0)
When we updated to Mimir 2.15.0, several configuration fields were deprecated or moved:
- **Querier**: `query_timeout`, `engine`, `ring` fields removed
- **Limits**: `max_chunks_per_query`, `max_query_length`, `max_query_series` moved/renamed
- **Why it happened**: Configuration templates weren't updated to match new schema
- **Verification needed**: Check official Mimir 2.15.0 documentation

### 2. Missing Writable Volumes
Components need to write to local directories for caching and temporary storage:
- **Ingester**: Requires `/tsdb/` for WAL (Write-Ahead Log) and in-memory series
- **Compactor**: Requires `/data-compactor/` for temporary files during compaction
- **Current state**: Only `/tmp` and `/etc/mimir` (read-only) are mounted
- **Why it happened**: Initially focused on stateless operation, but these components need state

### 3. Non-Root Security Context
Containers run as UID 10001 (non-root) for security:
- **Current working directory** (`.`) is not writable by this user
- **Mimir defaults** assume writable current directory
- **Solution**: Either mount volumes at specific paths OR change working directory

## Recommended Fix Order

### Phase 1: Configuration Fixes (30 minutes)
**Goal**: Get querier and store gateway running to enable queries

1. **Fix Querier Config** (15 min)
   - Remove deprecated fields
   - Update limits section
   - Test with Mimir 2.15.0 schema

2. **Fix Store Gateway Config** (15 min)
   - Update limits section  
   - Verify S3 connectivity

**Expected Result**: Query path becomes operational (can query recently ingested data from distributor memory)

### Phase 2: Volume Fixes (40 minutes)
**Goal**: Enable persistent metric storage and compaction

3. **Add Ingester Volume** (25 min)
   - Decision: emptyDir vs PersistentVolume
   - Recommended: **PersistentVolume** (5-10Gi per pod) for data durability
   - Mount at `/tsdb`
   - Update StatefulSet volumeClaimTemplates

4. **Add Compactor Volume** (15 min)
   - Use emptyDir (compactor is stateless, just needs temp space)
   - Mount at `/data-compactor`
   - Update StatefulSet volumes

**Expected Result**: Full metrics pipeline operational

### Phase 3: Verification (20 minutes)
5. **End-to-End Testing**
   - Send test metrics
   - Query recent metrics
   - Query historical metrics
   - Verify compaction is running
   - Check storage utilization

## Success Criteria

- [ ] All 6 Mimir pods in `Running` state
- [ ] No error logs in any Mimir component
- [ ] Test metric successfully ingested (visible in distributor logs)
- [ ] Test metric successfully queried (via query frontend)
- [ ] Compactor showing compaction activity in logs
- [ ] Storage not growing unbounded (compaction working)
- [ ] Query Frontend reports queriers connected
- [ ] No permission denied errors in any pod logs

## Estimated Total Time

**Sequential**: ~90 minutes  
**With Testing**: ~120 minutes (2 hours)

## Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Data Loss (if using emptyDir for ingester) | Medium | High | Use PersistentVolume for ingester |
| Config errors persist after fix | Low | High | Validate against official Mimir docs |
| New permission issues emerge | Low | Medium | Test with actual workload before declaring success |
| S3 connectivity issues | Medium | High | Already mitigated in previous fixes (insecure: true) |

## Next Steps

1. **Immediate**: Start with Phase 1 (Configuration Fixes) - lowest risk, highest immediate value
2. **Within 1 hour**: Complete Phase 2 (Volume Fixes) - enables full functionality
3. **Within 2 hours**: Complete Phase 3 (Verification) - confirm system is operational

## Dependencies

- Operator rebuild and redeploy required after each fix
- ConfigMaps must be deleted to force regeneration
- Pods must be restarted to pick up new volumes/config
- No external dependencies or breaking changes required

## Rollback Plan

If fixes cause issues:
1. **Revert to previous operator image** (tagged before changes)
2. **Restore old ConfigMaps** (backup in git history)
3. **Analyze logs** to understand new failure mode
4. **Iterate** on fix rather than abandoning

---

**Owner**: Oculus Platform Team  
**Severity**: P0 - Critical  
**Next Review**: After Phase 1 completion

