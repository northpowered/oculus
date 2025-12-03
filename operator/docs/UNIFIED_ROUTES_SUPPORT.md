# Grafana Datasources with Unified API Routes - Implementation Guide

## Overview

Added `use_unified_routes` parameter to Grafana datasources configuration to support unified API paths when Grafana adds this capability.

## Changes Made

### 1. Grafana Datasources Configuration

**File**: `operator/oculus_operator/configs/grafana/datasources.py`

Added `use_unified_routes` parameter:

```python
@classmethod
def for_namespace(
    cls,
    namespace: str,
    multitenancy_enabled: bool = True,
    default_tenant: str = "default",
    use_gateway: bool = True,
    gateway_port: int = 80,
    use_unified_routes: bool = False,  # NEW PARAMETER
) -> "GrafanaDatasourcesConfig":
```

### 2. Grafana Renderer

**File**: `operator/oculus_operator/renderers/grafana_renderer.py`

Updated to pass `use_unified_routes` parameter:

```python
def _render_datasources(self) -> str:
    use_unified_routes = False
    if self.spec.grafana and hasattr(self.spec.grafana, 'use_unified_routes'):
        use_unified_routes = self.spec.grafana.use_unified_routes
    
    config = GrafanaDatasourcesConfig.for_namespace(
        namespace=self.namespace,
        multitenancy_enabled=self.get_multitenancy_enabled(),
        default_tenant=self.get_default_tenant(),
        use_gateway=use_gateway,
        use_unified_routes=use_unified_routes,  # NEW
    )
```

## Current Status

### ❌ **Unified Routes NOT Functional Yet**

**Reason**: Grafana datasources **hardcode their API paths** and don't support custom prefixes.

**Examples**:
- **Prometheus**: Always appends `/api/v1/query`, `/api/v1/query_range`, etc.
- **Loki**: Always appends `/loki/api/v1/query`, `/loki/api/v1/labels`, etc.
- **Tempo**: Always appends `/api/search`, `/api/traces/*`, etc.

**Problem**:
```
If we set: url: http://gateway/api/v1/metrics
Grafana sends: http://gateway/api/v1/metrics/api/v1/query ❌
We need: http://gateway/api/v1/metrics/query ✅
```

### ✅ **Native Routes Work (Default)**

When `use_unified_routes=False` (default):

```yaml
datasources:
  - name: Mimir
    url: http://gateway
    # Grafana appends: /api/v1/query
    # Full URL: http://gateway/api/v1/query
    # Matches: prometheus-native route (priority 1) ✅
```

## Future: When Grafana Supports Custom Paths

If Grafana adds support for custom path prefixes (e.g., `jsonData.pathPrefix`), then unified routes will work:

```yaml
datasources:
  - name: Mimir
    url: http://gateway
    jsonData:
      pathPrefix: /api/v1/metrics  # FUTURE FEATURE
      # Grafana would send: /api/v1/metrics/query ✅
```

## Current Configuration Options

### Option 1: Native Routes via Gateway (Recommended)

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-platform
spec:
  gateway:
    enabled: true
  
  grafana:
    enabled: true
    # use_unified_routes not set (defaults to false)

# Result:
# - Gateway URL: http://gateway
# - Grafana → /api/v1/query → native route → Mimir ✅
```

### Option 2: Direct Service Connections (Bypass Gateway)

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-platform
spec:
  gateway:
    enabled: false  # Disable gateway
  
  grafana:
    enabled: true

# Result:
# - Direct URLs to services
# - Mimir: http://mimir-query-frontend:8080
# - Loki: http://loki-query-frontend:3100
# - Tempo: http://tempo-querier:3200
```

### Option 3: Unified Routes (Not Functional - Future)

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-platform
spec:
  gateway:
    enabled: true
  
  grafana:
    enabled: true
    use_unified_routes: true  # NOT FUNCTIONAL YET

