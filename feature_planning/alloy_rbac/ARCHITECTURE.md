# Alloy RBAC Enhancement - Architecture and Design Decisions

## Overview

This document explains the architecture decisions and security model for the Alloy RBAC enhancements.

## Security Model

### Namespace-Scoped vs Cluster-Scoped RBAC

#### Decision: Namespace-Scoped (Role)

The implementation uses namespace-scoped `Role` instead of cluster-scoped `ClusterRole`.

**Rationale:**

1. **Multi-Tenant Isolation**
   - Each Oculus deployment runs in its own namespace
   - Each namespace represents a tenant or environment
   - Monitoring should be isolated per tenant
   - Prevents cross-tenant data access

2. **Principle of Least Privilege**
   - Service account only has access to resources it needs
   - Limited to single namespace reduces attack surface
   - Compromised service account cannot access other namespaces

3. **Security Blast Radius**
   - If Alloy service account is compromised, impact is limited
   - Cannot access resources in other namespaces
   - Cannot modify cluster-wide resources
   - Aligns with defense-in-depth strategy

4. **Compliance and Auditing**
   - Easier to audit permissions per namespace
   - Clearer security boundaries
   - Simpler compliance story for multi-tenant environments

**Trade-offs:**

| Aspect | Namespace-Scoped | Cluster-Scoped |
|--------|------------------|----------------|
| Security | ✅ Higher (isolated) | ⚠️ Lower (cluster-wide) |
| Simplicity | ✅ Clear boundaries | ⚠️ Complex permissions |
| Multi-tenancy | ✅ Native support | ❌ Requires workarounds |
| Node monitoring | ⚠️ Limited | ✅ Full access |
| Cluster metrics | ❌ No access | ✅ Full access |
| Blast radius | ✅ Namespace only | ❌ Entire cluster |

### Node Access in Namespace Roles

#### The Challenge

Nodes are cluster-wide resources with no namespace. However, we use namespace-scoped Roles for security.

#### How It Works

```yaml
# In namespace-scoped Role
rules:
- apiGroups: [""]
  resources: ["nodes", "nodes/proxy"]
  verbs: ["get", "list", "watch"]
```

**What This Allows:**
- ✅ List all nodes in the cluster
- ✅ Read node metadata (labels, annotations)
- ✅ Watch node changes
- ⚠️ Limited access to nodes/proxy endpoints (namespace context)

**What This Prevents:**
- ❌ Modifying node resources
- ❌ Full proxy access across namespaces
- ❌ Accessing kubelet APIs directly

#### Use Cases Supported

1. **Node Discovery**
   ```hcl
   discovery.kubernetes "nodes" {
     role = "node"
   }
   ```
   - Discovers all nodes in cluster
   - Useful for node-level metrics collection
   - Enriches metrics with node labels

2. **Node Metadata**
   ```hcl
   rule {
     source_labels = ["__meta_kubernetes_node_name"]
     target_label  = "node"
   }
   ```
   - Adds node name to metrics
   - Includes node labels (hostname, arch, OS)
   - Enables node-based queries

3. **Monitoring Pod Distribution**
   - Track which pods run on which nodes
   - Monitor node resource utilization
   - Identify scheduling issues

#### Limitations

- Cannot scrape kubelet metrics directly (requires `/nodes/{name}/proxy/metrics`)
- Cannot access node logs or other proxy endpoints
- Sufficient for Oculus self-monitoring use case

### Ingress Discovery

#### Why networking.k8s.io?

```yaml
rules:
- apiGroups: ["networking.k8s.io"]
  resources: ["ingresses"]
  verbs: ["get", "list", "watch"]
```

**Modern API:** `networking.k8s.io/v1` is the current stable API
**Deprecated:** `extensions/v1beta1` is deprecated since Kubernetes 1.14

#### Namespace Scope

Ingress discovery is namespace-scoped:
```hcl
discovery.kubernetes "ingresses" {
  role = "ingress"
  namespaces {
    names = ["oculus-prod"]
  }
}
```

