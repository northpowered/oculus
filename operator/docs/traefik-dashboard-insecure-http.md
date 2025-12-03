# Traefik Dashboard - Insecure HTTP Access

## Configuration Summary

The Traefik dashboard is configured with `insecure: true` and accessible via **HTTP (no TLS)** on the metrics entrypoint.

## Configuration Details

### Entrypoints

```yaml
entryPoints:
  web:
    address: :8080              # HTTP - no TLS
  websecure:
    address: :8443              # HTTPS - with TLS
    http:
      tls: {}                   # TLS enabled
  metrics:
    address: :9090              # HTTP - no TLS (for dashboard)
```

### API Configuration

```yaml
api:
  dashboard: true               # Dashboard enabled
  insecure: true                # Accessible without authentication
```

## What `insecure: true` Means

When `insecure: true` is set:

1. **No Authentication Required**: Dashboard accessible without credentials
2. **Accessible on Entrypoint**: Available on the metrics entrypoint (port 9090)
3. **HTTP Access**: No TLS/HTTPS required (plain HTTP)

## Access Methods

### 1. Direct HTTP Access (Development)

```bash
# Port forward the metrics port
kubectl port-forward -n oculus-01 svc/oculus-gateway 9090:9090

# Access dashboard via HTTP (not HTTPS)
curl http://localhost:9090/dashboard/
open http://localhost:9090/dashboard/
```

### 2. In-Cluster Access

```bash
# From within the cluster - HTTP only
curl http://oculus-gateway.oculus-01.svc.cluster.local:9090/dashboard/
```

### 3. API Endpoints (HTTP)

```bash
# All API endpoints accessible via HTTP
curl http://localhost:9090/api/overview
curl http://localhost:9090/api/http/routers
curl http://localhost:9090/api/http/services
curl http://localhost:9090/api/http/middlewares
```

## Comparison: Entrypoint Access

| Entrypoint | Port | Protocol | TLS | Purpose | Dashboard Access |
|------------|------|----------|-----|---------|------------------|
| `web` | 8080 | HTTP | No | Data traffic | No |
| `websecure` | 8443 | HTTPS | Yes | Secure data traffic | No |
| `metrics` | 9090 | HTTP | No | Metrics & Dashboard | **Yes** ✅ |

## Why HTTP (No TLS) for Dashboard?

### Advantages

1. **Simple Access**: No certificate management for internal monitoring
2. **Fast Development**: Easy to access during development
3. **Internal Only**: Metrics port should not be exposed externally
4. **Monitoring Tools**: Prometheus and other tools expect HTTP for metrics

### Security Model

```
Internet → (blocked) → Port 9090 (Dashboard)
         → Port 8080/8443 (Data traffic)

Internal Network → Port 9090 (Dashboard) ✅
                 → Port 8080/8443 (Data traffic) ✅
```

The dashboard is secure because:
- **Port 9090 is not exposed externally**
- **Network policies restrict access**
- **Only internal cluster traffic allowed**

## Configuration in OculusPlatform CRD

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
      enableDashboard: true    # Dashboard on HTTP (port 9090)
      enableMetrics: true       # Prometheus metrics on same port
```

## Network Policy Example

Restrict dashboard access to monitoring namespace only:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: gateway-metrics-policy
  namespace: oculus-01
spec:
  podSelector:
    matchLabels:
      app: oculus-gateway
  policyTypes:
  - Ingress
  ingress:
  # Allow metrics/dashboard from monitoring namespace
  - from:
    - namespaceSelector:
        matchLabels:
          name: monitoring
    ports:
    - protocol: TCP
      port: 9090
  # Allow data traffic from everywhere
  - from:
    - namespaceSelector: {}
    ports:
    - protocol: TCP
      port: 8080
    - protocol: TCP
      port: 8443
```

## Testing HTTP Access

### 1. Verify No TLS on Metrics Entrypoint

```bash
# Port forward
kubectl port-forward -n oculus-01 svc/oculus-gateway 9090:9090

# Test HTTP access (should work)
curl -v http://localhost:9090/dashboard/

# HTTPS should NOT work (no TLS configured)
curl -v https://localhost:9090/dashboard/
# Expected: connection error or TLS handshake failure
```

### 2. Verify Dashboard is Accessible

```bash
# Should return HTML
curl http://localhost:9090/dashboard/ | grep -i traefik

# API should return JSON
curl http://localhost:9090/api/overview | jq .
```

### 3. Check Configuration

```bash
kubectl get cm -n oculus-01 oculus-gateway-static-config -o yaml
```

Should show:
```yaml
api:
  dashboard: true
  insecure: true
entryPoints:
  metrics:
    address: :9090
```

## Troubleshooting

### Dashboard Returns 404

**Symptom**: `curl http://localhost:9090/dashboard/` returns 404

**Solutions**:
1. Check trailing slash: `/dashboard/` (not `/dashboard`)
2. Verify API is enabled:
   ```bash
   kubectl get cm -n oculus-01 oculus-gateway-static-config -o yaml | grep -A2 "api:"
   ```

### Cannot Access via HTTPS

**Symptom**: `curl https://localhost:9090/dashboard/` fails

**This is expected!** The metrics entrypoint has no TLS configuration. Use HTTP:
```bash
curl http://localhost:9090/dashboard/
```

### Connection Refused

**Solutions**:
1. Verify port forward is running:
   ```bash
   ps aux | grep port-forward
   ```
2. Check service has port 9090:
   ```bash
   kubectl get svc -n oculus-01 oculus-gateway -o jsonpath='{.spec.ports}' | jq '.[] | select(.port==9090)'
   ```
3. Verify pod is running:
   ```bash
   kubectl get pods -n oculus-01 -l app=oculus-gateway
   ```

## Production Recommendations

### ✅ Recommended (Current Configuration)

```yaml
api:
  dashboard: true
  insecure: true
entryPoints:
  metrics:
    address: :9090    # HTTP, no TLS
```

**With network policy** restricting port 9090 to internal traffic only.

### ⚠️ Alternative: Secure Mode (Not Implemented)

If you need TLS and authentication:

```yaml
api:
  dashboard: true
  insecure: false           # Requires authentication
entryPoints:
  metrics:
    address: :9090
    http:
      tls:                  # Enable TLS
        options: default
```

This would require:
- TLS certificates for metrics entrypoint
- Basic auth or other authentication
- More complex configuration

**For internal monitoring, `insecure: true` with HTTP is sufficient.**

## Summary

✅ Dashboard is accessible via **HTTP (no TLS)** on port 9090  
✅ `insecure: true` allows access without authentication  
✅ Metrics entrypoint has no TLS configuration  
✅ Secured by network isolation (port not exposed externally)  
✅ Perfect for internal monitoring and debugging  

Access URL: `http://localhost:9090/dashboard/` (with port-forward)

