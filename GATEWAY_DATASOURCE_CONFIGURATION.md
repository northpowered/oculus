# Gateway-Based Datasource Configuration

## Overview

Updated Grafana datasources to use the **Oculus Gateway** unified API instead of direct backend service connections. This provides better architecture, proper routing, multi-tenancy support, and centralized access control.

## Changes Made

### Before (Direct Backend Access)
```yaml
datasources:
  - name: Mimir
    url: http://mimir-query-frontend:8080
  - name: Loki
    url: http://loki-querier:3100
  - name: Tempo
    url: http://tempo-querier:3200
```

### After (Gateway Unified API)
```yaml
datasources:
  - name: Mimir
    url: http://oculus-gateway.oculus-01.svc.cluster.local:8080
  - name: Loki
    url: http://oculus-gateway.oculus-01.svc.cluster.local:8080/loki
  - name: Tempo
    url: http://oculus-gateway.oculus-01.svc.cluster.local:8080
```

## Architecture Benefits

### 1. **Unified Entry Point**
- Single service endpoint for all observability backends
- Simplified network topology
- Easier to secure and monitor

### 2. **API Routing**
The Gateway provides unified API routing:

**Metrics (Mimir):**
- `/api/v1/*` → Routes to Mimir `/prometheus/api/v1/*`
- Native Prometheus API compatibility
- Grafana Prometheus datasource works seamlessly

**Logs (Loki):**
- `/loki/api/v1/*` → Routes to Loki querier
- `/api/v1/logs/*` → Alternative unified API
- Native Loki API compatibility

**Traces (Tempo):**
- `/api/search` → Routes to Tempo querier
- `/api/traces/*` → Tempo native API
- `/api/v1/traces/*` → Alternative unified API

### 3. **Multi-Tenancy Support**
The Gateway automatically adds tenant headers:
```yaml
middlewares:
  tenant-header:
    headers:
      customRequestHeaders:
        X-Scope-OrgID: default
```

All datasources inherit the correct tenant context automatically.

### 4. **Load Balancing & High Availability**
- Gateway can route to multiple backend instances
- Health checks ensure only healthy backends receive traffic
- Automatic failover if backends become unavailable

### 5. **TLS/mTLS Support**
- Single point for TLS termination
- Optional mTLS between Gateway and backends
- Simplified certificate management

## Gateway Configuration

The Gateway (Traefik) is configured with:

### Routers (Routes)
```yaml
routers:
  # Prometheus-compatible for Mimir
  prometheus-native:
    rule: PathPrefix(`/api/v1/`)
    service: mimir-query-frontend
    priority: 1

  # Loki native API
  loki-native:
    rule: PathPrefix(`/loki/api/v1/`)
    service: loki-querier
    priority: 1

  # Tempo native API
  tempo-native:
    rule: PathPrefix(`/api/search`) || PathPrefix(`/api/traces/`)
    service: tempo-querier
    priority: 1
```

### Services (Backend Targets)
```yaml
services:
  mimir-query-frontend:
    loadBalancer:
      servers:
        - url: http://mimir-query-frontend:8080
      healthCheck:
        path: /ready
        interval: 10s

  loki-querier:
    loadBalancer:
      servers:
        - url: http://loki-querier:3100
      healthCheck:
        path: /ready
        interval: 10s

  tempo-querier:
    loadBalancer:
      servers:
        - url: http://tempo-querier:3200
      healthCheck:
        path: /ready
        interval: 10s
```

## Grafana Datasource Details

### Mimir (Prometheus)
```yaml
- name: Mimir
  type: prometheus
  access: proxy
  url: http://oculus-gateway.oculus-01.svc.cluster.local:8080
  isDefault: true
  jsonData:
    httpMethod: POST
```

**How it works:**
1. Grafana sends query to: `http://gateway:8080/api/v1/query`
2. Gateway rewrites to: `http://mimir-query-frontend:8080/prometheus/api/v1/query`
3. Gateway adds: `X-Scope-OrgID: default`
4. Response returned to Grafana

### Loki (Logs)
```yaml
- name: Loki
  type: loki
  access: proxy
  url: http://oculus-gateway.oculus-01.svc.cluster.local:8080/loki
  jsonData:
    maxLines: 1000
```

**How it works:**
1. Grafana sends query to: `http://gateway:8080/loki/api/v1/query`
2. Gateway routes to: `http://loki-querier:3100/loki/api/v1/query`
3. Gateway adds: `X-Scope-OrgID: default`
4. Response returned to Grafana

