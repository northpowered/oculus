# Traefik Dashboard Access via Metrics Entrypoint

## Overview

Added support for accessing the Traefik dashboard via the `metrics` entrypoint (port 9090). This provides a convenient way to monitor and debug gateway routing without exposing the dashboard on the main web entrypoint.

## Changes Made

### 1. Added API Configuration to Static Config

**File:** `operator/oculus_operator/configs/traefik/static.py`

Added `TraefikAPIConfig` model:

```python
class TraefikAPIConfig(BaseConfig):
    """API and Dashboard configuration."""

    dashboard: bool = Field(
        default=True,
        description="Enable Traefik dashboard"
    )
    insecure: bool = Field(
        default=False,
        description="Enable insecure mode (dashboard on entrypoint)",
    )
```

Updated `TraefikStaticConfig` to include API field:

```python
class TraefikStaticConfig(BaseModel):
    entryPoints: Dict[str, TraefikEntryPointConfig] = ...
    providers: TraefikProvidersConfig = ...
    api: Optional[TraefikAPIConfig] = Field(default=None)  # ← Added
    ping: TraefikPingConfig = ...
    log: TraefikLogConfig = ...
    # ...
```

### 2. Updated `from_oculus_spec` Method

Added `enable_dashboard` parameter to control dashboard enablement:

```python
@classmethod
def from_oculus_spec(
    cls,
    enable_metrics: bool = True,
    enable_access_log: bool = True,
    enable_dashboard: bool = True,  # ← New parameter
    mtls_enabled: bool = False,
    # ...
) -> "TraefikStaticConfig":
    # Build API/Dashboard config
    api = None
    if enable_dashboard:
        api = TraefikAPIConfig(
            dashboard=True,
            insecure=True,  # Accessible on metrics entrypoint
        )
    # ...
```

### 3. Added `enable_dashboard` to Gateway Routing Config

**File:** `operator/oculus_operator/models.py`

```python
class GatewayRoutingConfig(BaseModel):
    """Gateway routing configuration."""

    enable_compression: bool = Field(default=True, ...)
    enable_access_log: bool = Field(default=True, ...)
    enable_metrics: bool = Field(default=True, ...)
    enable_dashboard: bool = Field(          # ← Added
        default=True,
        alias="enableDashboard",
        description="Enable Traefik dashboard on metrics entrypoint",
    )
    # ...
```

### 4. Updated Traefik Renderer

**File:** `operator/oculus_operator/renderers/traefik_renderer.py`

```python
config = TraefikStaticConfig.from_oculus_spec(
    enable_metrics=...,
    enable_access_log=...,
    enable_dashboard=(                       # ← Added
        self.spec.gateway.routing.enable_dashboard
        if (self.spec.gateway and self.spec.gateway.routing)
        else True
    ),
    mtls_enabled=...,
    # ...
)
```

## Configuration Output

### YAML Example

```yaml
entryPoints:
  web:
    address: :8080
  websecure:
    address: :8443
  metrics:
    address: :9090
api:
  dashboard: true
  insecure: true
metrics:
  prometheus:
    entryPoint: metrics
```

## Usage

### In OculusPlatform CRD

Enable/disable the dashboard via the gateway routing configuration:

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
      enableAccessLog: true
```

### Disable Dashboard

To disable the dashboard for security reasons:

```yaml
spec:
  gateway:
    routing:
      enableDashboard: false
```

## Accessing the Dashboard

### 1. Port Forward (Development)

```bash
# Forward the metrics port to localhost
kubectl port-forward -n oculus-01 svc/oculus-gateway 9090:9090

# Open dashboard in browser
open http://localhost:9090/dashboard/
```

### 2. Internal Access (In-Cluster)

```bash
# From within the cluster
curl http://oculus-gateway.oculus-01.svc.cluster.local:9090/dashboard/
```

### 3. Via Ingress (Production)

Create an ingress to expose the metrics endpoint:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: traefik-dashboard
  namespace: oculus-01
spec:
  rules:
  - host: traefik.example.com
    http:
      paths:
      - path: /dashboard
        pathType: Prefix
        backend:
          service:
            name: oculus-gateway
            port:
              number: 9090
```

## Dashboard Features

The Traefik dashboard provides:

### 1. **HTTP Routers Overview**
- View all configured routes
- Check rule priorities
- Monitor router status
- View applied middlewares

### 2. **Services Overview**
- List all backend services
- Check health status
- View load balancer configuration
- Monitor server health