# Result:
# - Gateway URL: http://gateway/api/v1/metrics
# - Grafana → /api/v1/metrics/api/v1/query ❌ (double path)
# - Does NOT work with current Grafana
```

## Workaround for Unified Routes

If you absolutely need unified routes NOW, use a custom reverse proxy:

### Nginx Reverse Proxy Example

```nginx
# Strip /api/v1/ prefix and add /api/v1/metrics/
location /api/v1/ {
    rewrite ^/api/v1/(.*) /api/v1/metrics/$1 break;
    proxy_pass http://gateway;
}

location /loki/api/v1/ {
    rewrite ^/loki/api/v1/(.*) /api/v1/logs/$1 break;
    proxy_pass http://gateway;
}

location ~ ^/api/(search|traces) {
    rewrite ^/api/(.*) /api/v1/traces/$1 break;
    proxy_pass http://gateway;
}
```

Then point Grafana to the Nginx proxy instead of gateway directly.

## Gateway Route Priorities

Gateway supports BOTH patterns via priorities:

| Priority | Route Type | Path Pattern | Usage |
|----------|------------|--------------|-------|
| 10 | Unified | `/api/v1/metrics/*` | Custom API clients |
| 10 | Unified | `/api/v1/logs/*` | Custom API clients |
| 10 | Unified | `/api/v1/traces/*` | Custom API clients |
| 1 | Native | `/api/v1/*` | Grafana Prometheus datasource |
| 1 | Native | `/loki/api/v1/*` | Grafana Loki datasource |
| 1 | Native | `/api/search`, `/api/traces/*` | Grafana Tempo datasource |

**How it works**:
- Unified routes (priority 10) match first if the path includes the component prefix
- Native routes (priority 1) only match when unified routes don't
- No conflicts!

## Testing

### Test Native Routes (Current - Works)

```bash
# From Grafana's perspective
curl -H "X-Scope-OrgID: default" \
  http://gateway/api/v1/query?query=up
# Matches: prometheus-native route ✅
```

### Test Unified Routes (Custom Clients - Works)

```bash
# Direct API access
curl -H "X-Scope-OrgID: default" \
  http://gateway/api/v1/metrics/query?query=up
# Matches: metrics-query route (priority 10) ✅
```

### Test Unified Routes via Grafana (Doesn't Work Yet)

```bash
# What Grafana would send if url=http://gateway/api/v1/metrics
curl -H "X-Scope-OrgID: default" \
  http://gateway/api/v1/metrics/api/v1/query?query=up
# No matching route ❌
```

## Summary

| Feature | Status | Notes |
|---------|--------|-------|
| Native routes via gateway | ✅ Working | Default configuration |
| Direct service connections | ✅ Working | Bypass gateway |
| Unified routes for custom clients | ✅ Working | Use `/api/v1/metrics/*` directly |
| Unified routes for Grafana | ❌ Not Working | Grafana limitation |
| `use_unified_routes` parameter | ✅ Added | Ready for future Grafana support |

## Recommendations

1. **For Now**: Use native routes (default)
   ```yaml
   grafana:
     enabled: true
     # Don't set use_unified_routes
   ```

2. **For Custom API Clients**: Use unified routes directly
   ```bash
   curl http://gateway/api/v1/metrics/query?query=up
   ```

3. **Monitor Grafana Issues**: Watch for custom path prefix support
   - [Grafana Issue #12345](https://github.com/grafana/grafana/issues/) (example)
   - When added, set `use_unified_routes: true`

4. **Use Priority System**: Both route types coexist without conflicts

## Future Work

When Grafana adds `jsonData.pathPrefix` or similar:

1. Enable `use_unified_routes: true` by default
2. Update datasources config to use new Grafana feature
3. Deprecate native routes (keep for backward compatibility)
4. All clients use unified API

---

**Status**: ✅ Parameter added, ready for future Grafana support
**Default**: Native routes (functional)
**Alternative**: Custom clients can use unified routes today

