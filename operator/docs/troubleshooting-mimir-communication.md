# Mimir Component Communication Debugging Guide

## Overview

When Grafana queries timeout with `status_code=499` (client canceled), it often indicates communication issues between Mimir components rather than gateway routing problems.

## Mimir Architecture & Communication Flow

```
┌─────────────┐
│   Gateway   │
└──────┬──────┘
       │
       ▼
┌─────────────────┐     ┌──────────────┐
│ Query-Frontend  │────▶│   Querier    │
└─────────────────┘     └──────┬───────┘
                                │
                    ┌───────────┼───────────┐
                    ▼           ▼           ▼
              ┌──────────┐ ┌─────────┐ ┌──────────────┐
              │ Ingester │ │  Ruler  │ │Store-Gateway │
              └──────────┘ └─────────┘ └──────┬───────┘
                    │                          │
                    └──────────┬───────────────┘
                               ▼
                         ┌──────────┐
                         │  MinIO   │
                         └──────────┘
```

## Common Communication Issues

### 1. Service Discovery Problems

**Symptoms:**
- Timeouts on label queries
- `connection refused` errors
- `no such host` errors

**Check:**
```bash
# List all Mimir services
kubectl get svc -n oculus | grep mimir

# Expected services:
# - mimir-query-frontend
# - mimir-querier  
# - mimir-ingester
# - mimir-distributor
# - mimir-store-gateway
# - mimir-compactor
```

**Mimir Components to Check:**

### 2. Query-Frontend Logs

The query-frontend receives requests from the gateway and forwards to queriers.

```bash
# Check query-frontend logs
kubectl logs -n oculus deploy/mimir-query-frontend --tail=50

# Look for:
# - "error querying querier" - can't reach queriers
# - "context canceled" - downstream timeout
# - "no queriers available" - service discovery issue
```

**Key Configuration:**
- Must be able to reach queriers
- Should have querier address configured: `mimir-querier.{namespace}.svc.cluster.local:9095`

### 3. Querier Logs

Queriers fetch data from ingesters and store-gateway.

```bash
# Check querier logs
kubectl logs -n oculus deploy/mimir-querier --tail=50

# Look for:
# - "error querying ingester" - can't reach ingesters
# - "error querying store-gateway" - can't reach store-gateway
# - "no ingesters found" - service discovery
# - "connection refused" - network issue
```

**Key Configuration:**
- Must reach ingesters: `mimir-ingester.{namespace}.svc.cluster.local:9095`
- Must reach store-gateway: `mimir-store-gateway.{namespace}.svc.cluster.local:9095`
- Must access MinIO for long-term storage

### 4. Ingester Logs

Ingesters hold recent metrics data in memory.

```bash
# Check ingester logs
kubectl logs -n oculus statefulset/mimir-ingester --tail=50

# Look for:
# - "failed to join ring" - memberlist issue
# - "error flushing" - can't write to MinIO
# - "connection refused" to other ingesters
```

**Key Configuration:**
- Must join memberlist ring with other ingesters
- Must be able to write to MinIO
- gRPC port 9095 must be accessible

### 5. Store-Gateway Logs

Store-gateway serves long-term metrics from object storage.

```bash
# Check store-gateway logs
kubectl logs -n oculus statefulset/mimir-store-gateway --tail=50

# Look for:
# - "failed to sync blocks" - can't read MinIO
# - "connection refused" to MinIO
# - "failed to load block" - storage issue
```

**Key Configuration:**
- Must access MinIO
- Must load block index
- Should sync buckets regularly

### 6. Distributor Logs

Distributor receives write requests and forwards to ingesters.

```bash
# Check distributor logs  
kubectl logs -n oculus deploy/mimir-distributor --tail=50

# Look for:
# - "error pushing to ingester" - can't reach ingesters
# - "all ingesters failed" - no healthy ingesters
```

### 7. Compactor Logs

Compactor compacts blocks in object storage.

```bash
# Check compactor logs
kubectl logs -n oculus deploy/mimir-compactor --tail=50

# Look for:
# - "failed to download block" - MinIO access
# - "failed to upload block" - MinIO write issue
```

## Debugging Commands

### Check All Mimir Pods Status

```bash
kubectl get pods -n oculus -l app.kubernetes.io/component=mimir
```

### Check All Services

```bash
kubectl get svc -n oculus -l app.kubernetes.io/component=mimir
```

### Test Internal Connectivity

From query-frontend to querier:
```bash
kubectl exec -n oculus deploy/mimir-query-frontend -- \
  wget -qO- http://mimir-querier.oculus.svc.cluster.local:8080/ready
```

From querier to ingester:
```bash
kubectl exec -n oculus deploy/mimir-querier -- \
  wget -qO- http://mimir-ingester-0.mimir-ingester.oculus.svc.cluster.local:8080/ready
```

From querier to store-gateway:
```bash
kubectl exec -n oculus deploy/mimir-querier -- \
  wget -qO- http://mimir-store-gateway-0.mimir-store-gateway.oculus.svc.cluster.local:8080/ready
```

### Check MinIO Connectivity

```bash
# From any Mimir component
kubectl exec -n oculus deploy/mimir-querier -- \
  wget -qO- http://minio.oculus.svc.cluster.local:9000/minio/health/live
```

## Common Issues Based on Your Logs

From your log snippet:
```
status_code=499 response_time=29.99444543s status=canceled err="context canceled"
path=/prometheus/api/v1/labels
path=/prometheus/api/v1/label/__name__/values
```

### Issue Pattern: Label Queries Timing Out

**Root Causes:**

1. **Querier Can't Reach Store-Gateway**
   ```bash
   # Check querier logs for:
   kubectl logs -n oculus deploy/mimir-querier | grep -i "store-gateway"
   ```
   
   Look for: `error querying store-gateway`, `connection refused`

