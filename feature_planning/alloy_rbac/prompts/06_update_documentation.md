# Agent Prompt 06: Update Documentation

## Context

Document the RBAC enhancements in operator documentation and create feature planning documentation.

## Task

Update `operator/docs/self-monitoring.md` and create feature planning documentation.

## Changes to operator/docs/self-monitoring.md

Add new sections:

### 1. RBAC Permissions Section

```markdown
## RBAC Permissions

The self-monitoring agent requires the following permissions:

| Resource | API Group | Verbs | Purpose |
|----------|-----------|-------|---------|
| pods, pods/log | "" (core) | get, list, watch | Log collection and metrics |
| services, endpoints | "" (core) | get, list, watch | Service discovery |
| configmaps | "" (core) | get, list, watch | Dynamic configuration |
| nodes, nodes/proxy | "" (core) | get, list, watch | Node-level metrics |
| ingresses | networking.k8s.io | get, list, watch | Ingress monitoring |
| /metrics | non-resource | get | API metrics scraping |

### Security Model

The RBAC is **namespace-scoped** (Role, not ClusterRole):
- Limited to resources in the Oculus namespace
- Cannot access resources in other namespaces
- Reduced security blast radius
- Aligns with multi-tenant deployments
```

### 2. Node Metrics Section

```markdown
## Node Metrics

The agent automatically discovers nodes for node-level monitoring.

### Configuration

Node discovery is enabled by default and requires no configuration.

### Querying Node Metrics

```promql
# Nodes discovered by Alloy
up{job="kubernetes-nodes"}

# Node metadata
node_info{node="node-1"}
```
```

### 3. Ingress Discovery Section

```markdown
## Ingress Discovery

The agent discovers ingresses in the namespace for monitoring.

### Ingress Metadata

Available labels:
- `ingress`: Ingress name
- `ingress_class`: Ingress class
- `host`: Ingress host
- `path`: Ingress path

### Queries

```promql
# Ingresses by class
count by (ingress_class) (up{job="kubernetes-ingresses"})
```
```

### 4. Security Considerations Section

```markdown
## Security Considerations

### Namespace-Scoped RBAC

Benefits:
- Isolated per tenant/namespace
- Limited blast radius
- Principle of least privilege

Limitations:
- Cannot access resources in other namespaces
- Node access is limited (can list, limited proxy)
```

## Feature Planning Documentation

Create in `feature_planning/alloy_rbac/`:

1. **README.md** - Implementation summary
2. **ARCHITECTURE.md** - Security model and design decisions
3. **HELM_CHART_COMPARISON.md** - Comparison with upstream Helm chart
4. **prompts/** - Agent prompts directory

## Success Criteria

- ✅ RBAC permissions documented
- ✅ Node metrics documented
- ✅ Ingress discovery documented
- ✅ Security model explained
- ✅ Feature planning docs created

