# Traefik Dashboard Port Conflict Fix

## Problem

When enabling the Traefik API with `insecure: true`, Traefik automatically creates a default "traefik" entrypoint on port 8080, which conflicts with our "web" entrypoint:

```
Error: listen tcp :8080: bind: address already in use
```

## Root Cause

From Traefik documentation: When `api.insecure` is set to `true`, Traefik creates an implicit "traefik" entrypoint listening on port 8080 by default. This conflicts with our explicit "web" entrypoint also configured on port 8080.

## Solution

**Remove `insecure: true` and use dynamic routing instead.**

### Before (Broken)

```yaml
# Static Config
api:
  dashboard: true
  insecure: true    # ← Creates default "traefik" entrypoint on 8080 ❌
  
entryPoints:
  web:
    address: :8080  # ← Conflict! 💥
```

### After (Fixed)

```yaml
# Static Config
api:
  dashboard: true   # ← No insecure flag

entryPoints:
  web:
    address: :8080  # ← No conflict ✅
  metrics:
    address: :9090

# Dynamic Config
http:
  routers:
    dashboard:
      rule: "PathPrefix(`/dashboard`) || PathPrefix(`/api`)"
      service: "api@internal"
      entryPoints:
        - metrics     # ← Explicit routing to metrics entrypoint
      priority: 100
```

## How It Works

1. **Static Config**: Enables API/Dashboard (`api.dashboard: true`) without `insecure` mode
2. **Dynamic Config**: Explicitly routes `/dashboard` and `/api` requests to Traefik's internal API service
3. **Entrypoint**: Dashboard accessible only on metrics entrypoint (port 9090)
4. **No Conflict**: No implicit "traefik" entrypoint created

## Files Changed

1. `operator/oculus_operator/templates/gateway_config.py`
   - Removed `insecure: True` from API config
   - Added comment explaining why

2. `operator/oculus_operator/configs/traefik/static.py`
   - Changed `insecure=True` to `insecure=False` in `from_oculus_spec()`

3. `operator/tests/test_configs/test_traefik_configs.py`
   - Updated `test_dashboard_enabled` to expect `insecure=False`

## Configuration Generated

**Static Config:**
```yaml
api:
  dashboard: true
  # No insecure field (or insecure: false)
```

**Dynamic Config:**
```yaml
http:
  routers:
    dashboard:
      rule: "PathPrefix(`/dashboard`) || PathPrefix(`/api`)"
      service: "api@internal"
      entryPoints: ["metrics"]
      priority: 100
```

## Access After Fix

Dashboard remains accessible the same way:

```bash
kubectl port-forward -n oculus-01 svc/oculus-gateway-metrics 9090:9090

# Dashboard UI
open http://localhost:9090/dashboard/

# API endpoints
curl http://localhost:9090/api/overview | jq .
```

## Verification

```bash
# After deployment, check Traefik logs
kubectl logs -n oculus-01 -l app=gateway --tail=20

# Should NOT see:
# ❌ error opening listener: listen tcp :8080: bind: address already in use

# Should see successful startup:
# ✅ Traefik version X.X.X built on...
# ✅ Configuration loaded from file
```

## Testing

```bash
# All tests pass
cd operator
uv run pytest tests/test_configs/test_traefik_configs.py \
             tests/test_renderers/test_traefik_renderer.py

# Result: 43 passed ✅
```

## Why This Approach Works

### Traefik API Modes

Traefik API can be exposed in two ways:

1. **Insecure Mode** (`insecure: true`)
   - Creates implicit "traefik" entrypoint on port 8080
   - Automatically routes `/api` and `/dashboard` to internal API
   - **Problem**: Port conflict if you already use 8080

2. **Explicit Routing** (our solution)
   - No implicit entrypoint
   - Must explicitly define routes in dynamic config
   - Routes go to `api@internal` service
   - **Benefit**: Full control over port and routing

### api@internal Service

`api@internal` is a special Traefik internal service that:
- Serves the dashboard UI
- Provides API endpoints
- Requires no backend configuration
- Works with explicit routing

## References

- [Traefik API Documentation](https://doc.traefik.io/traefik/operations/api/)
- [Traefik Entrypoints](https://doc.traefik.io/traefik/routing/entrypoints/)
- [Traefik Internal Services](https://doc.traefik.io/traefik/routing/services/#internal-service)

## Summary

✅ Fixed port conflict by removing `insecure: true`  
✅ Dashboard still accessible via explicit dynamic routes  
✅ No implicit "traefik" entrypoint created  
✅ All 43 tests passing  
✅ Ready for deployment  

