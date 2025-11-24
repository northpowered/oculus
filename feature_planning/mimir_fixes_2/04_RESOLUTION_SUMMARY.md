# Mimir Query Frontend "Missing Address" - Root Cause & Resolution

## Problem Statement

Mimir Query Frontend (v3.0.0) fails to start with error:
```
error running application err="missing address
error initialising module: query-frontend
```

## Root Cause

The issue has TWO parts:

### Part 1: Invalid Frontend Configuration

**INCORRECT Configuration (Current)**:
```yaml
frontend:
  address: "0.0.0.0"    # ❌ This field doesn't exist in Mimir 3.0
  port: 9095             # ❌ This field doesn't exist in Mimir 3.0
  query_stats_enabled: true
```

**CORRECT Configuration**:
```yaml
frontend:
  query_stats_enabled: true  # ✅ Only this is needed
```

The query-frontend automatically listens on the gRPC port specified in `server.grpc_listen_port: 9095`. The `frontend.address` and `frontend.port` fields do NOT exist in Mimir configuration.

### Part 2: Missing Querier Frontend Worker Configuration  

**MISSING from Querier** (causes queriers unable to connect):
```yaml
# Frontend worker configuration (connect to query-frontend)
frontend_worker:
  frontend_address: mimir-query-frontend.oculus-01.svc.cluster.local:9095
  parallelism: 4
  grpc_client_config:
    max_send_msg_size: 104857600
```

## Architecture Explanation

### Mimir Query Path

```
Client Request
     ↓
Query Frontend (HTTP:8080)  ←─────┐
     ↓ (queues query)              │
     ↓                             │ gRPC connection
Querier Workers (connects via gRPC:9095)
     ↓ (pulls from queue)
Query Execution
     ↓
Results returned to Frontend
     ↓
Client Response
```

### Key Points

1. **Query Frontend** exposes TWO ports:
   - HTTP 8080: Receives queries from clients
   - gRPC 9095: Queriers connect here as workers

2. **Queriers** must have `frontend_worker` config to:
   - Connect to the frontend's gRPC endpoint
   - Pull queries from the queue
   - Return results

3. **The "missing address" error** occurs because:
   - Mimir sees invalid `frontend.address` field in config
   - Fails to parse configuration
   - Cannot initialize the query-frontend module

## Implementation Changes

### File: `operator/oculus_operator/templates/mimir_config.py`

#### Change 1: MimirQueryFrontendConfig (Line 240-242)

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

#### Change 2: MimirQuerierConfig (After Line 175)

**Before**:
```python
querier:
  max_concurrent: 16
  timeout: 2m

# Memberlist for distributed operations
memberlist:
  ...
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
memberlist:
  ...
```

## Verification

### Step 1: Check Query Frontend Config

```bash
kubectl -n oculus-01 get configmap mimir-query-frontend-config -o yaml | grep -A 5 "frontend:"
```

**Expected**:
```yaml
frontend:
  query_stats_enabled: true

# Multi-tenancy
```

### Step 2: Check Querier Config

```bash
kubectl -n oculus-01 get configmap mimir-querier-config -o yaml | grep -A 8 "frontend_worker:"
```

**Expected**:
```yaml
frontend_worker:
  frontend_address: mimir-query-frontend.oculus-01.svc.cluster.local:9095
  parallelism: 4
  grpc_client_config:
    max_send_msg_size: 104857600
```

### Step 3: Check Query Frontend Logs

```bash
kubectl -n oculus-01 logs -l microservice=query-frontend,component=mimir --tail=30
```

**Expected (Success)**:
```
level=info msg="Starting application" version="(version=3.0.0, ...)"
level=info msg="server listening on addresses" http=[::]:8080 grpc=[::]:9095
level=info msg=starting module=query-frontend
level=info msg="query-frontend started"
```

**NOT Expected (Failure)**:
```
level=error msg="error running application" err="missing address
error initialising module: query-frontend
```

### Step 4: Check Querier Logs

```bash
kubectl -n oculus-01 logs -l microservice=querier,component=mimir --tail=30
```

**Expected**:
```
level=info msg="connecting to query-frontend" address="mimir-query-frontend.oculus-01.svc.cluster.local:9095"
level=info msg="connected to query-frontend"
```

## Deployment Steps

1. **Save file changes** in `operator/oculus_operator/templates/mimir_config.py`
2. **Rebuild operator**:
   ```bash
   cd /Users/northpowered/projects/oculus/operator
   docker buildx build --no-cache --platform linux/arm64 -t northpowered/oculus-operator:latest --load .
   ```

3. **Import to k3d**:
   ```bash
   k3d image import northpowered/oculus-operator:latest -c local-01
   ```

4. **Restart operator**:
   ```bash
   kubectl -n oculus-operator delete pod -l app=oculus-operator
   ```

5. **Wait for operator**:
   ```bash
   sleep 30
   ```

6. **Delete old ConfigMaps**:
   ```bash
   kubectl -n oculus-01 delete configmap mimir-query-frontend-config mimir-querier-config
   ```

7. **Trigger reconciliation**:
   ```bash
   kubectl -n oculus-operator annotate oculusplatforms.oculus.io oculus-local force-reconcile="$(date +%s)" --overwrite
   ```

8. **Wait and verify**:
   ```bash
   sleep 15
   kubectl -n oculus-01 get configmap mimir-query-frontend-config -o yaml | grep -A 5 "frontend:"
   kubectl -n oculus-01 get configmap mimir-querier-config -o yaml | grep -A 8 "frontend_worker:"
   ```

9. **Restart Mimir pods**:
   ```bash
   kubectl -n oculus-01 delete pod -l component=mimir,microservice=query-frontend
   kubectl -n oculus-01 delete pod -l component=mimir,microservice=querier
   ```

10. **Check logs**:
    ```bash
    kubectl -n oculus-01 logs -l microservice=query-frontend,component=mimir --tail=30
    kubectl -n oculus-01 logs -l microservice=querier,component=mimir --tail=30
    ```

## References

- [Mimir v3.0 Configuration Parameters](https://grafana.com/docs/mimir/v3.0/configure/configuration-parameters/)
- [Frontend Worker Config](https://grafana.com/docs/mimir/v3.0/configure/configuration-parameters/#frontend_worker)
- [Query Frontend Architecture](https://grafana.com/docs/mimir/latest/references/architecture/components/query-frontend/)

## Key Takeaway

Mimir 3.0 uses a **pull-based query execution model**:
- Query Frontend queues queries and exposes a gRPC endpoint
- Queriers connect as workers and pull queries from the queue
- NO manual address configuration needed in `frontend:` block
- Queriers MUST configure `frontend_worker.frontend_address` to connect


