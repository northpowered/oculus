# Consul Implementation Review

**Date**: November 11, 2025  
**Purpose**: Compare Oculus operator Consul implementation with official HashiCorp Consul Helm chart  
**References**:
- [Official Consul Helm Chart](https://github.com/hashicorp/consul-k8s)
- [Consul on Kubernetes Deployment Guide](https://developer.hashicorp.com/consul/tutorials/production-kubernetes/kubernetes-deployment-guide)
- [Consul Helm Chart Reference](https://developer.hashicorp.com/consul/docs/k8s/helm)

---

## Implementation Comparison

### 1. Deployment Architecture

#### Our Implementation ✅
```yaml
Type: StatefulSet (consul servers)
Replicas: 3 (configurable)
Purpose: Key-value store for Mimir/Loki/Tempo ring coordination
Mode: Server mode with clustering
```

#### Official Helm Chart
```yaml
Type: StatefulSet (servers) + DaemonSet (clients)
Servers: StatefulSet with persistent storage
Clients: DaemonSet on each node (for service mesh)
Purpose: Service mesh + service discovery + KV store
```

**Analysis**: ✅ **Correct for our use case**
- We only need Consul as a KV store for observability stack coordination
- StatefulSet is the right choice for Consul servers
- We don't need client DaemonSets since we're not using Consul for service mesh
- Official chart uses the same approach for server nodes

---

### 2. Configuration Management

#### Our Implementation ✅ (with recent fix)
```yaml
Volumes:
  - name: config-ro (ConfigMap, read-only)
  - name: config (emptyDir, writable)
  - name: data (emptyDir)

Init Container:
  - Copies config from config-ro to config (busybox)

Main Container:
  - Uses writable config directory
```

#### Official Helm Chart Approach
The official chart uses **similar patterns** for handling configuration:
- ConfigMaps for base configuration
- Init containers for config preparation
- EmptyDir or PVC for data persistence

**Analysis**: ✅ **Aligned with best practices**
- Read-only ConfigMap is standard Kubernetes practice
- Init container copy pattern is widely used (including official chart)
- Avoids permission issues with Consul trying to chown config directory

---

### 3. Container Configuration

#### Our Implementation
```go
Command: ["agent", "-config-dir=/consul/config"]
Ports:
  - http: 8500
  - dns: 8600
  - server: 8300
  - serf-lan: 8301
  - serf-wan: 8302
```

#### Official Helm Chart
```go
Command: ["consul", "agent", "-config-dir=/consul/config", "-data-dir=/consul/data"]
```

**Analysis**: ⚠️ **Minor differences**
- ✅ Same config-dir approach
- ✅ Same port mappings
- ✅ Agent mode is correct
- ⚠️ We could explicitly add `-data-dir` flag (though it's in config file)

**Recommendation**: Add explicit `-data-dir` flag for clarity:
```go
args: ["agent", "-config-dir=/consul/config", "-data-dir=/consul/data"]
```

---

### 4. Consul Server Configuration

#### Our Configuration (`consul_config.py`)
```json
{
  "datacenter": "oculus",
  "data_dir": "/consul/data",
  "server": true,
  "bootstrap_expect": 3,
  "retry_join": ["consul-0.consul...", "consul-1.consul...", "consul-2.consul..."],
  "client_addr": "0.0.0.0",
  "bind_addr": "0.0.0.0",
  "ui_config": { "enabled": true },
  "connect": { "enabled": true },
  "acl": { "enabled": false }
}
```

#### Official Helm Chart Defaults
```json
{
  "datacenter": "dc1",
  "server": true,
  "bootstrap_expect": 3,
  "retry_join": [...],
  "addresses": { "http": "0.0.0.0" },
  "ports": {...},
  "connect": { "enabled": true },
  "acl": { "enabled": true, "default_policy": "deny" }
}
```

**Analysis**: ⚠️ **Security considerations**
- ✅ Server mode configuration is correct
- ✅ Bootstrap and retry_join are properly configured
- ✅ Connect mesh enabled (though we don't use it)
- ⚠️ **ACLs disabled** - Official chart enables ACLs by default
- ⚠️ **Default policy "allow"** - Official uses "deny"

**Recommendations**:
1. **Security Enhancement**: Consider enabling ACLs in production
2. **UI Access**: Our UI is enabled, which is good for debugging
3. **Datacenter naming**: "oculus" is fine (vs "dc1")

---

### 5. Service Configuration

#### Our Implementation
```yaml
Service:
  Type: ClusterIP
  Ports: http, dns, server, serf-lan, serf-wan
  Headless: consul-headless (for StatefulSet DNS)
```

#### Official Helm Chart
```yaml
Service:
  Type: ClusterIP
  Ports: Same port mappings
  Headless: For StatefulSet pod DNS
  UI Service: Separate service for UI access
```

**Analysis**: ✅ **Correct approach**
- ✅ ClusterIP is appropriate for internal services
- ✅ All necessary ports exposed
- ✅ Headless service for StatefulSet DNS discovery
- ℹ️ Could add separate UI service for convenience (optional)

---

### 6. Volume and Storage

#### Our Implementation
```yaml
Volumes:
  config: emptyDir
  data: emptyDir
```

#### Official Helm Chart
```yaml
Volumes:
  config: ConfigMap or emptyDir with init
  data: PersistentVolumeClaim (default 10Gi)
```

**Analysis**: ⚠️ **Important difference**
- ✅ Config approach is fine
- ⚠️ **Data on emptyDir** - Lost on pod restart
- ❌ Official uses PVC for data persistence

**Recommendation**: 🔴 **HIGH PRIORITY**
```yaml
# Add PVC for data persistence
volumeClaimTemplates:
  - metadata:
      name: data
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 10Gi
```

**Impact**: Without PVC:
- Consul cluster state is lost on pod restart
- Ring membership information is lost
- May cause issues with Mimir/Loki/Tempo coordination

---

### 7. Image Configuration

#### Our Implementation
```python
Image: hashicorp/consul:1.20.1
```

#### Official Helm Chart
```yaml
Image: hashicorp/consul:1.15.0+ (varies by chart version)
```

**Analysis**: ✅ **Using official image**
- ✅ Correct repository (hashicorp/consul)
- ✅ Recent stable version
- ✅ Version is configurable in CRD

---

### 8. Security Context

#### Our Implementation
```yaml
# None explicitly set
```

#### Official Helm Chart
```yaml
securityContext:
  fsGroup: 1000
  runAsUser: 100
  runAsNonRoot: true
podSecurityContext:
  fsGroup: 1000
  runAsUser: 100
  runAsNonRoot: true
```

**Analysis**: ⚠️ **Security gap**
- ❌ No security context set
- ❌ Running as root (default)

**Recommendation**: 🟡 **MEDIUM PRIORITY**
```python
security_context = SecurityContext(
    fs_group=1000,
    run_as_user=100,
    run_as_non_root=True
)
```

---

### 9. Resource Limits

#### Our Implementation
```python
resources:
  requests:
    cpu: "100m"
    memory: "128Mi"
  limits:
    cpu: "500m"
    memory: "512Mi"
```

#### Official Helm Chart Defaults
```yaml
resources:
  requests:
    cpu: "100m"
    memory: "100Mi"
  limits:
    cpu: "100m"
    memory: "100Mi"
```

**Analysis**: ✅ **Reasonable defaults**
- ✅ Our limits are more generous (good for production)
- ✅ Requests match official chart
- ✅ Configurable via CRD

---

### 10. Health Checks

#### Our Implementation
```python
# None configured
```

#### Official Helm Chart
```yaml
livenessProbe:
  httpGet:
    path: /v1/status/leader
    port: 8500
  initialDelaySeconds: 30
  periodSeconds: 10

readinessProbe:
  httpGet:
    path: /v1/status/leader
    port: 8500
  initialDelaySeconds: 10
  periodSeconds: 5
```

**Analysis**: ⚠️ **Missing health checks**
- ❌ No liveness probe
- ❌ No readiness probe

**Recommendation**: 🟡 **MEDIUM PRIORITY**
```python
liveness_probe = ProbeSpec(
    http_get=HttpGetAction(path="/v1/status/leader", port=8500),
    initial_delay_seconds=30,
    period_seconds=10
)
readiness_probe = ProbeSpec(
    http_get=HttpGetAction(path="/v1/status/leader", port=8500),
    initial_delay_seconds=10,
    period_seconds=5
)
```

---

## Summary and Recommendations

### ✅ What We're Doing Right
1. ✅ **StatefulSet for servers** - Correct deployment type
2. ✅ **Server configuration** - Properly configured cluster
3. ✅ **Port mappings** - All necessary ports exposed
4. ✅ **Service setup** - Correct service configuration
5. ✅ **Init container pattern** - Proper fix for read-only ConfigMap
6. ✅ **Official image** - Using hashicorp/consul
7. ✅ **RBAC** - ServiceAccount and minimal permissions

### 🔴 Critical Issues
1. 🔴 **No persistent storage** - Data lost on pod restart
   - **Impact**: High - Cluster state not persisted
   - **Fix**: Add PersistentVolumeClaim for `/consul/data`

### 🟡 Recommended Improvements
2. 🟡 **No security context** - Running as root
   - **Impact**: Medium - Security best practice
   - **Fix**: Add runAsUser, fsGroup, runAsNonRoot

3. 🟡 **No health probes** - No automatic recovery
   - **Impact**: Medium - Kubernetes can't detect issues
   - **Fix**: Add liveness and readiness probes

4. 🟡 **ACLs disabled** - Less secure
   - **Impact**: Low-Medium (internal cluster)
   - **Fix**: Consider enabling ACLs for production

### ℹ️ Optional Enhancements
5. ℹ️ **Explicit data-dir flag** - Add for clarity
6. ℹ️ **Separate UI service** - Easier UI access
7. ℹ️ **Graceful shutdown** - Add preStop hook

---

## Implementation Priority

### Phase 1: Critical Fixes (Now) 🔴
```python
# Add to StatefulSet
volume_claim_templates=[
    VolumeClaimTemplate(
        name="data",
        access_modes=["ReadWriteOnce"],
        resources={"requests": {"storage": "10Gi"}},
        storage_class="standard"  # or configured value
    )
]
```

### Phase 2: Security & Reliability (Next) 🟡
```python
# Add security context
security_context=SecurityContext(
    fs_group=1000,
    run_as_user=100,
    run_as_non_root=True
)

# Add health probes
liveness_probe=ProbeSpec(...)
readiness_probe=ProbeSpec(...)
```

### Phase 3: Production Hardening (Future) ℹ️
- Enable ACLs
- Configure TLS
- Add graceful shutdown
- Resource tuning based on load

---

## Conclusion

Our Consul implementation is **fundamentally sound** and aligns well with the official Helm chart for our specific use case (KV store for observability stack). The main critical issue is the **lack of persistent storage**, which should be addressed immediately to prevent data loss on pod restarts.

The init container pattern we just implemented is **correct and aligned with best practices** for handling read-only ConfigMaps.

**Overall Assessment**: ✅ **Good foundation, needs storage persistence**