### 3. **Middlewares**
- View all configured middlewares
- Check middleware chains
- Inspect rate limiting
- Monitor compression

### 4. **Entrypoints**
- HTTP and HTTPS entrypoints
- Traffic statistics
- Protocol distribution

## Dashboard Endpoints

When `insecure: true` is set, the following endpoints are available on port 9090:

- `/dashboard/` - Main dashboard UI
- `/api/overview` - API overview
- `/api/http/routers` - List HTTP routers
- `/api/http/services` - List HTTP services
- `/api/http/middlewares` - List middlewares
- `/api/entrypoints` - List entrypoints

### Example API Calls

```bash
# Get all routers
curl http://localhost:9090/api/http/routers | jq .

# Get all services
curl http://localhost:9090/api/http/services | jq .

# Get specific router details
curl http://localhost:9090/api/http/routers/metrics-query@file | jq .
```

## Security Considerations

### Why `insecure: true`?

The `insecure` mode makes the API/dashboard available on the specified entrypoint (metrics) **without authentication**. This is acceptable for the metrics entrypoint because:

1. **Port Segregation**: The metrics port (9090) is separate from data ports (8080/8443)
2. **Network Policies**: Can be restricted to internal cluster traffic only
3. **No Data Exposure**: Dashboard shows configuration, not user data
4. **Monitoring Integration**: Prometheus metrics also available on same port

### Production Security

For production environments, consider:

1. **Disable Public Access**: Don't expose port 9090 to the internet
2. **Use Network Policies**: Restrict access to metrics port
   ```yaml
   apiVersion: networking.k8s.io/v1
   kind: NetworkPolicy
   metadata:
     name: gateway-metrics-policy
   spec:
     podSelector:
       matchLabels:
         app: oculus-gateway
     ingress:
     - from:
       - namespaceSelector:
           matchLabels:
             name: monitoring
       ports:
       - protocol: TCP
         port: 9090
   ```

3. **Use mTLS**: If exposing externally, enable mTLS for the metrics entrypoint
4. **Disable Dashboard**: Set `enableDashboard: false` if not needed

## Testing

### Unit Tests

All tests pass:

```bash
cd /Users/northpowered/projects/oculus/operator
uv run pytest tests/test_configs/test_traefik_configs.py \
            tests/test_renderers/test_traefik_renderer.py -v
# Result: 41 passed
```

### Manual Verification

```bash
# Deploy gateway with dashboard enabled
kubectl apply -f examples/tests/oculus-platform.yaml

# Wait for gateway to be ready
kubectl wait --for=condition=ready pod -l app=oculus-gateway -n oculus-01

# Port forward
kubectl port-forward -n oculus-01 svc/oculus-gateway 9090:9090

# Access dashboard
open http://localhost:9090/dashboard/

# Check API
curl http://localhost:9090/api/overview | jq .
```

## Troubleshooting

### Dashboard Not Accessible

1. **Check API is enabled in config:**
   ```bash
   kubectl get cm -n oculus-01 oculus-gateway-static-config -o yaml | grep -A2 "api:"
   ```
   Should show:
   ```yaml
   api:
     dashboard: true
     insecure: true
   ```

2. **Check port is exposed:**
   ```bash
   kubectl get svc -n oculus-01 oculus-gateway -o jsonpath='{.spec.ports}' | jq .
   ```
   Should include port 9090.

3. **Check pod logs:**
   ```bash
   kubectl logs -n oculus-01 -l app=oculus-gateway --tail=50 | grep -i dashboard
   ```

### 404 Not Found

Make sure to access `/dashboard/` (with trailing slash):
- ✅ `http://localhost:9090/dashboard/`
- ❌ `http://localhost:9090/dashboard`

### Connection Refused

Port forward might have died:
```bash
# Kill old port-forward
pkill -f "port-forward.*9090"

# Start new one
kubectl port-forward -n oculus-01 svc/oculus-gateway 9090:9090
```

## Files Modified

1. `operator/oculus_operator/configs/traefik/static.py` - Added API config model
2. `operator/oculus_operator/models.py` - Added enable_dashboard field
3. `operator/oculus_operator/renderers/traefik_renderer.py` - Pass dashboard parameter

## References

- [Traefik Dashboard Documentation](https://doc.traefik.io/traefik/operations/dashboard/)
- [Traefik API Documentation](https://doc.traefik.io/traefik/operations/api/)
- [Traefik Entrypoints](https://doc.traefik.io/traefik/routing/entrypoints/)

