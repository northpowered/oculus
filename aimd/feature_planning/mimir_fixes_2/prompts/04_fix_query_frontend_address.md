# Agent Prompt: Fix Query Frontend Missing Address

## Context

The Mimir Query Frontend (version 3.0.0) is failing to start with error "missing address" when initializing the query-frontend module.

## Current Error

```
level=error msg="error running application" err="missing address
error initialising module: query-frontend
```

## Objective

Fix the Query Frontend and Querier configurations for Mimir 3.0.0 compatibility.

## Root Cause

TWO configuration issues:

1. **Query Frontend** has invalid `frontend.address` and `frontend.port` fields that don't exist in Mimir 3.0
2. **Querier** is missing the `frontend_worker` configuration needed to connect to the query-frontend

## Files to Modify

`operator/oculus_operator/templates/mimir_config.py` - Two changes required:
- `MimirQueryFrontendConfig` class (around line 240-242)
- `MimirQuerierConfig` class (around line 173-176)

## Problem Analysis

### Current (Invalid) Configurations

**Query Frontend**:
```yaml
frontend:
  address: "0.0.0.0"    # ❌ Invalid field - doesn't exist in Mimir
  port: 9095             # ❌ Invalid field - doesn't exist in Mimir
  query_stats_enabled: true
```

**Querier**:
```yaml
querier:
  max_concurrent: 16
  timeout: 2m

# ❌ MISSING frontend_worker configuration

# Memberlist for distributed operations
memberlist:
  ...
```

### Why This Fails

1. **Query Frontend**: Mimir 3.0 doesn't have `frontend.address` or `frontend.port` fields. The frontend automatically listens on `server.grpc_listen_port` (9095) for querier connections.

2. **Querier**: Without `frontend_worker` configuration, queriers cannot connect to the query-frontend to pull queries from the queue.

### Correct Configurations

**Query Frontend**:
```yaml
frontend:
  query_stats_enabled: true  # ✅ Only this field is needed
```

**Querier**:
```yaml
querier:
  max_concurrent: 16
  timeout: 2m

# ✅ Frontend worker configuration
frontend_worker:
  frontend_address: mimir-query-frontend.oculus-01.svc.cluster.local:9095
  parallelism: 4
  grpc_client_config:
    max_send_msg_size: 104857600

# Memberlist for distributed operations
memberlist:
  ...
```

## Implementation Steps

### Step 1: Fix Query Frontend Configuration

Locate `MimirQueryFrontendConfig` class (around line 240):

**Before**:
```python
frontend:
  address: "0.0.0.0"
  port: 9095
  query_stats_enabled: true
```

**After**:
```python
frontend:
  query_stats_enabled: true
```

### Step 2: Add Frontend Worker to Querier

Locate `MimirQuerierConfig` class (around line 173), add `frontend_worker` section after `querier:` block:

**Before**:
```python
querier:
  max_concurrent: 16
  timeout: 2m

# Memberlist for distributed operations
```

**After**:
```python
querier:
  max_concurrent: 16
  timeout: 2m

# Frontend worker configuration (connect to query-frontend)
frontend_worker:
  frontend_address: mimir-query-frontend.{namespace}.svc.cluster.local:9095
  parallelism: 4
  grpc_client_config:
    max_send_msg_size: 104857600

# Memberlist for distributed operations
```

### Step 3: Rebuild and Deploy

```bash
# Rebuild operator
cd /Users/northpowered/projects/oculus/operator
docker buildx build --no-cache --platform linux/arm64 -t northpowered/oculus-operator:latest --load .

# Import to k3d
k3d image import northpowered/oculus-operator:latest -c local-01

# Restart operator
kubectl -n oculus-operator delete pod -l app=oculus-operator
sleep 30

# Delete old ConfigMaps
kubectl -n oculus-01 delete configmap mimir-query-frontend-config mimir-querier-config

# Trigger reconciliation
kubectl -n oculus-operator annotate oculusplatforms.oculus.io oculus-local force-reconcile="$(date +%s)" --overwrite
sleep 15

# Restart Mimir pods
kubectl -n oculus-01 delete pod -l component=mimir,microservice=query-frontend
kubectl -n oculus-01 delete pod -l component=mimir,microservice=querier
sleep 20
```

### Step 4: Verify the Fix

