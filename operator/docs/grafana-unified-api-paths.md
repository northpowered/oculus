# Grafana Datasources with Unified API - Path Rewriting Solution

## Problem

Grafana datasources have hardcoded API paths:
- **Prometheus**: Always appends `/api/v1/query`, `/api/v1/query_range`, etc.
- **Loki**: Always appends `/loki/api/v1/query`, etc.
- **Tempo**: Always appends `/api/search`, `/api/traces/*`, etc.

We want to use unified paths:
- `/api/v1/metrics/*` for Prometheus/Mimir
- `/api/v1/logs/*` for Loki
- `/api/v1/traces/*` for Tempo

But if we set datasource URL to `http://gateway/api/v1/metrics`, Grafana will request:
```
http://gateway/api/v1/metrics/api/v1/query  ❌ (double /api/v1/)
```

## Solution: Gateway Route Configuration

We configure the gateway to accept BOTH patterns and route them correctly:

### Option 1: Use Unified Paths (Recommended for API clients)

**URL**: `http://gateway/api/v1/metrics`
**Grafana sends**: `/api/v1/metrics/query`, `/api/v1/metrics/query_range`, etc.
**Gateway matches**: `PathPrefix('/api/v1/metrics/')`
**Gateway rewrites**: `/api/v1/metrics/query` → `/prometheus/api/v1/query`

### Option 2: Keep Datasources Using Direct Service Names (Current Implementation)

**URL**: `http://gateway` (base)
**Grafana sends**: `/api/v1/query`, `/api/v1/query_range`, etc.
**Problem**: Conflicts with other services using `/api/v1/*`
**Solution**: We need to add back native routes OR use service subdomains

## Implemented Solution

Since Grafana cannot be configured to avoid the `/api/v1/` prefix, we have two approaches:

### Approach A: Subdomain-based Routing (Recommended)

```yaml
# Mimir datasource
url: http://mimir.gateway.oculus.svc.cluster.local
# Grafana appends: /api/v1/query
# Full URL: http://mimir.gateway.oculus.svc.cluster.local/api/v1/query
```

Gateway routes:
```yaml
routers:
  mimir-subdomain:
    rule: Host(`mimir.gateway.oculus.svc.cluster.local`) && PathPrefix(`/api/v1/`)
    service: mimir-query-frontend
    middlewares: [tenant-header, rewrite-to-prometheus]
```

### Approach B: Path-based with Prefix Stripping

```yaml
# Mimir datasource  
url: http://gateway.oculus.svc.cluster.local/metrics
# Grafana appends: /api/v1/query
# Full URL: http://gateway.oculus.svc.cluster.local/metrics/api/v1/query
```

Gateway routes:
```yaml
routers:
  mimir-prefixed:
    rule: PathPrefix(`/metrics/api/v1/`)
    service: mimir-query-frontend
    middlewares: [tenant-header, strip-metrics-prefix, rewrite-to-prometheus]

middlewares:
  strip-metrics-prefix:
    replacePathRegex:
      regex: "^/metrics(/api/v1/.*)"
      replacement: "$1"
```

## Current Implementation Status

✅ **Removed native routes** to avoid conflicts
✅ **Unified API routes** work for API clients
❌ **Grafana datasources** need manual configuration

## Grafana Configuration Required

Until Grafana adds path prefix support, users must:

**Option 1**: Use direct service names (bypassing gateway)
```yaml
datasources:
  - name: Mimir
    url: http://mimir-query-frontend.oculus-01.svc.cluster.local:8080
```

**Option 2**: Use gateway with path prefix stripping (requires middleware update)
```yaml
datasources:
  - name: Mimir
    url: http://gateway.oculus-01.svc.cluster.local/metrics
    # Grafana → /metrics/api/v1/query
    # Gateway strips /metrics → /api/v1/query
    # Gateway rewrites → /prometheus/api/v1/query
```

**Option 3**: Add native routes back for Grafana compatibility
```python
# In gateway_config.py
routers["prometheus-native"] = {
    "rule": "PathPrefix(`/api/v1/`)",
    "service": "mimir-query-frontend",
    "middlewares": middlewares + ["rewrite-prometheus-query"],
    "priority": 1  # Lowest priority
}
```

## Recommendation

For now, **re-enable native routes with lowest priority** to maintain Grafana compatibility:

1. Native routes handle Grafana's standard paths
2. Unified API routes handle custom API clients
3. Priority ensures unified routes match first when applicable

## Implementation

Update `gateway_config.py` to add back native routes with priority = 1.

