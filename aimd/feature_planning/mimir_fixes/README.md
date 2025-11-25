# Mimir Component Fixes

## Overview

This directory contains detailed analysis and fix plans for Mimir component deployment issues discovered in the Oculus platform.

## Discovery Date
2025-11-12

## Current Status
**CRITICAL**: 4 out of 6 Mimir components are in CrashLoopBackOff state

### Component Status Summary
| Component | Status | Issue Type | Severity |
|-----------|--------|------------|----------|
| Distributor | ✅ Running | None | - |
| Query Frontend | ⚠️  Running (Not Ready) | Waiting for Queriers | Medium |
| Compactor | ❌ CrashLoopBackOff | Permission denied on data directory | Critical |
| Ingester | ❌ CrashLoopBackOff | Permission denied on TSDB directory | Critical |
| Querier | ❌ CrashLoopBackOff | Invalid configuration fields | Critical |
| Store Gateway | ❌ CrashLoopBackOff | Invalid configuration fields | High |

## Issues Identified

### Issue 1: Data Directory Permissions (Compactor)
**File**: `operator/oculus_operator/builders/mimir_builder.py`
**Problem**: Compactor tries to write to `./data-compactor/` but has no writable volume mounted
**Error**: `compactor: failed to access directory ./data-compactor/: open .check: permission denied`
**Impact**: Compactor cannot perform block compaction, causing storage inefficiency
**Fix Required**: Add emptyDir volume for `/data-compactor` directory

### Issue 2: TSDB Directory Permissions (Ingester)
**File**: `operator/oculus_operator/builders/mimir_builder.py`  
**Problem**: Ingester tries to write to `./tsdb/` but has no writable volume mounted
**Error**: `ingester: failed to access directory ./tsdb/: open .check: permission denied`
**Impact**: Ingester cannot store incoming metrics, **blocking all ingestion**
**Fix Required**: Add persistent or emptyDir volume for `/tsdb` directory (persistent recommended for data durability)

### Issue 3: Querier Configuration Errors
**File**: `operator/oculus_operator/templates/mimir_config.py`
**Problem**: Multiple deprecated/invalid fields in Mimir 2.15.0 querier configuration
**Errors**:
- Line 14: `query_timeout` field not found in type querier.Config
- Line 15: `engine` field not found in type querier.Config
- Line 17: `ring` field not found in type querier.Config
- Line 40: `max_chunks_per_query` not found in validation.plainLimits
- Line 41: `max_query_length` not found in validation.plainLimits
- Line 43: `max_query_series` not found in validation.plainLimits
**Impact**: Querier cannot start, **blocking all queries**
**Fix Required**: Update querier configuration template to match Mimir 2.15.0 schema

### Issue 4: Store Gateway Configuration Errors
**File**: `operator/oculus_operator/templates/mimir_config.py`
**Problem**: Invalid fields in Mimir 2.15.0 store gateway configuration
**Errors**:
- Line 38: `max_chunks_per_query` not found in validation.plainLimits
- Line 39: `max_query_length` not found in validation.plainLimits
**Impact**: Store Gateway cannot start, **blocking access to long-term storage**
**Fix Required**: Update store gateway configuration template to match Mimir 2.15.0 schema

## Root Causes

1. **Mimir 2.15.0 Compatibility**: Configuration schema changes between versions not fully addressed
2. **Volume Management**: Missing writable volumes for components requiring local storage
3. **Security Context**: Components run as non-root user (UID 10001) but cannot write to working directory

## Fix Priority

1. **P0 - Critical (Blocks Core Functionality)**
   - Issue 2: Ingester data directory (blocks all metric ingestion)
   - Issue 3: Querier configuration (blocks all queries)

2. **P1 - High (Degrades Functionality)**  
   - Issue 1: Compactor data directory (causes storage bloat)
   - Issue 4: Store Gateway configuration (blocks historical queries)

3. **P2 - Medium (Secondary Effects)**
   - Query Frontend readiness (waiting for queriers)

## Implementation Order

1. **Fix Querier Configuration** (Issue 3)
   - Fastest fix
   - Unblocks Query Frontend
   - Enables testing of query path

2. **Fix Store Gateway Configuration** (Issue 4)
   - Similar to querier fix
   - Enables historical queries

3. **Fix Ingester Volumes** (Issue 2)
   - Most critical for ingestion
   - Requires volume design decision (emptyDir vs PVC)

4. **Fix Compactor Volumes** (Issue 1)
   - Improves storage efficiency
   - Less critical than ingestion

## Files to Modify

```
operator/
├── oculus_operator/
│   ├── templates/
│   │   └── mimir_config.py          # Fix Issues 3 & 4
│   └── builders/
│       └── mimir_builder.py          # Fix Issues 1 & 2
```

## Agent Prompts

Detailed step-by-step prompts for AI agents are provided in the `prompts/` directory:

1. [`01_fix_querier_config.md`](./prompts/01_fix_querier_config.md) - Fix querier configuration errors
2. [`02_fix_store_gateway_config.md`](./prompts/02_fix_store_gateway_config.md) - Fix store gateway configuration errors
3. [`03_add_ingester_volume.md`](./prompts/03_add_ingester_volume.md) - Add TSDB volume for ingester
4. [`04_add_compactor_volume.md`](./prompts/04_add_compactor_volume.md) - Add data volume for compactor
5. [`05_verify_deployment.md`](./prompts/05_verify_deployment.md) - Verify all fixes and test deployment

## Quick Reference

See [`QUICK_REFERENCE.md`](./QUICK_REFERENCE.md) for common commands and checks.

## Progress Tracking

See [`CHECKLIST.md`](./CHECKLIST.md) for implementation progress.

## Related Documentation

- [Mimir 2.15.0 Configuration Reference](https://grafana.com/docs/mimir/v2.15.x/configure/)
- [Mimir Configuration Migration Guide](https://grafana.com/docs/mimir/latest/migration-guide/)
- [Previous Operator Logging Enhancements](../operator/LOGGING_ENHANCEMENTS.md)
- [Previous Mimir Configuration Fixes](./CHANGES.md) (when created)