This aligns with security model:
- Only discovers ingresses in Oculus namespace
- Cannot see ingresses in other namespaces
- Sufficient for monitoring Oculus-managed services

### Non-Resource URLs

#### What Are Non-Resource URLs?

Non-resource URLs are Kubernetes API endpoints that don't correspond to standard resources:
- `/metrics` - Kubernetes API metrics
- `/healthz` - Health check endpoints
- `/version` - Version information

#### Implementation

```yaml
rules:
- apiGroups: []
  resources: []
  nonResourceURLs: ["/metrics"]
  verbs: ["get"]
```

**Key Points:**
- `apiGroups` and `resources` must be empty
- Only applies to Kubernetes API server endpoints
- Does NOT grant access to pod /metrics endpoints (that's via pod discovery)

#### Use Case

Allows Alloy to scrape Kubernetes API server metrics:
```promql
# Kubernetes API server metrics
apiserver_request_total
apiserver_request_duration_seconds
```

#### Security Consideration

- Read-only access (GET only)
- Well-defined endpoint (/metrics)
- Standard Prometheus practice
- No access to sensitive endpoints

## Comparison with Helm Chart

### Grafana Alloy Helm Chart (Upstream)

```yaml
# ClusterRole
rules:
- apiGroups: [""]
  resources:
    - nodes
    - nodes/proxy
    - services
    - endpoints
    - pods
  verbs: ["get", "list", "watch"]
- apiGroups: ["extensions"]
  resources:
    - ingresses
  verbs: ["get", "list", "watch"]
- nonResourceURLs:
    - "/metrics"
  verbs: ["get"]
```

**Characteristics:**
- Cluster-scoped (ClusterRole)
- Full cluster access
- Uses deprecated `extensions` API group for ingresses
- Designed for single-tenant clusters

### Oculus Operator Implementation

```yaml
# Role (namespace-scoped)
rules:
- apiGroups: [""]
  resources: ["pods", "pods/log"]
  verbs: ["get", "list", "watch"]
- apiGroups: [""]
  resources: ["services", "endpoints"]
  verbs: ["get", "list", "watch"]
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get", "list", "watch"]
- apiGroups: [""]
  resources: ["nodes", "nodes/proxy"]
  verbs: ["get", "list", "watch"]
- apiGroups: ["networking.k8s.io"]
  resources: ["ingresses"]
  verbs: ["get", "list", "watch"]
- apiGroups: []
  resources: []
  nonResourceURLs: ["/metrics"]
  verbs: ["get"]
```

**Characteristics:**
- Namespace-scoped (Role)
- Isolated per tenant
- Uses modern `networking.k8s.io` API
- Designed for multi-tenant environments
- Includes pods/log and configmaps (Helm chart omitted these)

### Key Differences

| Feature | Helm Chart | Oculus Operator | Reason |
|---------|------------|-----------------|--------|
| Scope | Cluster | Namespace | Multi-tenant security |
| Ingress API | extensions | networking.k8s.io | Modern API (extensions deprecated) |
| ConfigMaps | ❌ | ✅ | Dynamic configuration |
| Pod Logs | ❌ | ✅ | Log collection |
| Security Model | Single-tenant | Multi-tenant | Enterprise use case |

## Design Patterns

### PolicyRule Validation

The `PolicyRule` model uses Pydantic validators to enforce correct usage:

```python
@model_validator(mode='after')
def validate_rule_type(self) -> 'PolicyRule':
    has_resources = bool(self.resources)
    has_non_resource_urls = bool(self.non_resource_urls)
    
    if not has_resources and not has_non_resource_urls:
        raise ValueError("Either 'resources' or 'non_resource_urls' must be provided")
    
    if has_resources and has_non_resource_urls:
        raise ValueError("Cannot specify both 'resources' and 'non_resource_urls'")
    
    if has_resources and not self.api_groups:
        raise ValueError("'api_groups' is required when 'resources' is specified")
    
    if has_non_resource_urls:
        if self.api_groups and any(self.api_groups):
            raise ValueError("'api_groups' should not be specified for non-resource rules")
        self.api_groups = []
        self.resources = []
    
    return self
```

**Benefits:**
- Prevents invalid RBAC rules at model level
- Clear error messages
- Enforces Kubernetes RBAC semantics
- Catches errors early (before deployment)

### Optional Fields with Defaults

```python
api_groups: Optional[List[str]] = Field(
    default=None,
    alias="apiGroups",
    description="API groups (empty string for core API). Required for resource rules."
)
```

**Pattern:**
- Fields are optional at model level
- Validation enforces requirements based on rule type
- Supports both resource and non-resource rules in single model

### Generator Pattern

```python
def _create_policy_rule(self, rule: PolicyRule) -> client.V1PolicyRule:
    return client.V1PolicyRule(
        api_groups=rule.api_groups if rule.api_groups else None,
        resources=rule.resources if rule.resources else None,
        verbs=rule.verbs,
        resource_names=rule.resource_names,
        non_resource_ur_ls=rule.non_resource_urls if rule.non_resource_urls else None,
    )
```

**Pattern:**
- Convert None to None (not empty list) for Kubernetes API
- Handle optional fields gracefully
- Support both rule types in single method

## River Configuration Structure

### Discovery Blocks

```hcl
// Pods - namespace-scoped
discovery.kubernetes "pods" {
  role = "pod"
  namespaces {
    names = ["oculus-prod"]
  }
}

// Nodes - cluster-wide (no namespace filter)
discovery.kubernetes "nodes" {
  role = "node"
}

// Ingresses - namespace-scoped
discovery.kubernetes "ingresses" {
  role = "ingress"
  namespaces {
    names = ["oculus-prod"]
  }
}
```

**Design:**
- Explicit namespace filtering for namespace-scoped resources
- No namespace filter for cluster-wide resources (nodes)
- Consistent naming pattern

### Relabeling Blocks

```hcl
// Per-resource-type relabeling
discovery.relabel "oculus_pods" {
  targets = discovery.kubernetes.pods.targets
  // ... pod-specific rules
}

discovery.relabel "nodes" {
  targets = discovery.kubernetes.nodes.targets
  // ... node-specific rules
}

discovery.relabel "ingresses" {
  targets = discovery.kubernetes.ingresses.targets
  // ... ingress-specific rules
}
```

**Design:**
- Separate relabel block per resource type
- Clear, predictable naming
- Modular and maintainable

## Future Considerations

### Optional ClusterRole Mode

Future enhancement could add optional ClusterRole mode:

```yaml
spec:
  selfMonitoring:
    enabled: true
    rbacScope: "namespace"  # or "cluster"
```

**Use Cases:**
- Single-tenant clusters
- Cross-namespace monitoring
- Full node/kubelet access

**Implementation:**
- Add CRD field for RBAC scope
- Generate ClusterRole when scope="cluster"
- Generate Role when scope="namespace" (default)
- Update tests for both modes

### Additional Discovery Types

Future enhancements could add:
- **Endpoints** discovery for direct endpoint monitoring
- **StatefulSets** for stateful application monitoring
- **DaemonSets** for node-level agents

### Extended Non-Resource URLs

Could add more non-resource endpoints:
- `/healthz` - Health checks
- `/readyz` - Readiness checks
- `/livez` - Liveness checks
- `/version` - Version information

## Conclusion

The namespace-scoped RBAC model provides:
- ✅ Strong security isolation
- ✅ Multi-tenant support
- ✅ Principle of least privilege
- ✅ Sufficient capabilities for self-monitoring
- ✅ Alignment with Oculus architecture
- ✅ Compliance-friendly boundaries

While more limited than cluster-scoped RBAC, it provides the right balance of security and functionality for Oculus self-monitoring use cases.

