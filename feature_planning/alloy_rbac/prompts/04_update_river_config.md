# Agent Prompt 04: Update River Configuration

## Context

The Alloy River configuration generator in `operator/oculus_operator/configs/alloy/river_config.py` currently discovers only pods and services. We need to add node and ingress discovery blocks with relabeling rules.

## Task

Update `_render_discovery` and `_render_relabel` methods to add node and ingress discovery.

## Changes Required

### 1. Update _render_discovery Method

Add nodes and ingresses discovery blocks:

```python
def _render_discovery(self) -> str:
    return f'''// ======================================================
// DISCOVERY: Namespace-Scoped Kubernetes Discovery
// ======================================================

// Discover pods in the same namespace only
discovery.kubernetes "pods" {{
  role = "pod"
  namespaces {{
    names = ["{self.namespace}"]
  }}
}}

// Discover services in the same namespace
discovery.kubernetes "services" {{
  role = "service"
  namespaces {{
    names = ["{self.namespace}"]
  }}
}}

// Discover nodes for node-level metrics
// Note: Nodes are cluster-wide, but filtered by namespace-scoped pods
discovery.kubernetes "nodes" {{
  role = "node"
}}

// Discover ingresses in the same namespace
discovery.kubernetes "ingresses" {{
  role = "ingress"
  namespaces {{
    names = ["{self.namespace}"]
  }}
}}'''
```

### 2. Add Node and Ingress Relabeling

Append to `_render_relabel` method after the existing oculus_pods relabel block:

```python
// ======================================================
// NODE RELABELING: Extract node metadata
// ======================================================

// Relabel nodes for node-level monitoring
discovery.relabel "nodes" {
  targets = discovery.kubernetes.nodes.targets

  // Add node name
  rule {
    source_labels = ["__meta_kubernetes_node_name"]
    target_label  = "node"
  }

  // Add node hostname
  rule {
    source_labels = ["__meta_kubernetes_node_label_kubernetes_io_hostname"]
    target_label  = "hostname"
  }

  // Add instance label for node
  rule {
    source_labels = ["__meta_kubernetes_node_name"]
    target_label  = "instance"
  }

  // Add architecture label
  rule {
    source_labels = ["__meta_kubernetes_node_label_kubernetes_io_arch"]
    target_label  = "arch"
  }

  // Add OS label
  rule {
    source_labels = ["__meta_kubernetes_node_label_kubernetes_io_os"]
    target_label  = "os"
  }

  // Set job for node metrics
  rule {
    replacement  = "kubernetes-nodes"
    target_label = "job"
  }
}

// ======================================================
// INGRESS RELABELING: Extract ingress metadata
// ======================================================

// Relabel ingresses for ingress monitoring
discovery.relabel "ingresses" {
  targets = discovery.kubernetes.ingresses.targets

  // Add ingress name
  rule {
    source_labels = ["__meta_kubernetes_ingress_name"]
    target_label  = "ingress"
  }

  // Add ingress namespace
  rule {
    source_labels = ["__meta_kubernetes_namespace"]
    target_label  = "namespace"
  }

  // Add ingress class
  rule {
    source_labels = ["__meta_kubernetes_ingress_class_name"]
    target_label  = "ingress_class"
  }

  // Add ingress host (first one if multiple)
  rule {
    source_labels = ["__meta_kubernetes_ingress_host"]
    target_label  = "host"
    regex         = "([^,]+)"
  }

  // Add ingress path
  rule {
    source_labels = ["__meta_kubernetes_ingress_path"]
    target_label  = "path"
  }

  // Set job for ingress monitoring
  rule {
    replacement  = "kubernetes-ingresses"
    target_label = "job"
  }
}
```

## Success Criteria

- ✅ Node discovery block added
- ✅ Ingress discovery block added (namespace-scoped)
- ✅ Node relabeling block with 6 rules
- ✅ Ingress relabeling block with 6 rules
- ✅ Tests pass for new discovery types

