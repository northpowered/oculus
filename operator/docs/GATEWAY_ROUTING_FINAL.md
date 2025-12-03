# Gateway Routing: Unified API + Grafana Compatibility

## Solution Overview

The gateway now supports **BOTH** unified API paths AND Grafana's native paths using **route priorities**.

## Route Priority System

### High Priority (10) - Unified API Routes
**For custom API clients and future-proof integration**

| Route | Path | Target | Purpose |
|-------|------|--------|---------|
| `metrics-write` | `/api/v1/metrics/push` | Mimir Distributor | Metrics ingestion |
| `metrics-query` | `/api/v1/metrics/query*` | Mimir Query-Frontend | All metrics queries |
| `logs-write` | `/api/v1/logs/push` | Loki Distributor | Logs ingestion |
| `logs-query` | `/api/v1/logs/query*` | Loki Query-Frontend | All log queries |
| `traces-write` | `/api/v1/traces/push` | Tempo Distributor | Traces ingestion |
| `traces-query` | `/api/v1/traces/query*` | Tempo Querier | All trace queries |

### Low Priority (1) - Native API Routes
**For Grafana datasource compatibility**

| Route | Path | Target | Purpose |
|-------|------|--------|---------|
| `prometheus-native` | `/api/v1/*` | Mimir Query-Frontend | Grafana Prometheus datasource |
| `loki-native` | `/loki/api/v1/*` | Loki Query-Frontend | Grafana Loki datasource |
| `tempo-native` | `/api/search`, `/api/traces/*` | Tempo Querier | Grafana Tempo datasource |

## How Priority Routing Works

Traefik evaluates routes from **highest to lowest priority**:

1. **Request**: `GET /api/v1/metrics/query?query=up`
   - ✅ Matches `metrics-query` (priority 10) → Uses unified route
   - ⏭️ Skips `prometheus-native` (priority 1) → Not evaluated

2. **Request**: `GET /api/v1/query?query=up` (from Grafana)
   - ❌ Doesn't match any priority 10 routes
   - ✅ Matches `prometheus-native` (priority 1) → Uses native route

## Usage Examples

### Custom API Clients (Unified Paths)

```bash
# Metrics
curl -G http://gateway:80/api/v1/metrics/query \
  -H "X-Scope-OrgID: default" \
  --data-urlencode 'query=up'

# Logs
curl -G http://gateway:80/api/v1/logs/query \
  -H "X-Scope-OrgID: default" \
  --data-urlencode 'query={job="app"}'

# Traces
curl -G http://gateway:80/api/v1/traces/search \
  -H "X-Scope-OrgID: default"
```

### Grafana Datasources (Native Paths)

```yaml
apiVersion: 1
datasources:
  # Mimir/Prometheus
  - name: Mimir
    type: prometheus
    url: http://oculus-gateway.oculus-01.svc.cluster.local:80
    # Grafana appends /api/v1/query → matches prometheus-native route
    
  # Loki
  - name: Loki
    type: loki
    url: http://oculus-gateway.oculus-01.svc.cluster.local:80
    # Grafana appends /loki/api/v1/query → matches loki-native route
    
  # Tempo
  - name: Tempo
    type: tempo
    url: http://oculus-gateway.oculus-01.svc.cluster.local:80
    # Grafana appends /api/search → matches tempo-native route
```

## Path Rewriting

### Unified Routes
```
Client → Gateway → Backend
/api/v1/metrics/query → /prometheus/api/v1/query → Mimir
/api/v1/logs/query → /loki/api/v1/query → Loki
/api/v1/traces/search → /api/search → Tempo
```

### Native Routes
```
Grafana → Gateway → Backend
/api/v1/query → /prometheus/api/v1/query → Mimir
/loki/api/v1/query → /loki/api/v1/query → Loki (pass-through)
/api/search → /api/search → Tempo (pass-through)
```

## Benefits

✅ **No Conflicts**: Priority system ensures unified routes match first
✅ **Grafana Compatible**: Native routes work with standard Grafana datasources
✅ **Future-Proof**: Unified API ready for custom clients
✅ **Flexible**: Supports both integration patterns simultaneously

## Migration Path

### Current State
- Grafana datasources → Native routes (priority 1)
- Custom clients → Can use either (unified preferred)

### Future State  
- Update Grafana datasources to unified paths (when Grafana supports it)
- Deprecate native routes
- All clients use unified API

## Configuration Files Updated

1. ✅ `operator/oculus_operator/templates/gateway_config.py`
   - Added priority-based routing
   - Unified routes (priority 10)
   - Native routes (priority 1)

2. ✅ `operator/oculus_operator/configs/grafana/datasources.py`
   - Configured to use gateway base URL
   - Compatible with native routes

3. ✅ `operator/oculus_operator/configs/mimir/query_frontend.py`
   - Fixed `frontend.address` configuration bug
   - Removed port from address field

## Testing

### Test Unified Routes
```bash
# Metrics
curl -v http://gateway:80/api/v1/metrics/query?query=up
# Should return 200 and query results

# Logs  
curl -v http://gateway:80/api/v1/logs/labels
# Should return 200 and label list

# Traces
curl -v http://gateway:80/api/v1/traces/search
# Should return 200 and search results
```

### Test Native Routes (Grafana)
```bash
# Prometheus
curl -v http://gateway:80/api/v1/query?query=up
# Should return 200 and query results

# Loki
curl -v http://gateway:80/loki/api/v1/labels
# Should return 200 and label list

# Tempo
curl -v http://gateway:80/api/search
# Should return 200 and search results
```

## Summary

The gateway now provides a **best-of-both-worlds solution**:
- ✅ Unified API for modern clients
- ✅ Native API for Grafana compatibility
- ✅ No routing conflicts via priorities
- ✅ Smooth migration path

All observability data flows through a single, intelligent gateway! 🎉

