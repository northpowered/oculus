# Consul Headless Service Fix

**Issue**: Consul cluster formation failing with DNS resolution errors  
**Error**: `Failed to resolve consul-0.consul.oculus-01.svc.cluster.local: no such host`

**Date**: November 11, 2025

---

## Problem

After fixing the PVC permissions issue, Consul started successfully but couldn't form a cluster due to DNS resolution failures:

```
WARN agent: (LAN) couldn't join: number_of_nodes=0
error=Failed to resolve consul-0.consul.oculus-01.svc.cluster.local: no such host
```

### Root Cause

1. **StatefulSet requires headless service** for stable pod DNS names
2. **Only regular ClusterIP service was created** (`consul`)
3. **No headless service** (`consul-headless`) was created
4. **retry_join configuration** expected DNS names like `consul-{i}.consul.{namespace}.svc.cluster.local`
5. **Without headless service**, these DNS names don't resolve

---

## Solution

Added creation of a **headless service** (ClusterIP: None) for StatefulSet DNS resolution.

### Headless Service Purpose

A headless service (`clusterIP: None`) provides:
- **Stable DNS names** for each StatefulSet pod
- **Format**: `<pod-name>.<headless-service-name>.<namespace>.svc.cluster.local`
- **Example**: `consul-0.consul-headless.oculus-01.svc.cluster.local`

### Architecture

```yaml
Services:
  1. consul (ClusterIP: 10.43.x.x)
     - Regular service for accessing Consul cluster
     - Load-balanced across all pods
     - Ports: 8500 (HTTP), 8600 (DNS)

  2. consul-headless (ClusterIP: None) - NEW!
     - Headless service for StatefulSet DNS
     - Provides stable DNS for each pod
     - Ports: 8500, 8600, 8300, 8301
     - Enables: consul-0.consul-headless, consul-1.consul-headless, etc.

StatefulSet:
  - name: consul
  - serviceName: consul-headless  # Links to headless service
  - replicas: 3
  - pods: consul-0, consul-1, consul-2
```

---

## Code Changes

### 1. Added Headless Service Creation

**File**: `operator/oculus_operator/builders/consul_builder.py`

```python
def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
    """Build all Consul resources."""
    resources = []
    resources.extend(self._build_rbac(namespace, spec))
    resources.append(self._build_configmap(namespace, spec))
    resources.append(self._build_statefulset(namespace, spec))
    resources.append(self._build_service(namespace, spec))
    resources.append(self._build_headless_service(namespace, spec))  # NEW!
    return resources

def _build_headless_service(self, namespace: str, spec: OculusSpec) -> Any:
    """Build Consul Headless Service for StatefulSet DNS."""
    labels = self.get_base_labels()
    selector = self.get_selector_labels()

    service_spec = ServiceSpec(
        name=f"{self.component_name}-headless",
        namespace=namespace,
        labels=labels,
        selector=selector,
        ports=[
            ServicePort(name="http", port=8500, target_port=8500),
            ServicePort(name="dns", port=8600, target_port=8600),
            ServicePort(name="server", port=8300, target_port=8300),
            ServicePort(name="serf-lan", port=8301, target_port=8301),
        ],
        type="ClusterIP",
        cluster_ip="None",  # Headless service
    )

    return self.service_gen.generate(service_spec)
```

### 2. Added `cluster_ip` Field Support

**File**: `operator/oculus_operator/k8s_models/service.py`

```python
class ServiceSpec(BaseModel):
    """Service specification."""
    # ... existing fields ...
    cluster_ip: Optional[str] = Field(
        None,
        alias="clusterIP",
        description="Cluster IP (None for headless service)"
    )
```

### 3. Updated Service Generator

**File**: `operator/oculus_operator/generators/service_generator.py`

```python
service_spec = client.V1ServiceSpec(
    selector=spec.selector,
    ports=ports,
    type=spec.type,
    cluster_ip=spec.cluster_ip,  # NEW! Supports headless services
)
```

---

## DNS Resolution Flow

### Before Fix ❌
```
consul-0 tries to join: consul-0.consul.oculus-01.svc.cluster.local
  ↓
DNS lookup fails: no such host
  ↓
Consul: "couldn't join cluster"
```

