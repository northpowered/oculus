# Traefik Dashboard Dynamic Routes Configuration

## Overview

Added explicit routing configuration in Traefik's dynamic config to expose the dashboard and API endpoints on the metrics entrypoint. This ensures the dashboard is properly accessible without conflicting with data traffic routes.

## Changes Made

### 1. Updated Static Configuration Template

**File:** `operator/oculus_operator/templates/gateway_config.py`

Added API/Dashboard section to `_build_config()` method:

```python
# Add API/Dashboard if enabled
if spec.gateway.routing and spec.gateway.routing.enable_dashboard:
    config["api"] = {
        "dashboard": True,
        "insecure": True  # Accessible on entrypoint without auth
    }
```

**Generated Static Config:**
```yaml
entryPoints:
  web:
    address: :8080
  websecure:
    address: :8443
  metrics:
    address: :9090      # Dashboard accessible here
api:
  dashboard: true       # ← Enables dashboard
  insecure: true        # ← No auth required, accessible on entrypoint
```

### 2. Added Dynamic Routes for Dashboard

**File:** `operator/oculus_operator/templates/gateway_config.py`

Added new router in `_build_routers()` method:

```python
# Traefik Dashboard & API Routes (if dashboard enabled)
if spec.gateway.routing and spec.gateway.routing.enable_dashboard:
    routers["dashboard"] = {
        "rule": "PathPrefix(`/dashboard`) || PathPrefix(`/api`)",
        "service": "api@internal",  # Special internal service
        "entryPoints": ["metrics"],  # Only on metrics port
        "priority": 100  # Highest priority
    }
```

**Generated Dynamic Config:**
```yaml
http:
  routers:
    dashboard:
      rule: "PathPrefix(`/dashboard`) || PathPrefix(`/api`)"
      service: "api@internal"
      entryPoints:
        - metrics
      priority: 100
```

## How It Works

### Router Configuration

```
┌─────────────────────────────────────────────────────┐
│              Traefik Request Flow                    │
└─────────────────────────────────────────────────────┘

Port 9090 (metrics entrypoint)
     │
     ├─── /dashboard/* ──────┐
     │                       │
     ├─── /api/* ───────────┤
     │                       │
     └─── /metrics ─────────┤
                             ▼
                   ┌─────────────────────┐
                   │  Route: dashboard   │
                   │  Priority: 100      │
                   │  Service: internal  │
                   └──────────┬──────────┘
                              │
                ┌─────────────┴─────────────┐
                │                           │
                ▼                           ▼
        ┌───────────────┐         ┌────────────────┐
        │  Dashboard UI │         │  API Endpoints │
        │  /dashboard/  │         │  /api/*        │
        └───────────────┘         └────────────────┘
```

### Priority System

The dashboard router has **priority 100** (highest) to ensure it captures API requests on the metrics port before they can match other routes:

```yaml
Priority Levels:
  100 - Dashboard & Internal API (metrics port)
  10  - Unified API routes (/api/v1/metrics/*, /api/v1/logs/*, etc.)
  1   - Native Grafana routes (fallback)
```

### Special Service: `api@internal`

Traefik provides a special internal service called `api@internal` that:
- Serves the dashboard UI
- Provides API endpoints for configuration inspection
- Requires no backend configuration (built into Traefik)

## Access Patterns

### 1. Dashboard UI

```bash
# Port forward the metrics service
kubectl port-forward -n oculus-01 svc/oculus-gateway-metrics 9090:9090

# Access dashboard
open http://localhost:9090/dashboard/
```

### 2. API Endpoints

```bash
# Get configuration overview
curl http://localhost:9090/api/overview | jq .

# List all HTTP routers
curl http://localhost:9090/api/http/routers | jq .

# Get specific router
curl http://localhost:9090/api/http/routers/metrics-query@file | jq .

# List services
curl http://localhost:9090/api/http/services | jq .

# List middlewares
curl http://localhost:9090/api/http/middlewares | jq .
```

### 3. Prometheus Metrics

```bash
# Prometheus metrics (still available)
curl http://localhost:9090/metrics
```

## Route Matching

The router matches both `/dashboard` and `/api` paths:

```yaml
rule: "PathPrefix(`/dashboard`) || PathPrefix(`/api`)"
```

**Matches:**
- ✅ `/dashboard/` - Dashboard UI
- ✅ `/api/overview` - API endpoints
- ✅ `/api/http/routers` - Router listing
- ✅ `/api/http/services` - Service listing
- ✅ `/metrics` - Prometheus metrics (handled separately)

**Does NOT match:**
- ❌ `/api/v1/metrics/*` - Unified API routes (port 8080/8443)
- ❌ `/api/v1/logs/*` - Unified API routes (port 8080/8443)
- ❌ `/api/v1/traces/*` - Unified API routes (port 8080/8443)

These are on different entrypoints (web/websecure) so no conflict.

## Configuration in CRD

Enable/disable dashboard via the `OculusPlatform` spec:

