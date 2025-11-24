# Mimir Component Fixes - Round 2

## Overview

Second round of fixes for Mimir component deployment issues after implementing initial volume and configuration fixes.

## Discovery Date
2025-11-12 (Round 2)

## Current Status
**CRITICAL**: 3 out of 6 Mimir components still in CrashLoopBackOff state

### Component Status Summary
| Component | Status | Issue Type | Severity |
|-----------|--------|------------|----------|
| Distributor | ✅ Running | None | - |
| Query Frontend | ✅ Running | None | - |
| Compactor | ✅ Running | None (Fixed in Round 1) | - |
| Ingester | ❌ CrashLoopBackOff | Invalid `tsdb` field in config | Critical |
| Querier | ❌ CrashLoopBackOff | Invalid Go template syntax in `memberlist` | Critical |
| Store Gateway | ❌ CrashLoopBackOff | Invalid Go template syntax in `memberlist` | Critical |

## Issues Identified

### Issue 1: Ingester - Invalid TSDB Configuration
**File**: `operator/oculus_operator/templates/mimir_config.py`  
**Problem**: Attempted to configure `tsdb` as a sub-block of `ingester`, but Mimir 2.15.0 does not support this structure  
**Error**: 
```
error loading config from /etc/mimir/mimir.yaml: Error parsing config file: yaml: unmarshal errors:
  line 28: field tsdb not found in type ingester.Config
```
**Root Cause**: According to [Mimir documentation](https://grafana.com/docs/mimir/latest/configure/configuration-parameters/#ingester), the ingester configuration does not have a `tsdb` sub-block. TSDB configuration is handled at the root level via `blocks_storage` configuration, not under `ingester`.

**Current (Invalid) Config**:
```yaml
ingester:
  ring:
    kvstore:
      store: consul
  tsdb:  # ❌ INVALID - field does not exist
    dir: /data/tsdb
    retention_period: 24h
```

**Correct Approach**: 
- Remove `tsdb` block from under `ingester`
- The data directory for ingester is controlled by `blocks_storage.tsdb.dir` at root level
- Individual ingester configuration should only contain ring and ingester-specific settings

**Impact**: Ingester cannot start, **blocking all metric ingestion**

---

### Issue 2: Go Template Syntax in Memberlist Configuration
**Files**: 
- `operator/oculus_operator/templates/mimir_config.py` (all components with memberlist)

**Problem**: Using invalid Go template syntax `{{ .Env.HOSTNAME }}` in YAML configuration  
**Error** (Querier & Store Gateway):
```
error loading config from /etc/mimir/mimir.yaml: Error parsing config file: can't unmarshal common config: yaml: invalid map key: map[string]interface {}{".Env.HOSTNAME":interface {}(nil)}
```

**Root Cause**: The syntax `{{ .Env.HOSTNAME }}` is Go template syntax, but:
1. It's being written **literally** into the ConfigMap YAML
2. YAML parser sees `{{` as the start of a flow mapping (dictionary), causing parse error
3. Mimir uses `-config.expand-env=true` flag, which expects **environment variable syntax** like `${VAR}` or `$VAR`, **not** Go templates

**Current (Invalid) Config**:
```yaml
memberlist:
  node_name: {{ .Env.HOSTNAME }}  # ❌ INVALID - not valid YAML
  randomize_node_name: false
```

**Correct Approach**:
According to Mimir documentation, when using `-config.expand-env=true`, environment variables should be referenced as:
```yaml
memberlist:
  node_name: ${HOSTNAME}  # ✅ VALID - will be expanded by Mimir at runtime
  randomize_node_name: false
```

Or use Pod name directly via downward API without expansion:
```yaml
memberlist:
  node_name: pod-name-from-downward-api  # Set via K8s downward API
  randomize_node_name: true  # Let Mimir add suffix
```

**Impact**: Querier and Store Gateway cannot start, **blocking all query operations**

---

### Issue 3: Compactor Data Directory Not Configured
**File**: `operator/oculus_operator/templates/mimir_config.py`  
**Status**: ✅ **Already Working** (but should be verified)

The compactor is currently running, which suggests either:
1. It's using default data directory (current working directory)
2. Previous configuration was sufficient

**Verification Needed**: Check if compactor is actually performing compaction or just idling.

---

## Root Causes Summary

1. **Incorrect Schema Understanding**: Attempted to configure `tsdb` under `ingester` when it doesn't exist in Mimir's configuration schema
2. **Template Syntax Confusion**: Mixed Go templating (`{{ }}`) with environment variable expansion syntax (`${}`)
3. **Documentation Gap**: Did not reference official Mimir v2.15.x configuration documentation

## Fix Priority

1. **P0 - Critical (Blocks Core Functionality)**
   - Issue 2: Fix memberlist Go template syntax (affects Querier & Store Gateway)
   - Issue 1: Remove invalid `tsdb` block from ingester config

2. **P1 - Verification**
   - Issue 3: Verify compactor data directory configuration

## Implementation Order

### Phase 1: Fix Template Syntax (30 minutes)
**Goal**: Get Querier and Store Gateway running

1. **Fix Memberlist Configuration** (All Components)
   - Replace `{{ .Env.HOSTNAME }}` with `${HOSTNAME}`
   - Verify all components using memberlist
   - Alternative: Use `randomize_node_name: true` without hostname

**Expected Result**: Querier and Store Gateway start successfully

### Phase 2: Fix Ingester Configuration (20 minutes)
**Goal**: Enable metric ingestion

2. **Remove Invalid TSDB Block from Ingester**
   - Remove `tsdb:` block from `ingester` configuration
   - Verify data directory is handled by mount path only
   - Ensure ingester uses `/data` mount point for WAL/TSDB

**Expected Result**: Ingester starts successfully, can accept metrics

### Phase 3: Verification (20 minutes)
3. **Verify All Components**
   - End-to-end ingestion test
   - End-to-end query test
   - Check compactor activity

**Total Estimated Time**: ~70 minutes

## Files to Modify

```
operator/
└── oculus_operator/
    └── templates/
        └── mimir_config.py          # Fix all configuration templates
```

## Reference Documentation

- [Mimir v2.15.x Configuration Parameters](https://grafana.com/docs/mimir/latest/configure/configuration-parameters/)
- [Ingester Configuration](https://grafana.com/docs/mimir/latest/configure/configuration-parameters/#ingester)
- [Memberlist Configuration](https://grafana.com/docs/mimir/latest/configure/configuration-parameters/#memberlist)
- [Config Expand Env](https://grafana.com/docs/mimir/latest/configure/about-configurations/#use-environment-variables-in-the-configuration)

## Agent Prompts

Detailed step-by-step prompts for AI agents are provided in the `prompts/` directory:

1. [`01_fix_memberlist_syntax.md`](./prompts/01_fix_memberlist_syntax.md) - Fix Go template syntax in memberlist
2. [`02_fix_ingester_tsdb.md`](./prompts/02_fix_ingester_tsdb.md) - Remove invalid tsdb block from ingester
3. [`03_verify_all_components.md`](./prompts/03_verify_all_components.md) - Complete verification

## Quick Reference

See [`QUICK_REFERENCE.md`](./QUICK_REFERENCE.md) for common commands.

## Progress Tracking

See [`CHECKLIST.md`](./CHECKLIST.md) for implementation progress.

---

**Previous Fixes** (Round 1):
- ✅ Compactor: Added data volume, removed deprecated retention fields
- ✅ Distributor: Configuration working
- ✅ Query Frontend: Configuration working
- ✅ Ingester: Added `/data` volume (but config still invalid)
- ✅ Store Gateway: Removed deprecated limit fields (but memberlist config invalid)
- ✅ Querier: Removed deprecated fields (but memberlist config invalid)


---

## ⚠️  CRITICAL UPDATE: Mimir Version is 3.0.0

**IMPORTANT**: The cluster is running **Mimir 3.0.0**, not 2.15.0 as initially assumed. This introduces additional configuration requirements.

### Issue 3: Query Frontend Missing Address (Mimir 3.0.0)
**File**: `operator/oculus_operator/templates/mimir_config.py`  
**Problem**: Query Frontend configuration missing required `address` field for Mimir 3.0.0  
**Error**: 
```
level=error msg="error running application" err="missing address
error initialising module: query-frontend
```
**Root Cause**: In Mimir 3.0.0, the `frontend.address` field is **required** (it was optional in 2.x). This field specifies where the frontend listens for querier connections.

**Current (Invalid) Config**:
```yaml
frontend:
  query_stats_enabled: true
  # ❌ Missing required 'address' field
```

**Correct Config**:
```yaml
frontend:
  address: 0.0.0.0:9095  # Required in Mimir 3.0.0
  query_stats_enabled: true
```

**Impact**: Query Frontend cannot start, **blocking all query operations**

**Fix Documentation**: [`prompts/04_fix_query_frontend_address.md`](./prompts/04_fix_query_frontend_address.md)

---

## Updated Implementation Order

Given the Mimir 3.0.0 discovery, the fix order should be:

1. **Fix Query Frontend Address** (Issue 3) - 10 minutes
2. **Fix Memberlist Syntax** (Issue 2) - 15 minutes  
3. **Fix Ingester TSDB** (Issue 1) - 10 minutes
4. **Verify All Components** - 20 minutes

**Total**: ~55 minutes

## Version-Specific Notes

### Mimir 3.0.0 vs 2.15.0

| Feature | 2.15.0 | 3.0.0 | Impact |
|---------|---------|-------|--------|
| `frontend.address` | Optional | **Required** | Must add to query-frontend config |
| `tsdb` under `ingester` | Not supported | Not supported | Remove from config (unchanged) |
| Memberlist syntax | Same | Same | Fix applies to both versions |
| Query scheduler | Optional | Enhanced | Not using (no change) |

### Verification Strategy

1. **Check all component versions**:
   ```bash
   kubectl -n oculus-01 get pods -l component=mimir -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.spec.containers[0].image}{"\n"}{end}'
   ```

2. **Reference Mimir 3.0.0 docs** for all configuration:
   - https://grafana.com/docs/mimir/v3.0/configure/configuration-parameters/

3. **Review breaking changes**:
   - https://grafana.com/docs/mimir/v3.0/release-notes/

---

## Updated Agent Prompts

1. [`01_fix_memberlist_syntax.md`](./prompts/01_fix_memberlist_syntax.md) - Still valid for Mimir 3.0.0
2. [`02_fix_ingester_tsdb.md`](./prompts/02_fix_ingester_tsdb.md) - Still valid for Mimir 3.0.0
3. [`03_verify_all_components.md`](./prompts/03_verify_all_components.md) - Verification steps
4. **[NEW]** [`04_fix_query_frontend_address.md`](./prompts/04_fix_query_frontend_address.md) - Mimir 3.0.0 specific fix

