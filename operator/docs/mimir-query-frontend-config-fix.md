# Mimir Query-Frontend Configuration Issue

## Problem Found

In the query-frontend configuration at line 61 of `query_frontend.py`:

```python
address=f"mimir-query-frontend.{namespace}.svc.cluster.local:9095",
```

## Issue

In **Mimir 3.0 with query-scheduler architecture**, the `frontend.address` field has different semantics:

1. **Old behavior (Mimir 2.x)**: Query-frontend advertises its gRPC address for workers to connect directly
2. **New behavior (Mimir 3.0)**: Workers connect via query-scheduler, and the address format changes

According to Mimir 3.0 docs, when using query-scheduler:
- The `frontend.address` should **either**:
  - Be omitted (Mimir auto-detects from pod DNS)
  - **OR** be just the DNS name without port
  - **OR** use the service name format that matches the gRPC server config

## The Error

Query-frontend logs show:
```
error contacting scheduler: dial tcp 10.43.210.119:9095: i/o timeout
```

This suggests the query-frontend is trying to establish a gRPC connection to the scheduler but failing.

## Possible Fixes

### Option 1: Remove the address field (recommended for Mimir 3.0)

```python
frontend=MimirFrontendSettings(
    # address removed - Mimir will auto-detect
    query_stats_enabled=True,
    scheduler_address=(
        f"mimir-query-scheduler.{namespace}."
        f"svc.cluster.local:9095"
    ),
),
```

### Option 2: Use DNS name without port

```python
frontend=MimirFrontendSettings(
    address=f"mimir-query-frontend.{namespace}.svc.cluster.local",  # No :9095
    query_stats_enabled=True,
    scheduler_address=(
        f"mimir-query-scheduler.{namespace}."
        f"svc.cluster.local:9095"
    ),
),
```

### Option 3: Use pod DNS pattern

```python
frontend=MimirFrontendSettings(
    address=f"{{{{ .PodIP }}}}",  # Mimir template variable
    query_stats_enabled=True,
    scheduler_address=(
        f"mimir-query-scheduler.{namespace}."
        f"svc.cluster.local:9095"
    ),
),
```

## Why This Matters

The `frontend.address` in Mimir 3.0 is used by the scheduler to identify which frontend sent a query response back to. If misconfigured:
- Scheduler can't route responses correctly
- Connections time out
- Queries fail with "context canceled"

## Recommended Fix

Update `query_frontend.py` line 60-67 to:

```python
frontend=MimirFrontendSettings(
    # In Mimir 3.0, omit address or use DNS name only
    query_stats_enabled=True,
    scheduler_address=(
        f"mimir-query-scheduler.{namespace}."
        f"svc.cluster.local:9095"
    ),
),
```

This allows Mimir to auto-detect the correct address from the pod's network configuration.

