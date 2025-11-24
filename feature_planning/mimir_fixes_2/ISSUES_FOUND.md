# Mimir Round 2 - All Issues Found

## Critical Discovery

**Actual Mimir Version**: 3.0.0 (not 2.15.0 as initially assumed)  
**Impact**: Additional configuration requirements specific to Mimir 3.0.0

---

## Issue #1: Invalid Go Template Syntax in Memberlist
**Priority**: P0 - Critical  
**Affects**: Querier, Store Gateway  
**Status**: Not Fixed

**Error**:
```
yaml: invalid map key: map[string]interface {}{".Env.HOSTNAME":interface {}(nil)}
```

**Problem**: Configuration uses `{{ .Env.HOSTNAME }}` which is not valid YAML

**Solution**: Replace with `${HOSTNAME}` or `randomize_node_name: true`

**Fix Time**: 15 minutes

---

## Issue #2: Invalid TSDB Block in Ingester
**Priority**: P0 - Critical  
**Affects**: Ingester  
**Status**: Not Fixed

**Error**:
```
field tsdb not found in type ingester.Config
```

**Problem**: Attempted to configure `tsdb` as sub-block under `ingester`, but this field doesn't exist in Mimir

**Solution**: Remove entire `tsdb:` block from ingester configuration

**Fix Time**: 10 minutes

---

## Issue #3: Missing Frontend Address (Mimir 3.0.0 Specific)
**Priority**: P0 - Critical  
**Affects**: Query Frontend  
**Status**: Not Fixed

**Error**:
```
missing address
error initialising module: query-frontend
```

**Problem**: In Mimir 3.0.0, `frontend.address` field is **required** (was optional in 2.x)

**Solution**: Add `address: 0.0.0.0:9095` to frontend configuration

**Fix Time**: 10 minutes

---

## Current Component Status

| Component | Status | Issue(s) | Fix Priority |
|-----------|--------|----------|--------------|
| Distributor | ✅ Running | None | - |
| Compactor | ✅ Running | None | - |
| Query Frontend | ❌ Failing | Issue #3 (Missing address) | 1 (Fix first) |
| Querier | ❌ Failing | Issue #1 (Template syntax) | 2 |
| Store Gateway | ❌ Failing | Issue #1 (Template syntax) | 2 |
| Ingester | ❌ Failing | Issue #1 + Issue #2 | 3 (Fix last) |

**Note**: Ingester has 2 issues - fix memberlist syntax first, then TSDB block

---

## Fix Implementation Order

### Priority 1: Query Frontend Address (10 min)
**Why first**: Unblocks query path entirely  
**Prompt**: [`04_fix_query_frontend_address.md`](./prompts/04_fix_query_frontend_address.md)

### Priority 2: Memberlist Syntax (15 min)
**Why second**: Affects 3 components (Querier, Store Gateway, Ingester)  
**Prompt**: [`01_fix_memberlist_syntax.md`](./prompts/01_fix_memberlist_syntax.md)

### Priority 3: Ingester TSDB (10 min)
**Why third**: Only affects Ingester, which already needs memberlist fix  
**Prompt**: [`02_fix_ingester_tsdb.md`](./prompts/02_fix_ingester_tsdb.md)

### Verification (20 min)
**Prompt**: [`03_verify_all_components.md`](./prompts/03_verify_all_components.md)

**Total Time**: ~55 minutes

---

## All Files That Need Changes

### File: `operator/oculus_operator/templates/mimir_config.py`

**Line ~240-241** - MimirQueryFrontendConfig:
```python
# Add:
frontend:
  address: 0.0.0.0:9095  # NEW - Required for Mimir 3.0.0
  query_stats_enabled: true
```

**All memberlist blocks** - MimirQuerierConfig, MimirStoreGatewayConfig, MimirIngesterConfig:
```python
# Change from:
memberlist:
  node_name: {{ .Env.HOSTNAME }}  # REMOVE

# To:
memberlist:
  node_name: mimir-{component}  # ADD
  randomize_node_name: true      # ADD
```

**MimirIngesterConfig** - Remove entire block:
```python
# REMOVE THIS ENTIRE BLOCK:
tsdb:
  dir: /data/tsdb
  retention_period: 24h
  wal_compression_enabled: true
  flush_blocks_on_shutdown: true
```

---

## Root Causes

1. **Version Mismatch**: Assumed Mimir 2.15.0, actual version is 3.0.0
2. **Template Confusion**: Mixed Go template syntax with YAML env var expansion
3. **Schema Misunderstanding**: Attempted to configure `tsdb` under `ingester` when it doesn't exist

---

## Success Criteria

After all fixes:

- [ ] All 6 Mimir pods in `Running` state
- [ ] Query Frontend has `address` field configured
- [ ] No `{{ .Env.HOSTNAME }}` in any ConfigMap
- [ ] Ingester config has no `tsdb` block under `ingester`
- [ ] Test metric successfully ingested
- [ ] Test metric successfully queried
- [ ] All components show "Application started" in logs
- [ ] No YAML parse errors
- [ ] No "field not found" errors
- [ ] No "missing address" errors

---

## Next Steps

1. ✅ Documentation complete (this directory)
2. ⏳ Implement fixes (follow prompts in order)
3. ⏳ Verify all components
4. ⏳ Test end-to-end metric flow
5. ⏳ Document final changes
6. ⏳ Update deployment guides

---

**Created**: 2025-11-12  
**Status**: Planning Complete, Ready for Implementation  
**Documentation**: `feature_planning/mimir_fixes_2/`  
**Next Action**: Start with `prompts/04_fix_query_frontend_address.md`
