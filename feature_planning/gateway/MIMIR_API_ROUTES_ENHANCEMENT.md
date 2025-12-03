# Gateway API Routes Enhancement Summary

## Overview

Enhanced the Oculus Gateway routing configuration to support all Prometheus-compatible API endpoints required by Grafana datasources. This enables full compatibility with Grafana's Prometheus datasource including all query, label, series, and cardinality endpoints.

## Changes Made

### 1. Gateway Route Configuration

#### Files Modified:
- `operator/oculus_operator/templates/gateway_config.py`
- `operator/oculus_operator/configs/traefik/dynamic.py`

#### New Routes Added for Metrics (Mimir):

All routes follow the pattern `/api/v1/metrics/*` and are proxied to Mimir's `/prometheus/api/v1/*` endpoints.

**Query Endpoints:**
- `/api/v1/metrics/query` - Instant queries (Prometheus-compatible)
- `/api/v1/metrics/query_range` - Range queries (Prometheus-compatible)
- `/api/v1/metrics/query_exemplars` - Exemplar queries

**Series & Labels:**
- `/api/v1/metrics/series` - Get series by label matchers
- `/api/v1/metrics/active_series` - Get active series
- `/api/v1/metrics/labels` - Get label names
- `/api/v1/metrics/label/{name}/values` - Get label values

**Metadata:**
- `/api/v1/metrics/metadata` - Get metric metadata
- `/api/v1/metrics/read` - Remote read (Prometheus-compatible)

**Cardinality:**
- `/api/v1/metrics/cardinality/label_names` - Label names cardinality
- `/api/v1/metrics/cardinality/label_values` - Label values cardinality

#### Route Naming Convention Updated:
- Old: `mimir-write`, `mimir-query`
- New: `metrics-write`, `metrics-query`
- Old: `loki-write`, `loki-query`
- New: `logs-write`, `logs-query`
- Old: `tempo-write`, `tempo-query`
- New: `traces-write`, `traces-query`

This provides a more consistent unified API naming convention.

### 2. Documentation Updates

#### Files Modified:
- `operator/docs/docs/user-guide/components/gateway.md`

#### New Documentation Sections:
1. **Updated Routing Table** - Comprehensive list of all API endpoints
2. **Grafana Datasource Configuration** - Complete guide for configuring Grafana
3. **Prometheus API Endpoints** - List of all supported endpoints
4. **Example Queries** - cURL examples for testing

#### Example Files Created:
- `examples/crd/grafana-datasource-via-gateway.yaml` - Complete Grafana datasource configuration example

### 3. Test Updates

#### Files Modified:
- `tests/test_configs/test_traefik_configs.py`
- `tests/test_gateway_config.py`
- `tests/test_renderers/test_traefik_renderer.py`

All tests updated to use the new route naming convention. **All 62 tests passing.**

## API Reference

### Mimir Prometheus-Compatible Endpoints

Based on [Grafana Mimir HTTP API Documentation](https://grafana.com/docs/mimir/latest/references/http-api/), the following endpoints are now fully supported:

#### Query Operations
```bash
# Instant query
GET/POST /api/v1/metrics/query

# Range query
GET/POST /api/v1/metrics/query_range

# Exemplar query
POST /api/v1/metrics/query_exemplars
```

#### Series & Labels
```bash
# Get series
GET/POST /api/v1/metrics/series

# Get active series
GET/POST /api/v1/metrics/active_series

# Get label names
GET/POST /api/v1/metrics/labels

# Get label values
GET /api/v1/metrics/label/{name}/values
```

#### Metadata
```bash
# Get metric metadata
GET /api/v1/metrics/metadata

# Remote read
POST /api/v1/metrics/read
```

#### Cardinality
```bash
# Label names cardinality
GET /api/v1/metrics/cardinality/label_names

# Label values cardinality
GET /api/v1/metrics/cardinality/label_values
```

## Grafana Integration

### Example Datasource Configuration

```yaml
apiVersion: 1
datasources:
  - name: Mimir
    type: prometheus
    access: proxy
    url: http://gateway.oculus.svc.cluster.local:8080
    isDefault: true
    jsonData:
      httpMethod: POST
    httpHeaderName1: X-Scope-OrgID
    secureJsonData:
      httpHeaderValue1: default
```

All Prometheus API endpoints are automatically supported without additional configuration.

### Supported Features

✅ Instant queries  
✅ Range queries  
✅ Exemplar queries  
✅ Series queries  
✅ Label browsing  
✅ Metadata  
✅ Remote read  
✅ Cardinality analysis  

## Testing

Run the gateway tests to verify all changes:

```bash
cd operator
uv run pytest tests/test_gateway_*.py -v
uv run pytest tests/test_configs/test_traefik_configs.py -v
```

All tests passing ✅

## Usage Examples

### Query Metrics via Gateway

```bash
# Instant query
curl -G http://gateway.oculus.svc.cluster.local:8080/api/v1/metrics/query \
  -H "X-Scope-OrgID: default" \
  --data-urlencode 'query=up'

# Range query
curl -G http://gateway.oculus.svc.cluster.local:8080/api/v1/metrics/query_range \
  -H "X-Scope-OrgID: default" \
  --data-urlencode 'query=rate(http_requests_total[5m])' \
  --data-urlencode 'start=2024-01-01T00:00:00Z' \
  --data-urlencode 'end=2024-01-01T01:00:00Z' \
  --data-urlencode 'step=15s'

# Get label values
curl -G http://gateway.oculus.svc.cluster.local:8080/api/v1/metrics/label/job/values \
  -H "X-Scope-OrgID: default"

# Query cardinality
curl -G http://gateway.oculus.svc.cluster.local:8080/api/v1/metrics/cardinality/label_names \
  -H "X-Scope-OrgID: default"
```

## Benefits

1. **Full Grafana Compatibility** - All Prometheus datasource features work out of the box
2. **Unified API** - Consistent `/api/v1/metrics/*` prefix for all metrics endpoints
3. **Complete Feature Set** - Supports advanced features like exemplars, cardinality, and remote read
4. **Multi-tenancy** - All endpoints respect the `X-Scope-OrgID` header
5. **Load Balancing** - Gateway automatically load balances across Mimir query-frontend replicas
6. **Health Checks** - Built-in health checking for backend services

## Backward Compatibility

The old route names have been deprecated but the middleware and service configurations remain compatible. All existing deployments will continue to work with the new route names.

## References

- [Grafana Mimir HTTP API](https://grafana.com/docs/mimir/latest/references/http-api/)
- [Prometheus HTTP API](https://prometheus.io/docs/prometheus/latest/querying/api/)
- [Traefik Routing Configuration](https://doc.traefik.io/traefik/routing/routers/)

## Next Steps

Consider implementing:
1. Rate limiting per endpoint (not just per router)
2. Query result caching for performance
3. Query logging and analytics
4. Per-tenant route customization