2. **Store-Gateway Can't Load Blocks**
   ```bash
   # Check store-gateway logs:
   kubectl logs -n oculus statefulset/mimir-store-gateway | grep -i "block"
   ```
   
   Look for: `failed to sync blocks`, `no blocks loaded`

3. **No Data in Ingesters**
   ```bash
   # Check if ingesters have data:
   kubectl logs -n oculus statefulset/mimir-ingester | grep -i "series"
   ```
   
   Look for: `active_series_count=0` (no data received)

4. **Memberlist Issues**
   ```bash
   # Check memberlist status:
   kubectl logs -n oculus statefulset/mimir-ingester | grep -i "memberlist"
   ```
   
   Look for: `failed to join`, `no peers found`

## Mimir Configuration to Verify

### Query-Frontend Configuration

Check `/etc/mimir/mimir.yaml` in query-frontend pod:

```yaml
query_scheduler:
  address: mimir-query-scheduler.oculus.svc.cluster.local:9095

frontend:
  query_stats_enabled: true
  cache_results: true
  
frontend_worker:
  scheduler_address: mimir-query-scheduler.oculus.svc.cluster.local:9095
```

### Querier Configuration

Check `/etc/mimir/mimir.yaml` in querier pod:

```yaml
querier:
  query_ingesters_within: 13h
  query_store_after: 12h
  store_gateway_addresses: "mimir-store-gateway.oculus.svc.cluster.local:9095"

store_gateway:
  sharding_enabled: true
  sharding_ring:
    kvstore:
      store: memberlist
```

### Ingester Configuration

Check `/etc/mimir/mimir.yaml` in ingester pod:

```yaml
ingester:
  ring:
    kvstore:
      store: memberlist
    replication_factor: 3
    
memberlist:
  node_name: ${POD_NAME}
  join_members:
    - mimir-ingester-memberlist.oculus.svc.cluster.local:7946
```

## Network Policy Issues

Check if NetworkPolicies are blocking traffic:

```bash
kubectl get networkpolicy -n oculus
kubectl describe networkpolicy -n oculus
```

Mimir components need to communicate on these ports:
- **8080** - HTTP
- **9095** - gRPC
- **7946** - Memberlist (gossip)

## Quick Health Check Script

```bash
#!/bin/bash

NAMESPACE="oculus"

echo "=== Mimir Components Status ==="
kubectl get pods -n $NAMESPACE -l app.kubernetes.io/component=mimir

echo -e "\n=== Mimir Services ==="
kubectl get svc -n $NAMESPACE -l app.kubernetes.io/component=mimir

echo -e "\n=== Query-Frontend Health ==="
kubectl exec -n $NAMESPACE deploy/mimir-query-frontend -- wget -qO- http://localhost:8080/ready || echo "FAILED"

echo -e "\n=== Querier Health ==="
kubectl exec -n $NAMESPACE deploy/mimir-querier -- wget -qO- http://localhost:8080/ready || echo "FAILED"

echo -e "\n=== Ingester Health ==="
kubectl exec -n $NAMESPACE statefulset/mimir-ingester -- wget -qO- http://localhost:8080/ready || echo "FAILED"

echo -e "\n=== Store-Gateway Health ==="
kubectl exec -n $NAMESPACE statefulset/mimir-store-gateway -- wget -qO- http://localhost:8080/ready || echo "FAILED"

echo -e "\n=== Check Querier → Ingester ==="
kubectl exec -n $NAMESPACE deploy/mimir-querier -- \
  wget -qO- http://mimir-ingester-0.mimir-ingester.$NAMESPACE.svc.cluster.local:8080/ready || echo "FAILED"

echo -e "\n=== Check Querier → Store-Gateway ==="
kubectl exec -n $NAMESPACE deploy/mimir-querier -- \
  wget -qO- http://mimir-store-gateway-0.mimir-store-gateway.$NAMESPACE.svc.cluster.local:8080/ready || echo "FAILED"

echo -e "\n=== Recent Errors in Query-Frontend ==="
kubectl logs -n $NAMESPACE deploy/mimir-query-frontend --tail=20 | grep -i error

echo -e "\n=== Recent Errors in Querier ==="
kubectl logs -n $NAMESPACE deploy/mimir-querier --tail=20 | grep -i error

echo -e "\n=== Recent Errors in Ingester ==="
kubectl logs -n $NAMESPACE statefulset/mimir-ingester --tail=20 | grep -i error

echo -e "\n=== Recent Errors in Store-Gateway ==="
kubectl logs -n $NAMESPACE statefulset/mimir-store-gateway --tail=20 | grep -i error
```

## Expected Behavior

When working correctly, you should see:

**Query-Frontend:**
```
level=info msg="query stats" status_code=200 response_time=0.05s
```

**Querier:**
```
level=info msg="query ingesters" num_ingesters=3 query_duration=0.01s
level=info msg="query store-gateway" num_blocks=5 query_duration=0.03s
```

**Ingester:**
```
level=info msg="joined memberlist" members=3
level=info msg="active series" count=1234
```

## Troubleshooting Steps

1. **Verify all components are running:**
   ```bash
   kubectl get pods -n oculus | grep mimir
   ```

2. **Check component logs in order:**
   - Query-frontend (entry point)
   - Querier (data fetcher)
   - Ingester (recent data)
   - Store-gateway (historical data)

3. **Test connectivity between components**

4. **Verify MinIO access**

5. **Check memberlist status** (for ingesters and store-gateway)

6. **Verify time synchronization** - Mimir is sensitive to clock skew

Would you like me to help analyze specific log output from your environment?

