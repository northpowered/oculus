# Mimir Fixes Round 2 - Executive Summary

## Situation

**Date**: 2025-11-12  
**Status**: 🔴 **CRITICAL** - 3 of 6 Mimir components failing

After implementing Round 1 fixes (volumes, deprecated fields), 3 components remain broken due to configuration errors.

## Current State

| Component | Status | Impact |
|-----------|--------|--------|
| ✅ Distributor | Running | Can receive metrics |
| ✅ Query Frontend | Running | Can accept queries |
| ✅ Compactor | Running | Can compact blocks |
| ❌ Ingester | CrashLoopBackOff | **Cannot store metrics** |
| ❌ Querier | CrashLoopBackOff | **Cannot execute queries** |
| ❌ Store Gateway | CrashLoopBackOff | **Cannot access historical data** |

**Business Impact**: Metrics pipeline is **completely non-functional**.  
- ❌ Cannot ingest metrics
- ❌ Cannot query metrics  
- ❌ Dashboards broken
- ❌ Alerts not working

## Problems Identified

### Problem 1: Invalid Go Template Syntax (P0)
**Affects**: Querier, Store Gateway  
**Error**: `yaml: invalid map key: map[string]interface {}{".Env.HOSTNAME":interface {}(nil)}`

**Cause**: Used `{{ .Env.HOSTNAME }}` (Go template syntax) in YAML config, but:
- This is not valid YAML (braces confuse parser)
- Should use `${HOSTNAME}` for environment variable expansion
- Or use `randomize_node_name: true` (simpler)

**Fix Time**: 15 minutes  
**Fix Complexity**: Low (find/replace)

### Problem 2: Invalid TSDB Configuration (P0)
**Affects**: Ingester  
**Error**: `field tsdb not found in type ingester.Config`

**Cause**: Attempted to configure `tsdb` as sub-block of `ingester`:
```yaml
ingester:
  tsdb:  # ❌ This field doesn't exist in Mimir 2.15.0
    dir: /data/tsdb
```

According to [official docs](https://grafana.com/docs/mimir/latest/configure/configuration-parameters/#ingester), there is **no `tsdb` block under `ingester`**. TSDB config is at root level via `blocks_storage`, not needed for our setup.

**Fix Time**: 10 minutes  
**Fix Complexity**: Low (delete invalid block)

## Solution

### Phase 1: Fix Template Syntax (15 min)
**Goal**: Get Querier and Store Gateway running

**Change in** `operator/oculus_operator/templates/mimir_config.py`:
```python
# Before (Invalid)
memberlist:
  node_name: {{ .Env.HOSTNAME }}

# After (Fixed)
memberlist:
  node_name: mimir-{component}
  randomize_node_name: true
```

Apply to: Querier, Store Gateway, Ingester configs

**Result**: Querier and Store Gateway can start, queries become possible

### Phase 2: Fix Ingester Config (10 min)
**Goal**: Enable metric ingestion

**Change in** `operator/oculus_operator/templates/mimir_config.py`:  
Remove entire `tsdb:` block from under `ingester` configuration.

**Result**: Ingester can start, metrics can be stored

### Phase 3: Verify (20 min)
- Send test metric → verify ingestion
- Query test metric → verify query path
- Check all pods Running
- Verify no config errors

## Estimated Time to Fix

- **Development**: 25 minutes
- **Testing**: 20 minutes
- **Total**: ~45 minutes

## Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Syntax errors in fix | Low | Medium | Validate YAML syntax before deploying |
| Ingester data loss | Low | High | Using ephemeral storage (emptyDir) - acceptable for now |
| New errors emerge | Low | Medium | Follow official Mimir 2.15.x docs |

**Risk Level**: 🟢 **LOW** - Straightforward configuration fixes

## Success Criteria

### Must Achieve
- [ ] All 6 Mimir pods in `Running` state
- [ ] Test metric successfully ingested
- [ ] Test metric successfully queried
- [ ] No YAML parse errors
- [ ] No "field not found" errors

### Should Achieve
- [ ] Query frontend shows queriers connected
- [ ] Resource usage is reasonable
- [ ] All components registered in rings

## Implementation Plan

1. **Backup current state** (git commit)
2. **Fix memberlist syntax** in all configs
3. **Remove tsdb block** from ingester
4. **Rebuild operator** (`make build`)
5. **Deploy**: Delete ConfigMaps → Restart operator → Trigger reconcile
6. **Verify**: Check pods → Check logs → Test E2E
7. **Document**: Update CHANGES.md

## Why This Happened

1. **Template confusion**: Mixed Go templating with YAML environment variable expansion
2. **Documentation gap**: Didn't verify configuration against official Mimir v2.15.x schema
3. **Schema assumption**: Assumed `tsdb` would be under `ingester` based on logical grouping

## Lessons Learned

1. ✅ **Always reference official docs** for exact schema
2. ✅ **Test YAML syntax** before deploying (use YAML validator)
3. ✅ **Understand difference** between Go templates and env var expansion
4. ✅ **Check working components first** (Distributor was already correct)

## Next Actions

**Immediate** (Next hour):
1. Implement fixes following prompts in `prompts/` directory
2. Verify all components running
3. Test end-to-end metric flow

**Short-term** (This week):
1. Add integration tests for config generation
2. Set up monitoring/alerts for component health
3. Document correct configuration patterns

**Long-term** (This month):
1. Migrate ingester to PersistentVolume (data durability)
2. HA setup (multiple replicas)
3. Production hardening (resource limits, affinity rules)

---

**Owner**: Oculus Platform Team  
**Severity**: P0 - Critical  
**ETA to Resolution**: ~1 hour  
**Dependencies**: None (operator rebuild only)