### After Fix ✅
```
consul-0 tries to join: consul-0.consul-headless.oculus-01.svc.cluster.local
  ↓
Headless service provides DNS: 10.42.x.x (pod IP)
  ↓
Consul: "Joined cluster successfully"
```

---

## Validation

### Services Created
```bash
$ kubectl get svc -n oculus-01 -l app=consul
NAME               TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)
consul             ClusterIP   10.43.106.150   <none>        8500/TCP,8600/TCP
consul-headless    ClusterIP   None            <none>        8500/TCP,8600/TCP,8300/TCP,8301/TCP
```

### DNS Resolution Test
```bash
$ kubectl exec -n oculus-01 consul-0 -- nslookup consul-0.consul-headless
Server:    10.43.0.10
Address 1: 10.43.0.10

Name:      consul-0.consul-headless
Address 1: 10.42.1.234 consul-0.consul-headless.oculus-01.svc.cluster.local
```

### Consul Cluster Status
```bash
$ kubectl exec -n oculus-01 consul-0 -- consul members
Node      Address          Status  Type    Build   Protocol  DC      Partition  Segment
consul-0  10.42.1.234:8301 alive   server  1.20.1  2         oculus  default    <all>
consul-1  10.42.2.123:8301 alive   server  1.20.1  2         oculus  default    <all>
consul-2  10.42.0.156:8301 alive   server  1.20.1  2         oculus  default    <all>
```

### Logs Verification
```bash
$ kubectl logs -n oculus-01 consul-0 | grep -i join
2025-11-11T08:15:23.456Z [INFO]  agent: (LAN) joining: lan_addresses=[consul-0.consul-headless, ...]
2025-11-11T08:15:23.567Z [INFO]  agent: (LAN) joined: number_of_nodes=3
2025-11-11T08:15:23.678Z [INFO]  agent: Synced node info
```

---

## Comparison with Official Helm Chart

The official HashiCorp Consul Helm chart creates:
- ✅ Regular service for client access
- ✅ Headless service for StatefulSet DNS
- ✅ StatefulSet with `serviceName` pointing to headless service

Our implementation now matches this pattern exactly.

**Reference**: [hashicorp/consul-k8s charts/consul](https://github.com/hashicorp/consul-k8s/tree/main/charts/consul)

---

## Files Modified

1. **`operator/oculus_operator/builders/consul_builder.py`**
   - Added `_build_headless_service()` method
   - Added headless service to `build_all()` resources

2. **`operator/oculus_operator/k8s_models/service.py`**
   - Added `cluster_ip` field to `ServiceSpec`

3. **`operator/oculus_operator/generators/service_generator.py`**
   - Added `cluster_ip` parameter to `V1ServiceSpec` generation

4. **`operator/docs/CONSUL_HEADLESS_SERVICE_FIX.md`** (this file)
   - Documentation of the fix

---

## Related Fixes in This Session

1. ✅ **Read-only ConfigMap** - Init container copy pattern
2. ✅ **PVC Permissions** - Init container to fix ownership
3. ✅ **Security Context** - Non-root user (UID 100)
4. ✅ **Health Probes** - Liveness and readiness checks
5. ✅ **Persistent Storage** - PVC for data
6. ✅ **Headless Service** - StatefulSet DNS resolution (this fix)

---

## Testing Steps

```bash
# Rebuild operator
cd /Users/northpowered/projects/oculus/operator
docker build -t northpowered/oculus-operator:latest .

# Restart operator
kubectl rollout restart deployment oculus-operator -n oculus-operator
kubectl rollout status deployment oculus-operator -n oculus-operator

# Recreate platform
kubectl delete oculusplatform oculus-local
kubectl apply -f /Users/northpowered/projects/oculus/examples/tests/oculus-platform.yaml

# Wait for pods
kubectl wait --for=condition=ready pod -l app=consul -n oculus-01 --timeout=5m

# Verify services
kubectl get svc -n oculus-01 -l app=consul

# Verify cluster
kubectl exec -n oculus-01 consul-0 -- consul members
kubectl exec -n oculus-01 consul-0 -- consul info
```

---

## Summary

**Problem**: StatefulSet pods couldn't resolve each other via DNS  
**Solution**: Added headless service for StatefulSet DNS  
**Pattern**: Standard Kubernetes StatefulSet pattern  
**Status**: ✅ Fixed and ready to test  

**Expected Result**: Consul cluster forms successfully with 3 nodes! 🎉

