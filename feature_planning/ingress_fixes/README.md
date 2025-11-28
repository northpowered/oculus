# Ingress Fixes - OculusPlatform

## Overview

This directory contains the plan and prompts for fixing Ingress resource creation for Grafana and Oculus Gateway components.

## Problem Statement

**Symptoms:**
- `kubectl get ingress -n oculus-01` returns "No resources found"
- Ingress configurations are defined in OculusPlatform spec but not created
- Grafana and Gateway are accessible only via ClusterIP/LoadBalancer services

**OculusPlatform Spec (expected):**
```yaml
grafana:
  ingress:
    enabled: true
    host: oculus.localhost
    pathPrefix: /grafana
    className: traefik

gateway:
  ingress:
    enabled: true
    host: oculus.localhost
    pathPrefix: /api
    className: traefik
```

## Root Cause Analysis

### Issue 1: Missing IngressGenerator

The generators module is missing an `IngressGenerator` class:

**Current generators:**
```
generators/
├── configmap_generator.py    ✅
├── deployment_generator.py   ✅
├── job_generator.py          ✅
├── rbac_generator.py         ✅
├── service_generator.py      ✅
├── statefulset_generator.py  ✅
└── ingress_generator.py      ❌ MISSING
```

### Issue 2: Raw Dict vs. Kubernetes Client Object

Both `GrafanaBuilder._build_ingress()` and `GatewayBuilder._build_ingress()` return a **raw Python dictionary**:

```python
def _build_ingress(self, namespace: str, spec: OculusSpec) -> Optional[Dict]:
    # ...
    ingress = {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "Ingress",
        # ...
    }
    return ingress  # Returns dict, NOT V1Ingress
```

### Issue 3: ResourceApplier Type Checking

The `ResourceApplier.apply()` method uses `isinstance()` checks:

```python
def apply(self, resource: Any) -> bool:
    # ...
    if isinstance(resource, client.V1Ingress):  # ❌ dict fails this check
        return self._apply_ingress(resource, namespace, name)
    else:
        logger.warning(f"Unsupported resource type: {resource_type}")
        return False  # ← Ingress falls here!
```

### Issue 4: Missing Pydantic Model for Ingress

```
k8s_models/
├── base.py
├── configmap.py
├── deployment.py
├── job.py
├── rbac.py
├── service.py
├── statefulset.py
└── ingress.py               ❌ MISSING
```

## Impact

| Component | Service | Ingress | External Access |
|-----------|---------|---------|-----------------|
| Grafana | ✅ ClusterIP:3000 | ❌ Not created | ❌ No |
| Gateway | ✅ LoadBalancer:80,443 | ❌ Not created | ⚠️ Via LoadBalancer only |

## Solution Architecture

### Create Missing Components

```
k8s_models/
└── ingress.py                # NEW: Pydantic model for Ingress

generators/
└── ingress_generator.py      # NEW: Converts Pydantic → V1Ingress

builders/
├── grafana_builder.py        # UPDATE: Use IngressGenerator
└── gateway_builder.py        # UPDATE: Use IngressGenerator
```

## Fix Priority

1. **P0 - Critical:** Create `IngressGenerator` class
2. **P0 - Critical:** Create `IngressSpec` Pydantic model
3. **P0 - Critical:** Update `GrafanaBuilder` to use IngressGenerator
4. **P0 - Critical:** Update `GatewayBuilder` to use IngressGenerator
5. **P1 - High:** Add tests for Ingress generation

## Documents

| File | Description |
|------|-------------|
| [ANALYSIS.md](./ANALYSIS.md) | Detailed code flow analysis |
| [CHECKLIST.md](./CHECKLIST.md) | Implementation checklist |
| [prompts/](./prompts/) | Agent prompts for each fix |

## Prompts for Agents

1. [01_create_ingress_model.md](./prompts/01_create_ingress_model.md) - Create Pydantic model for Ingress
2. [02_create_ingress_generator.md](./prompts/02_create_ingress_generator.md) - Create IngressGenerator
3. [03_update_grafana_builder.md](./prompts/03_update_grafana_builder.md) - Update GrafanaBuilder
4. [04_update_gateway_builder.md](./prompts/04_update_gateway_builder.md) - Update GatewayBuilder
5. [05_add_ingress_tests.md](./prompts/05_add_ingress_tests.md) - Add comprehensive tests

## Success Criteria

After implementation:
- [ ] `kubectl get ingress -n oculus-01` shows grafana-ingress and oculus-gateway-ingress
- [ ] Grafana accessible at http://oculus.localhost/grafana
- [ ] Gateway accessible at http://oculus.localhost/api
- [ ] All unit tests passing
- [ ] Integration tests passing

## Quick Verification Commands

```bash
# Check ingress resources
kubectl get ingress -n oculus-01

# Check ingress details
kubectl describe ingress grafana-ingress -n oculus-01
kubectl describe ingress oculus-gateway-ingress -n oculus-01

# Test access (requires /etc/hosts entry or DNS)
curl -v http://oculus.localhost/grafana/api/health
curl -v http://oculus.localhost/api/ping
```

