# Mimir 3.0.0 Query Frontend Worker Analysis

## Problem

Query frontend fails with:
```
error running application err="missing address
error initialising module: query-frontend
```

## Root Cause Analysis

### Mimir Architecture

In Mimir's read path architecture:
1. **Query Frontend** receives queries from clients (port 8080)
2. **Query Frontend** queues the queries
3. **Queriers** connect to Frontend as workers via gRPC (port 9095)
4. **Queriers** pull queries from the queue
5. **Queriers** execute queries and return results

### Configuration Issue

The error "missing address" occurs because:

**Current (Incorrect) Configuration:**
- Query Frontend has `frontend.address` and `frontend.port` fields
- Querier has NO `frontend_worker` configuration
- Query Frontend doesn't know how to set up the worker endpoint

**Correct Configuration:**
- Query Frontend should NOT have `frontend.address` or `frontend.port` in the `frontend:` block
- Query Frontend exposes gRPC on port 9095 automatically (configured via `server.grpc_listen_port`)
- Querier MUST have `frontend_worker.frontend_address` pointing to the query-frontend service

## Solution

### Part 1: Fix Query Frontend Configuration

**Remove** the `address` and `port` fields from `frontend:` block:

```yaml
# WRONG ❌
frontend:
  address: "0.0.0.0"
  port: 9095
  query_stats_enabled: true

# CORRECT ✅
frontend:
  query_stats_enabled: true
```

The frontend automatically listens on `server.grpc_listen_port` (9095).

### Part 2: Add Frontend Worker to Querier

Add `frontend_worker` section to querier configuration:

```yaml
# Querier configuration
querier:
  max_concurrent: 16
  timeout: 2m

# NEW: Frontend worker configuration
frontend_worker:
  frontend_address: mimir-query-frontend.oculus-01.svc.cluster.local:9095
  parallelism: 4
  grpc_client_config:
    max_send_msg_size: 104857600  # 100 MB
```

## Implementation Files

1. **operator/oculus_operator/templates/mimir_config.py**
   - Line 240-242: Remove `address` and `port` from `MimirQueryFrontendConfig`
   - Line 173-176: Add `frontend_worker` section after `querier:` block in `MimirQuerierConfig`

## Expected Behavior After Fix

### Query Frontend Logs
```
level=info msg="Starting application" version="(version=3.0.0, ...)"
level=info msg="server listening on addresses" http=[::]:8080 grpc=[::]:9095
level=info msg=starting module=query-frontend
level=info msg="query-frontend started"
level=info msg="waiting for 1 querier worker clients to connect" expected=1
```

### Querier Logs
```
level=info msg="Starting application" version="(version=3.0.0, ...)"
level=info msg="server listening on addresses" http=[::]:8080 grpc=[::]:9095
level=info msg=starting module=querier
level=info msg="connecting to query-frontend" address="mimir-query-frontend.oculus-01.svc.cluster.local:9095"
level=info msg="connected to query-frontend"
```

## Verification Commands

```bash
# Check query-frontend
kubectl -n oculus-01 logs -l microservice=query-frontend,component=mimir --tail=30

# Check querier
kubectl -n oculus-01 logs -l microservice=querier,component=mimir --tail=30

# Verify connection
kubectl -n oculus-01 logs -l microservice=querier,component=mimir | grep -i "frontend\|worker"
```

## References

- Mimir 3.0.0 Configuration: https://grafana.com/docs/mimir/v3.0/configure/configuration-parameters/
- Frontend Worker: https://grafana.com/docs/mimir/v3.0/configure/configuration-parameters/#frontend_worker
- Query Frontend Architecture: https://grafana.com/docs/mimir/latest/references/architecture/components/query-frontend/

