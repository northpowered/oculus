# Mimir "Empty Ring" Error - Root Cause Analysis and Fix

## Problem

After fixing the Mimir Query-Frontend configuration, Grafana started showing "Validation failed - empty ring" errors when trying to query metrics.

## Root Cause

The issue was caused by **two missing configurations** for Mimir StatefulSets (ingester, store-gateway, compactor):

### 1. Missing Memberlist Port in Container Ports

The container specifications were missing port 7946 (memberlist gossip protocol):

```python
# BEFORE (incorrect)
ports=[
    PortSpec(name="http", container_port=MIMIR_PORTS.http),
    PortSpec(name="grpc", container_port=MIMIR_PORTS.grpc),
    # Missing memberlist port!
],
```

```python
# AFTER (fixed)
ports=[
    PortSpec(name="http", container_port=MIMIR_PORTS.http),
    PortSpec(name="grpc", container_port=MIMIR_PORTS.grpc),
    PortSpec(name="memberlist", container_port=MIMIR_PORTS.memberlist),  # Added
],
```

### 2. Missing Headless Services for StatefulSets

StatefulSets require **two services**:
1. **Regular ClusterIP service** - for load-balanced access
2. **Headless service (clusterIP: None)** - for direct pod-to-pod communication via DNS

**Why Headless Services are Critical:**
- Memberlist gossip protocol requires pods to discover each other directly
- Headless services create DNS A records for each pod: `{pod-name}.{headless-service}.{namespace}.svc.cluster.local`
- Without headless services, pods can't find each other, memberlist fails to form, and the ring stays empty

**What Was Missing:**
```yaml
# StatefulSets were configured with:
serviceName: mimir-ingester-headless  # But this service didn't exist!
```

## Symptoms

1. **Grafana UI Error:**
   ```
   Validation failed
   empty ring
   ```

2. **Ingester Logs:**
   ```
   ring doesn't exist in KV store yet
   instance not found in ring, adding with no tokens
   auto-joining cluster after timeout  # Never completes
   ```

3. **Querier Logs:**
   ```
   Failed to join 10.43.131.245:7946: dial tcp: connect: connection refused
   memberlist fast-join failed because no node has been successfully reached
   ```

4. **Store-Gateway Logs:**
   ```
   store-gateway is JOINING in the ring  # But never transitions to ACTIVE
   ```

## Solution

### 1. Added Memberlist Port to Constants

Updated `operator/oculus_operator/constants/ports.py`:

```python
@dataclass(frozen=True)
class ComponentPorts:
    """Port configuration for a component."""
    http: int
    grpc: Optional[int] = None
    metrics: Optional[int] = None
    memberlist: Optional[int] = None  # Added for Hashicorp memberlist gossip

MIMIR_PORTS = ComponentPorts(
    http=8080,
    grpc=9095,
    memberlist=7946,  # Added
)

LOKI_PORTS = ComponentPorts(
    http=3100,
    grpc=9096,
    memberlist=7946,  # Added (Loki also uses memberlist)
)
```

### 2. Updated Container Ports

Modified `operator/oculus_operator/builders/mimir_builder.py` - `_create_container()`:

```python
ports=[
    PortSpec(name="http", container_port=MIMIR_PORTS.http),
    PortSpec(name="grpc", container_port=MIMIR_PORTS.grpc),
    PortSpec(name="memberlist", container_port=MIMIR_PORTS.memberlist),  # Added
],
```

### 3. Created Headless Service Builder

Added `_build_headless_service()` method in `mimir_builder.py`:

```python
def _build_headless_service(
    self, namespace: str, name: str, labels: Dict[str, str], selector: Dict[str, str],
    ports: List[Dict[str, int]]
) -> Any:
    """Build a headless Service for StatefulSet pod-to-pod communication.
    
    Headless services (clusterIP: None) are required for StatefulSet pods to
    discover each other via DNS for memberlist gossip protocol.
    """
    service_ports = [
        ServicePort(name=p["name"], port=p["port"], target_port=p["targetPort"])
        for p in ports
    ]
    service_spec = ServiceSpec(
        name=f"{name}-headless",
        namespace=namespace,
        labels=labels,
        selector=selector,
        ports=service_ports,
        type="ClusterIP",
        cluster_ip="None",  # Makes it headless
    )
    return self.service_gen.generate(service_spec)
```

### 4. Updated StatefulSet Builders

Modified `_build_ingester()`, `_build_store_gateway()`, and `_build_compactor()` to create both services:

```python
# Service (regular ClusterIP for load balancing)
service = self._build_service(
    namespace, f"{self.component_name}-{microservice}", labels, selector,
    ports=[
        {"name": "http", "port": 8080, "targetPort": 8080},
        {"name": "grpc", "port": 9095, "targetPort": 9095},
        {"name": "memberlist", "port": 7946, "targetPort": 7946},  # Added
    ]
)

# Headless Service (for StatefulSet pod-to-pod memberlist communication)
headless_service = self._build_headless_service(
    namespace, f"{self.component_name}-{microservice}", labels, selector,
    ports=[
        {"name": "http", "port": 8080, "targetPort": 8080},
        {"name": "grpc", "port": 9095, "targetPort": 9095},
        {"name": "memberlist", "port": 7946, "targetPort": 7946},  # Added
    ]
)

return [configmap, statefulset, service, headless_service]  # Added headless_service
```

## Files Changed

1. `operator/oculus_operator/constants/ports.py` - Added memberlist port constant
2. `operator/oculus_operator/builders/mimir_builder.py`:
   - Added `memberlist` port to container ports
   - Created `_build_headless_service()` method
   - Updated `_build_ingester()` to create headless service
   - Updated `_build_store_gateway()` to create headless service
   - Updated `_build_compactor()` to create headless service
3. `operator/tests/test_configs/test_grafana_configs.py` - Updated tests for gateway usage

## Verification

After deploying the changes, verify:

1. **Headless services exist:**
   ```bash
   kubectl get svc -n oculus-01 | grep headless
   # Should show: mimir-ingester-headless, mimir-store-gateway-headless, mimir-compactor-headless
   ```

2. **Pods can resolve each other:**
   ```bash
   kubectl exec -n oculus-01 mimir-ingester-0 -- nslookup mimir-ingester-0.mimir-ingester-headless.oculus-01.svc.cluster.local
   # Should return the pod's IP address
   ```

3. **Memberlist port is open:**
   ```bash
   kubectl exec -n oculus-01 mimir-ingester-0 -- netstat -tuln | grep 7946
   # Should show port 7946 listening
   ```

4. **Ring is populated:**
   ```bash
   kubectl exec -n oculus-01 mimir-ingester-0 -- wget -qO- http://localhost:8080/ring
   # Should show ingester instances in ACTIVE state
   ```

5. **Grafana queries work:**
   - Open Grafana
   - Test Prometheus datasource connection
   - Should now succeed without "empty ring" error

## Related Issues

- [Mimir Query-Frontend Configuration Fix](./mimir-query-frontend-config-fix.md)
- [Troubleshooting Mimir Component Communication](./troubleshooting-mimir-communication.md)

## References

- [Mimir Architecture - Ring](https://grafana.com/docs/mimir/latest/references/architecture/components/ring/)
- [Kubernetes StatefulSets - Headless Services](https://kubernetes.io/docs/concepts/services-networking/service/#headless-services)
- [Hashicorp Memberlist](https://github.com/hashicorp/memberlist)