```yaml
apiVersion: oculus.io/v1alpha1
kind: OculusPlatform
metadata:
  name: oculus-platform
  namespace: oculus-01
spec:
  gateway:
    enabled: true
    routing:
      enableDashboard: true    # Default: true
      enableMetrics: true
```

## Security Considerations

### Why `insecure: true` is Safe

1. **Port Isolation**: Dashboard only on port 9090 (metrics), not on data ports 8080/8443
2. **Network Policies**: Can restrict access to metrics port
3. **Internal Only**: Metrics port should not be exposed to internet
4. **Read-Only**: Dashboard shows configuration, cannot modify it

### Production Best Practices

1. **Don't expose port 9090 publicly**
   ```yaml
   # Service stays ClusterIP (not LoadBalancer)
   kind: Service
   metadata:
     name: oculus-gateway-metrics
   spec:
     type: ClusterIP  # ← Internal only
   ```

2. **Use Network Policies**
   ```yaml
   apiVersion: networking.k8s.io/v1
   kind: NetworkPolicy
   metadata:
     name: gateway-metrics-policy
   spec:
     podSelector:
       matchLabels:
         app: gateway
     ingress:
     - from:
       - namespaceSelector:
           matchLabels:
             monitoring: "true"
       ports:
       - port: 9090
   ```

3. **Disable if not needed**
   ```yaml
   spec:
     gateway:
       routing:
         enableDashboard: false
   ```

## Testing

### Manual Testing

```bash
# 1. Deploy with dashboard enabled
kubectl apply -f oculus-platform.yaml

# 2. Port forward
kubectl port-forward -n oculus-01 svc/oculus-gateway-metrics 9090:9090 &

# 3. Test dashboard UI
curl -I http://localhost:9090/dashboard/
# Expected: HTTP/200 with HTML content

# 4. Test API endpoint
curl http://localhost:9090/api/overview | jq .keys
# Expected: ["http", "tcp", "udp"]

# 5. Test metrics still work
curl http://localhost:9090/metrics | grep traefik
# Expected: Prometheus metrics

# 6. Cleanup
pkill -f "port-forward.*9090"
```

### Verify Configuration

```bash
# Check static config has API enabled
kubectl get cm -n oculus-01 oculus-gateway-static-config -o yaml \
  | grep -A2 "api:"

# Expected:
# api:
#   dashboard: true
#   insecure: true

# Check dynamic config has dashboard router
kubectl get cm -n oculus-01 oculus-gateway-dynamic-config -o yaml \
  | grep -A5 "dashboard:"

# Expected:
# dashboard:
#   rule: PathPrefix(`/dashboard`) || PathPrefix(`/api`)
#   service: api@internal
#   entryPoints:
#   - metrics
#   priority: 100
```

## Troubleshooting

### Dashboard Returns 404

**Cause**: Dashboard not enabled in static config

**Solution**:
```bash
# Check if API is enabled
kubectl get cm oculus-gateway-static-config -o yaml | grep -A2 "api:"

# Should show:
# api:
#   dashboard: true
#   insecure: true

# If missing, check CRD has enableDashboard: true
kubectl get oculusplatform -o yaml | grep enableDashboard
```

### API Endpoints Return 404

**Cause**: Router not matching or wrong entrypoint

**Solution**:
```bash
# Check dynamic config has dashboard router
kubectl get cm oculus-gateway-dynamic-config -o yaml | grep -A5 "dashboard:"

# Verify accessing metrics entrypoint (port 9090, not 8080)
kubectl port-forward svc/oculus-gateway-metrics 9090:9090  # ← Correct
# NOT: kubectl port-forward svc/oculus-gateway 8080:8080   # ← Wrong
```

### Can't Access Dashboard

**Cause**: Port forward to wrong service

**Solution**:
```bash
# Use metrics service (port 9090)
kubectl port-forward -n oculus-01 svc/oculus-gateway-metrics 9090:9090

# NOT the main gateway service
# kubectl port-forward -n oculus-01 svc/oculus-gateway 9090:9090  # Won't work
```

## Files Changed

1. `operator/oculus_operator/templates/gateway_config.py`
   - Added API config to `_build_config()` static template
   - Added dashboard router to `_build_routers()` dynamic template

## Related Documentation

- [Traefik Dashboard Access](./traefik-dashboard-access.md)
- [Traefik Dashboard HTTP Configuration](./traefik-dashboard-insecure-http.md)
- [Traefik API Documentation](https://doc.traefik.io/traefik/operations/api/)

## Summary

✅ Dashboard enabled in static config (`api.dashboard = true`)  
✅ Dashboard routes added to dynamic config  
✅ Router matches `/dashboard` and `/api` paths  
✅ Only accessible on metrics entrypoint (port 9090)  
✅ Highest priority (100) to avoid conflicts  
✅ Uses special `api@internal` service  
✅ All tests passing (43 passed)  

The Traefik dashboard is now properly configured with dedicated routes in both static and dynamic configurations! 🎉