```bash
# Check ConfigMaps
echo "=== QUERY FRONTEND CONFIG ===" && \
kubectl -n oculus-01 get configmap mimir-query-frontend-config -o yaml | grep -A 5 "frontend:" && \
echo -e "\n=== QUERIER CONFIG ===" && \
kubectl -n oculus-01 get configmap mimir-querier-config -o yaml | grep -A 8 "frontend_worker:"

# Check logs
echo -e "\n=== QUERY FRONTEND LOGS ===" && \
kubectl -n oculus-01 logs -l microservice=query-frontend,component=mimir --tail=30 && \
echo -e "\n=== QUERIER LOGS ===" && \
kubectl -n oculus-01 logs -l microservice=querier,component=mimir --tail=30
```

## Expected Success Output

**Query Frontend ConfigMap**:
```yaml
frontend:
  query_stats_enabled: true

# Multi-tenancy
multitenancy_enabled: true
```

**Querier ConfigMap**:
```yaml
frontend_worker:
  frontend_address: mimir-query-frontend.oculus-01.svc.cluster.local:9095
  parallelism: 4
  grpc_client_config:
    max_send_msg_size: 104857600
```

**Query Frontend logs**:
```
level=info msg="Starting application" version="(version=3.0.0, ...)"
level=info msg="server listening on addresses" http=[::]:8080 grpc=[::]:9095
level=info msg=starting module=query-frontend
level=info msg="query-frontend started"
```

**Querier logs**:
```
level=info msg="Starting application" version="(version=3.0.0, ...)"
level=info msg="connecting to query-frontend" address="mimir-query-frontend.oculus-01.svc.cluster.local:9095"
level=info msg="connected to query-frontend"
```

## Verification Checklist

- [ ] Query frontend ConfigMap has NO `address` or `port` fields
- [ ] Query frontend ConfigMap has only `query_stats_enabled: true`
- [ ] Querier ConfigMap has `frontend_worker` section
- [ ] Querier ConfigMap has `frontend_address` pointing to query-frontend service
- [ ] Query frontend pod status is `Running`
- [ ] Querier pod status is `Running`
- [ ] Query frontend logs show "query-frontend started"
- [ ] Querier logs show "connected to query-frontend"
- [ ] NO "missing address" error in any logs

## Understanding the Architecture

### Mimir 3.0 Query Path

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │ HTTP :8080
       ▼
┌─────────────────────┐
│  Query Frontend     │
│  HTTP  :8080        │
│  gRPC  :9095        │ ◄─────┐
└──────┬──────────────┘        │
       │ (queues query)        │ gRPC
       │                       │ frontend_worker
       ▼                       │ connection
┌─────────────────────┐        │
│   Querier Workers   ├────────┘
│  (pull from queue)  │
└──────┬──────────────┘
       │ (execute query)
       ▼
┌─────────────────────┐
│  Store Gateway/     │
│  Ingesters          │
└─────────────────────┘
```

### Key Points

1. **Frontend gRPC Endpoint**: Automatically configured via `server.grpc_listen_port: 9095`
2. **No Manual Address**: Mimir doesn't use `frontend.address` field
3. **Pull Model**: Queriers actively connect and pull queries
4. **Worker Configuration**: Queriers MUST know where frontend is (`frontend_worker.frontend_address`)

## Mimir 3.0.0 Specific Changes

Differences from Mimir 2.x:
- `frontend.address` field removed (was optional in 2.x)
- Frontend listens on gRPC port by default
- Queriers must explicitly configure `frontend_worker`
- Enhanced query statistics and tracing

## Related Documentation

- [Mimir v3.0.0 Query Frontend Configuration](https://grafana.com/docs/mimir/v3.0/configure/configuration-parameters/#query-frontend)
- [Frontend Worker Configuration](https://grafana.com/docs/mimir/v3.0/configure/configuration-parameters/#frontend_worker)
- [Query Frontend Architecture](https://grafana.com/docs/mimir/latest/references/architecture/components/query-frontend/)
- [Mimir v3.0.0 Release Notes](https://grafana.com/docs/mimir/v3.0/release-notes/)

## Next Steps

After this fix is verified:
1. Proceed with memberlist syntax fix (Prompt 01)
2. Fix ingester TSDB configuration (Prompt 02)
3. Run E2E verification (Prompt 03)

---

**Note**: This is a critical fix for Mimir 3.0.0. The query path will not work without both parts of this fix.
