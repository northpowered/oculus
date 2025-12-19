# Grafana Alloy Helm Chart vs Oculus Operator Comparison

## Overview

This document compares the Grafana Alloy Helm chart RBAC configuration with the Oculus Operator implementation.

## RBAC Comparison

### Grafana Alloy Helm Chart

**Source:** https://artifacthub.io/packages/helm/grafana/alloy

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: alloy
rules:
- apiGroups: [""]
  resources:
    - nodes
    - nodes/proxy
    - services
    - endpoints
    - pods
  verbs: ["get", "list", "watch"]
- apiGroups:
    - extensions
  resources:
    - ingresses
  verbs: ["get", "list", "watch"]
- nonResourceURLs:
    - "/metrics"
  verbs: ["get"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: alloy
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: alloy
subjects:
- kind: ServiceAccount
  name: alloy
  namespace: default
```

**Characteristics:**
- Uses `ClusterRole` (cluster-wide permissions)
- Uses `ClusterRoleBinding`
- Cluster-wide access to all resources
- Uses deprecated `extensions` API group
- Minimal permissions (no configmaps, no pods/log)

### Oculus Operator Implementation

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: oculus-self-monitoring
  namespace: oculus-prod
rules:
# Core resources
- apiGroups: [""]
  resources: ["pods", "pods/log"]
  verbs: ["get", "list", "watch"]
- apiGroups: [""]
  resources: ["services", "endpoints"]
  verbs: ["get", "list", "watch"]
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get", "list", "watch"]
# Node monitoring
- apiGroups: [""]
  resources: ["nodes", "nodes/proxy"]
  verbs: ["get", "list", "watch"]
# Ingress discovery (modern API)
- apiGroups: ["networking.k8s.io"]
  resources: ["ingresses"]
  verbs: ["get", "list", "watch"]
# Non-resource URLs
- apiGroups: []
  resources: []
  nonResourceURLs: ["/metrics"]
  verbs: ["get"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: oculus-self-monitoring
  namespace: oculus-prod
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: oculus-self-monitoring
subjects:
- kind: ServiceAccount
  name: oculus-self-monitoring
  namespace: oculus-prod
```

**Characteristics:**
- Uses `Role` (namespace-scoped permissions)
- Uses `RoleBinding`
- Namespace-scoped access only
- Uses modern `networking.k8s.io` API group
- Enhanced permissions (configmaps, pods/log)

## Feature Comparison Table

| Feature | Helm Chart | Oculus Operator | Notes |
|---------|------------|-----------------|-------|
| **RBAC Scope** | Cluster | Namespace | See Security Model |
| **Binding Type** | ClusterRoleBinding | RoleBinding | Matches scope |
| **Pods** | ✅ | ✅ | Both support |
| **Pods/log** | ❌ | ✅ | Operator adds log collection |
| **Services** | ✅ | ✅ | Both support |
| **Endpoints** | ✅ | ✅ | Both support |
| **ConfigMaps** | ❌ | ✅ | Operator adds dynamic config |
| **Nodes** | ✅ | ✅ | Both support |
| **Nodes/proxy** | ✅ | ✅ | Both support (limited in namespace) |
| **Ingresses** | ✅ (extensions) | ✅ (networking.k8s.io) | Operator uses modern API |
| **Non-resource URLs** | ✅ /metrics | ✅ /metrics | Both support |
| **Namespace Filter** | ❌ None | ✅ Per namespace | Operator enforces isolation |
| **Multi-tenancy** | ❌ Not designed | ✅ Native | Operator key feature |

## Permissions Analysis

### Resources in Both

| Resource | Helm Chart | Operator | Access Level |
|----------|------------|----------|--------------|
| pods | Cluster-wide | Namespace | list, watch, get |
| services | Cluster-wide | Namespace | list, watch, get |
| endpoints | Cluster-wide | Namespace | list, watch, get |
| nodes | Cluster-wide | Cluster (limited) | list, watch, get |
| nodes/proxy | Cluster-wide | Namespace context | list, watch, get |
| ingresses | Cluster-wide | Namespace | list, watch, get |
| /metrics | Yes | Yes | get |

### Operator-Only Permissions

| Resource | Purpose | Rationale |
|----------|---------|-----------|
| pods/log | Log collection | Required for loki.source.kubernetes |
| configmaps | Dynamic configuration | For future config updates |

### Why Operator Includes pods/log

The Helm chart doesn't include `pods/log` because it assumes log collection is handled separately. Oculus Operator includes it because:

1. **Integrated Log Collection**: Alloy collects logs via `loki.source.kubernetes`
2. **Single Agent**: One agent for both metrics and logs
3. **Simplified Deployment**: No need for separate log collector

### Why Operator Includes configmaps

ConfigMaps access enables:
- Dynamic configuration updates
- Secret-less configuration (future)
- Configuration discovery patterns

## API Version Differences

### Ingress API

**Helm Chart:**
```yaml
- apiGroups: ["extensions"]
  resources: ["ingresses"]
```

**Status:** Deprecated since Kubernetes 1.14, removed in 1.22

**Oculus Operator:**
```yaml
- apiGroups: ["networking.k8s.io"]
  resources: ["ingresses"]
```

**Status:** Stable since Kubernetes 1.19

**Impact:**
- Operator works with modern Kubernetes versions (1.19+)
- Helm chart requires older Kubernetes or API compatibility

## Security Model Comparison

### Helm Chart Security Model

**Design:** Single-tenant cluster

```
┌─────────────────────────────────────┐
│         Kubernetes Cluster           │
│                                     │
│  ┌──────────────────────────────┐  │
│  │    Alloy (ClusterRole)       │  │
│  │                              │  │
│  │  Can access:                 │  │
│  │  • All namespaces            │  │
│  │  • All pods                  │  │
│  │  • All services              │  │
│  │  • All ingresses             │  │
│  │  • All nodes                 │  │
│  └──────────────────────────────┘  │
└─────────────────────────────────────┘
```

**Blast Radius:** Entire cluster

### Oculus Operator Security Model

**Design:** Multi-tenant isolation

```
┌─────────────────────────────────────────────────┐
│            Kubernetes Cluster                    │
│                                                  │
│  ┌────────────────────┐  ┌────────────────────┐ │
│  │  Tenant A (Role)   │  │  Tenant B (Role)   │ │
│  │  namespace: oculus-a│  │  namespace: oculus-b│ │
│  │                    │  │                    │ │
│  │  Can access:       │  │  Can access:       │ │
│  │  • Pods in oculus-a│  │  • Pods in oculus-b│ │
│  │  • Services (A)    │  │  • Services (B)    │ │
│  │  • Ingresses (A)   │  │  • Ingresses (B)   │ │
│  │  • Nodes (list)    │  │  • Nodes (list)    │ │
│  └────────────────────┘  └────────────────────┘ │
└─────────────────────────────────────────────────┘
```

**Blast Radius:** Single namespace

## Use Case Suitability

### Helm Chart Best For

- ✅ Single-tenant Kubernetes clusters
- ✅ Development/test environments
- ✅ Small-scale deployments
- ✅ Cluster-wide monitoring needs
- ✅ Simple deployment requirements

### Oculus Operator Best For

- ✅ Multi-tenant environments
- ✅ Enterprise deployments
- ✅ Isolated monitoring per tenant
- ✅ Compliance requirements (data isolation)
- ✅ Platform-as-a-Service deployments
- ✅ Shared Kubernetes clusters

## Migration Path

### From Helm Chart to Operator

If migrating from Helm chart to Operator:

1. **Remove ClusterRole and ClusterRoleBinding:**
   ```bash
   kubectl delete clusterrole alloy
   kubectl delete clusterrolebinding alloy
   ```

2. **Deploy via Operator:**
   ```yaml
   apiVersion: oculus.io/v1
   kind: OculusPlatform
   metadata:
     name: my-cluster
   spec:
     namespace: oculus-prod
     selfMonitoring:
       enabled: true
   ```

3. **Operator creates:**
   - Namespace-scoped Role
   - RoleBinding
   - ServiceAccount
   - Alloy Deployment

4. **Verify RBAC:**
   ```bash
   kubectl get role -n oculus-prod
   kubectl get rolebinding -n oculus-prod
   kubectl get serviceaccount -n oculus-prod
   ```

### Configuration Differences

**Helm Chart values.yaml:**
```yaml
alloy:
  rbac:
    create: true
  serviceAccount:
    create: true
```

**Operator CRD:**
```yaml
spec:
  selfMonitoring:
    enabled: true
    # RBAC automatically created
    # ServiceAccount automatically created
```

## Performance Considerations

### Helm Chart

- **API Calls:** More extensive (cluster-wide discovery)
- **Resource Usage:** Higher (more targets)
- **Network:** More cross-namespace traffic

### Oculus Operator

- **API Calls:** Limited (namespace-scoped)
- **Resource Usage:** Lower (filtered targets)
- **Network:** Localized to namespace

## Compliance Considerations

### Data Isolation

**Helm Chart:**
- ❌ No data isolation
- ❌ Can access all tenant data
- ❌ Single service account for all namespaces

**Oculus Operator:**
- ✅ Data isolated per namespace
- ✅ Cannot access other tenant data
- ✅ Separate service account per tenant

### Audit Trail

**Helm Chart:**
- All actions appear as single service account
- Difficult to attribute to specific tenant

**Oculus Operator:**
- Actions attributed to namespace-specific service account
- Clear audit trail per tenant
- Easier compliance reporting

## Recommendations

### Use Helm Chart When:

1. You have a single-tenant cluster
2. You need cluster-wide monitoring
3. You don't require data isolation
4. You want simple, standard deployment
5. You're running in development/test environment

### Use Oculus Operator When:

1. You have multi-tenant requirements
2. You need data isolation between tenants
3. You have compliance requirements
4. You're running in production
5. You want namespace-scoped security
6. You need integrated observability platform

## Conclusion

The Oculus Operator implementation provides:
- ✅ Enhanced security through namespace isolation
- ✅ Multi-tenant support
- ✅ Modern Kubernetes APIs
- ✅ Additional capabilities (logs, configmaps)
- ✅ Better compliance posture
- ✅ Suitable for enterprise deployments

While the Helm chart is simpler and more permissive, the Operator implementation is more secure and suitable for production multi-tenant environments.

## References

- [Grafana Alloy Helm Chart](https://artifacthub.io/packages/helm/grafana/alloy)
- [Kubernetes RBAC Documentation](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)
- [Namespace-scoped vs Cluster-scoped](https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/)

