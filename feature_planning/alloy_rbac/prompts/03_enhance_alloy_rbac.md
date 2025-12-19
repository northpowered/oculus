# Agent Prompt 03: Enhance Alloy RBAC Permissions

## Context

The Alloy builder in `operator/oculus_operator/builders/alloy_builder.py` currently creates a Role with 3 policy rules (pods, services, configmaps). Based on the Grafana Alloy Helm chart best practices, we need to add 3 more rules for nodes, ingresses, and non-resource URLs.

## Task

Update the `_build_rbac` method in `AlloyBuilder` class to add missing RBAC permissions while maintaining namespace-scoped security.

## Current RBAC Rules

```python
rules=[
    PolicyRule(
        api_groups=[""],
        resources=["pods", "pods/log"],
        verbs=["get", "list", "watch"],
    ),
    PolicyRule(
        api_groups=[""],
        resources=["services", "endpoints"],
        verbs=["get", "list", "watch"],
    ),
    PolicyRule(
        api_groups=[""],
        resources=["configmaps"],
        verbs=["get", "list", "watch"],
    ),
]
```

## Required Additions

Add 3 new policy rules:

### 1. Nodes Access

```python
PolicyRule(
    api_groups=[""],
    resources=["nodes", "nodes/proxy"],
    verbs=["get", "list", "watch"],
),
```

**Purpose:** Node-level metrics and discovery
**Note:** In namespace-scoped Roles, can list nodes but limited proxy access

### 2. Ingress Discovery

```python
PolicyRule(
    api_groups=["networking.k8s.io"],
    resources=["ingresses"],
    verbs=["get", "list", "watch"],
),
```

**Purpose:** Ingress autodiscovery for monitoring
**Note:** Uses modern `networking.k8s.io` API (not deprecated `extensions`)

### 3. Non-Resource URLs

```python
PolicyRule(
    api_groups=[],
    resources=[],
    non_resource_urls=["/metrics"],
    verbs=["get"],
),
```

**Purpose:** Scraping /metrics endpoints
**Note:** Allows access to Kubernetes API /metrics endpoint

## Expected Code

```python
def _build_rbac(self, namespace: str, spec: OculusSpec) -> List[Any]:
    """Build RBAC resources using generators.
    
    Args:
        namespace: Kubernetes namespace
        spec: OculusPlatform specification
        
    Returns:
        List of Kubernetes client API objects
    """
    resources = []
    labels = self._get_labels()

    # ServiceAccount
    sa_spec = ServiceAccountSpec(
        name="oculus-self-monitoring",
        namespace=namespace,
        labels=labels,
    )
    resources.append(self.sa_gen.generate(sa_spec))

    # Role (namespace-scoped, not ClusterRole)
    role_spec = RoleSpec(
        name="oculus-self-monitoring",
        namespace=namespace,
        labels=labels,
        rules=[
            # Core resources: pods and pod logs
            PolicyRule(
                api_groups=[""],
                resources=["pods", "pods/log"],
                verbs=["get", "list", "watch"],
            ),
            # Service discovery
            PolicyRule(
                api_groups=[""],
                resources=["services", "endpoints"],
                verbs=["get", "list", "watch"],
            ),
            # ConfigMap access for dynamic configuration
            PolicyRule(
                api_groups=[""],
                resources=["configmaps"],
                verbs=["get", "list", "watch"],
            ),
            # Node-level metrics and discovery
            # Note: In namespace-scoped Roles, can list nodes but limited proxy access
            PolicyRule(
                api_groups=[""],
                resources=["nodes", "nodes/proxy"],
                verbs=["get", "list", "watch"],
            ),
            # Ingress discovery for monitoring
            PolicyRule(
                api_groups=["networking.k8s.io"],
                resources=["ingresses"],
                verbs=["get", "list", "watch"],
            ),
            # Non-resource URLs for metrics scraping
            # Allows scraping /metrics endpoints
            PolicyRule(
                api_groups=[],
                resources=[],
                non_resource_urls=["/metrics"],
                verbs=["get"],
            ),
        ],
    )
    resources.append(self.role_gen.generate(role_spec))

    # RoleBinding (unchanged)
    rb_spec = RoleBindingSpec(
        name="oculus-self-monitoring",
        namespace=namespace,
        labels=labels,
        role_ref=RoleRef(
            api_group="rbac.authorization.k8s.io",
            kind="Role",
            name="oculus-self-monitoring",
        ),
        subjects=[
            Subject(
                kind="ServiceAccount",
                name="oculus-self-monitoring",
                namespace=namespace,
            ),
        ],
    )
    resources.append(self.rb_gen.generate(rb_spec))

    return resources
```

## Documentation Comments

Add inline comments to explain each rule's purpose:

- **Pods/log:** Log collection and pod metrics
- **Services/endpoints:** Service discovery
- **ConfigMaps:** Dynamic configuration
- **Nodes:** Node-level metrics and discovery
- **Ingresses:** Ingress monitoring
- **Non-resource URLs:** Metrics endpoint scraping

## Security Notes

Document limitations in comments:

1. **Namespace Scope:** All rules are in a namespace-scoped Role
2. **Node Access:** Can list nodes (cluster-wide) but proxy access is limited
3. **No Write Access:** All verbs are read-only (get, list, watch)

## Testing

Verify all rules are present:

```python
def test_alloy_rbac_includes_all_expected_rules():
    builder = AlloyBuilder()
    spec = OculusSpec(namespace="test-ns")
    rbac_resources = builder._build_rbac("test-ns", spec)
    
    role = next(r for r in rbac_resources if isinstance(r, client.V1Role))
    
    # Should have 6 rules
    assert len(role.rules) == 6
    
    # Verify each rule type exists
    assert any("pods" in r.resources for r in role.rules if r.resources)
    assert any("services" in r.resources for r in role.rules if r.resources)
    assert any("configmaps" in r.resources for r in role.rules if r.resources)
    assert any("nodes" in r.resources for r in role.rules if r.resources)
    assert any("ingresses" in r.resources for r in role.rules if r.resources)
    assert any(r.non_resource_ur_ls for r in role.rules)
```

## Success Criteria

- ✅ Total of 6 policy rules in Role
- ✅ Nodes and nodes/proxy rule added
- ✅ Ingresses rule added with networking.k8s.io API group
- ✅ Non-resource URLs rule added for /metrics
- ✅ All rules use read-only verbs
- ✅ Inline documentation comments added
- ✅ Namespace-scoped Role maintained (not ClusterRole)

