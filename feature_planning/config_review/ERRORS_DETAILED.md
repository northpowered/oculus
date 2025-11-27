# Detailed Error Analysis

## Pod Status at Time of Analysis

```
NAME                                    READY   STATUS             RESTARTS
consul-0                                1/1     Running            0
grafana-55c8876f6-mxndl                 1/1     Running            0
loki-compactor-0                        0/1     CrashLoopBackOff   7
loki-distributor-647cb895d6-s6gdg       0/1     CrashLoopBackOff   7
loki-ingester-0                         0/1     CrashLoopBackOff   7
loki-querier-6bfb784dc4-72278           0/1     CrashLoopBackOff   7
loki-query-frontend-6d979d6ff6-t4l9n    0/1     CrashLoopBackOff   7
mimir-compactor-0                       0/1     CrashLoopBackOff   7
mimir-distributor-59b9ff6f86-28tnn      0/1     CrashLoopBackOff   8
mimir-ingester-0                        0/1     CrashLoopBackOff   7
mimir-querier-fb7999cbc-w6p5s           0/1     CrashLoopBackOff   8
mimir-query-frontend-5d78d9495d-vj666   0/1     CrashLoopBackOff   8
mimir-store-gateway-0                   0/1     CrashLoopBackOff   7
minio-0                                 1/1     Running            0
oculus-gateway-7db7498c4b-8rbcn         1/1     Running            0
tempo-compactor-0                       1/1     Running            1
tempo-distributor-5f64c8bdcf-tr77j      1/1     Running            2
tempo-ingester-0                        1/1     Running            1
tempo-querier-585fb58b4c-mhnjr          1/1     Running            2
```

---

## Mimir Errors

### 1. mimir-distributor

**Error:**
```
error loading config from /etc/mimir/mimir.yaml: Error parsing config file: yaml: unmarshal errors:
  line 21: field replication_factor not found in type distributor.RingConfig
  line 22: field num_tokens not found in type distributor.RingConfig
  line 23: field final_sleep not found in type distributor.RingConfig
```

**Generated ConfigMap (problematic section):**
```yaml
distributor:
  pool:
    health_check_ingesters: true
  ring:
    kvstore:
      store: consul
      consul:
        host: consul.oculus-01.svc.cluster.local:8500
        http_client_timeout: 20s
        consistent_reads: true
    heartbeat_period: 15s
    heartbeat_timeout: 1m
    replication_factor: 3      # ❌ NOT VALID for distributor ring
    num_tokens: 512            # ❌ NOT VALID for distributor ring
    final_sleep: 0s            # ❌ NOT VALID for distributor ring
```

**Fix Required:** 
The `MimirRingConfig` is being reused incorrectly. The distributor ring only accepts:
- `kvstore`
- `heartbeat_period`
- `heartbeat_timeout`

The `replication_factor`, `num_tokens`, and `final_sleep` fields are ONLY valid for the **ingester ring**.

---

### 2. mimir-querier

**Error:**
```
error loading config from /etc/mimir/mimir.yaml: Error parsing config file: yaml: unmarshal errors:
  line 12: field worker not found in type mimir.Config
```

**Generated ConfigMap (problematic section):**
```yaml
worker:  # ❌ WRONG! Should be frontend_worker
  frontend_address: mimir-query-frontend.oculus-01.svc.cluster.local:9095
  parallelism: 4
  grpc_client_config:
    max_send_msg_size: 104857600
```

**Fix Required:**
In Mimir 3.0, the correct field is `frontend_worker`, not `worker`:
```yaml
frontend_worker:  # ✅ CORRECT
  frontend_address: mimir-query-frontend.oculus-01.svc.cluster.local:9095
  parallelism: 4
  grpc_client_config:
    max_send_msg_size: 104857600
```

---

### 3. mimir-query-frontend

**Error:**
```
error running application: missing address
error initialising module: query-frontend
```

**Generated ConfigMap:**
```yaml
target: query-frontend
server:
  http_listen_port: 8080
  grpc_listen_port: 9095
  log_level: info
activity_tracker:
  filepath: /tmp/metrics-activity.log
  max_entries: 1024
frontend:
  query_stats_enabled: true
multitenancy_enabled: true
common:
  storage:
    backend: s3
    s3:
      endpoint: minio.oculus-01.svc.cluster.local:9000
      bucket_name: custom-mimir
      region: us-east-1
      insecure: true
```

**Fix Required:**
The query-frontend needs proper address configuration. The `frontend_address` might be missing or there's an issue with how the server binds.

---

### 4. mimir-ingester, mimir-compactor, mimir-store-gateway

**Error:**
```
unable to initialise ring state: Unexpected response code: 500 (No cluster leader)
```

**Root Cause:** Consul cluster is not properly configured. These components are failing because they can't reach a Consul leader for ring coordination.

---

## Loki Errors

### All Loki Components

**Error:**
```
unable to initialise ring state: Unexpected response code: 500 (No cluster leader)
```

**Root Cause:** Same as Mimir - Consul is configured for 3 nodes but only 1 exists.

---

## Consul Configuration Issue

**Current ConfigMap:**
```json
{
  "bootstrap_expect": 3,  // ❌ Expects 3 nodes
  "retry_join": [
    "consul-0.consul-headless.oculus-01.svc.cluster.local",
    "consul-1.consul-headless.oculus-01.svc.cluster.local",  // ❌ Doesn't exist
    "consul-2.consul-headless.oculus-01.svc.cluster.local"   // ❌ Doesn't exist
  ]
}
```

**Fix Required for Single-Node Mode:**
```json
{
  "bootstrap_expect": 1,  // ✅ Single node
  "retry_join": [
    "consul-0.consul-headless.oculus-01.svc.cluster.local"
  ]
}
```

---

## Summary of Required Fixes

| Priority | Component | Issue | Fix File |
|----------|-----------|-------|----------|
| P0 | Mimir | `distributor.ring` has invalid fields | `configs/mimir/distributor.py` |
| P0 | Mimir | `worker` should be `frontend_worker` | `configs/mimir/querier.py` |
| P0 | Mimir | Query-frontend missing address | `configs/mimir/query_frontend.py` |
| P0 | Consul | bootstrap_expect: 3 with 1 node | `configs/consul/server.py` |
| P1 | Loki | Builder not using Pydantic renderer | `builders/loki_builder.py` |
| P1 | Tempo | Builder not using Pydantic renderer | `builders/tempo_builder.py` |