### Tempo (Traces)
```yaml
- name: Tempo
  type: tempo
  access: proxy
  url: http://oculus-gateway.oculus-01.svc.cluster.local:8080
  uid: tempo
  jsonData:
    httpMethod: GET
```

**How it works:**
1. Grafana sends query to: `http://gateway:8080/api/search`
2. Gateway routes to: `http://tempo-querier:3200/api/search`
3. Gateway adds: `X-Scope-OrgID: default`
4. Response returned to Grafana

## Network Diagram

### Before
```
┌─────────┐
│ Grafana │
└────┬────┘
     │
     ├─────→ mimir-query-frontend:8080
     ├─────→ loki-querier:3100
     └─────→ tempo-querier:3200
```

### After
```
┌─────────┐
│ Grafana │
└────┬────┘
     │
     ↓
┌──────────────┐
│    Gateway   │ (Unified API + Multi-tenancy)
│   Port 8080  │
└─────┬────────┘
      │
      ├─────→ mimir-query-frontend:8080
      ├─────→ loki-querier:3100
      └─────→ tempo-querier:3200
```

## Implementation

### Operator Template
File: `operator/oculus_operator/templates/grafana_config.py`

```python
def render(self, namespace: str, spec: OculusSpec) -> str:
    """Render Grafana datasources configuration."""
    # Use Gateway unified API endpoints
    gateway_url = (
        f"http://oculus-gateway.{namespace}.svc.cluster.local:8080"
    )
    
    config = f"""apiVersion: 1

datasources:
  - name: Mimir
    type: prometheus
    access: proxy
    url: {gateway_url}
    # ... rest of config
```

### Cluster Update
```bash
# Update ConfigMap
kubectl apply -f grafana-datasources.yaml

# Restart Grafana to pick up changes
kubectl rollout restart deployment/grafana -n oculus-01

# Verify datasources
kubectl exec -n oculus-01 deployment/grafana -- \
  cat /etc/grafana/provisioning/datasources/datasources.yaml
```

## Verification

### Check Gateway Status
```bash
# Gateway pods
kubectl get pods -n oculus-01 | grep gateway

# Gateway logs (should show no errors)
kubectl logs -n oculus-01 deployment/oculus-gateway --tail=50
```

### Test Datasources from Grafana
```bash
# Port-forward Grafana
kubectl port-forward -n oculus-01 svc/grafana 3000:3000

# Access Grafana at http://localhost:3000
# Navigate to: Configuration → Data Sources
# Test each datasource - all should show "Data source is working"
```

### Test API Directly
```bash
# Test Mimir through Gateway
curl -H "X-Scope-OrgID: default" \
  http://gateway:8080/api/v1/labels

# Test Loki through Gateway
curl -H "X-Scope-OrgID: default" \
  http://gateway:8080/loki/api/v1/labels

# Test Tempo through Gateway
curl -H "X-Scope-OrgID: default" \
  http://gateway:8080/api/search
```

## Advantages Over Direct Access

| Aspect | Direct Access | Gateway-Based |
|--------|--------------|---------------|
| **Endpoints** | 3 different URLs | 1 unified URL |
| **Tenant Headers** | Manual configuration | Automatic injection |
| **Load Balancing** | Client-side | Server-side (Gateway) |
| **Health Checks** | None | Built-in with failover |
| **TLS** | Per-service config | Centralized at Gateway |
| **Rate Limiting** | Per-service | Centralized control |
| **Access Logs** | Scattered across services | Unified at Gateway |
| **Security** | Multiple attack surfaces | Single secured entry |

## Future Enhancements

1. **Authentication & Authorization**: Add auth middleware to Gateway
2. **Rate Limiting**: Per-tenant rate limits at Gateway level
3. **Caching**: Response caching for frequently accessed data
4. **Metrics & Monitoring**: Centralized metrics from Gateway
5. **External Access**: Expose Gateway via Ingress for external clients

## Conclusion

Using the Gateway for Grafana datasources provides:
- ✅ Better architecture and separation of concerns
- ✅ Simplified configuration and maintenance
- ✅ Centralized multi-tenancy support
- ✅ Improved security and access control
- ✅ Better observability of query traffic
- ✅ Single point for TLS/mTLS management

This is the **recommended production configuration** for Oculus deployments.

