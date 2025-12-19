# Agent Prompt 02: Update RoleGenerator

## Context

The `RoleGenerator` in `operator/oculus_operator/generators/rbac_generator.py` currently only handles resource-based policy rules. After extending the `PolicyRule` model to support non-resource URLs, we need to update the generator to create Kubernetes `V1PolicyRule` objects that include `non_resource_ur_ls`.

## Task

Update the `_create_policy_rule` method in `RoleGenerator` class to handle both resource and non-resource URL rules.

## Current Code

```python
def _create_policy_rule(self, rule: PolicyRule) -> client.V1PolicyRule:
    """Create V1PolicyRule from PolicyRule."""
    return client.V1PolicyRule(
        api_groups=rule.api_groups,
        resources=rule.resources,
        verbs=rule.verbs,
        resource_names=rule.resource_names,
    )
```

## Required Changes

1. **Add `non_resource_ur_ls` parameter** to `V1PolicyRule` construction
2. **Handle None values** properly (Kubernetes API prefers None over empty lists in some cases)
3. **Update docstring** to explain both rule types
4. **Handle optional fields** (api_groups and resources may be None for non-resource rules)

## Expected Code

```python
def _create_policy_rule(self, rule: PolicyRule) -> client.V1PolicyRule:
    """Create V1PolicyRule from PolicyRule.
    
    Handles both resource-based rules (api_groups + resources) and
    non-resource rules (non_resource_urls).
    
    Args:
        rule: PolicyRule with either resources or non_resource_urls
        
    Returns:
        V1PolicyRule Kubernetes client object
    """
    return client.V1PolicyRule(
        api_groups=rule.api_groups if rule.api_groups else None,
        resources=rule.resources if rule.resources else None,
        verbs=rule.verbs,
        resource_names=rule.resource_names,
        non_resource_ur_ls=rule.non_resource_urls if rule.non_resource_urls else None,
    )
```

## Kubernetes API Parameter

Note that the Kubernetes Python client uses `non_resource_ur_ls` (not `non_resource_urls`):

```python
# Kubernetes client API
class V1PolicyRule:
    def __init__(
        self,
        api_groups=None,
        non_resource_ur_ls=None,  # Note the spelling
        resource_names=None,
        resources=None,
        verbs=None,
    ):
        ...
```

## Testing

The generator should correctly handle:

1. **Resource rule:**
   ```python
   rule = PolicyRule(
       api_groups=[""],
       resources=["pods"],
       verbs=["get", "list"]
   )
   v1_rule = generator._create_policy_rule(rule)
   assert v1_rule.api_groups == [""]
   assert v1_rule.resources == ["pods"]
   assert v1_rule.non_resource_ur_ls is None
   ```

2. **Non-resource rule:**
   ```python
   rule = PolicyRule(
       api_groups=[],
       resources=[],
       non_resource_urls=["/metrics"],
       verbs=["get"]
   )
   v1_rule = generator._create_policy_rule(rule)
   assert v1_rule.non_resource_ur_ls == ["/metrics"]
   assert v1_rule.api_groups is None or v1_rule.api_groups == []
   ```

3. **Rule with resource_names:**
   ```python
   rule = PolicyRule(
       api_groups=[""],
       resources=["configmaps"],
       verbs=["get"],
       resource_names=["my-config"]
   )
   v1_rule = generator._create_policy_rule(rule)
   assert v1_rule.resource_names == ["my-config"]
   ```

## Integration

The `generate` method already calls `_create_policy_rule` for each rule:

```python
def generate(self, spec: RoleSpec) -> client.V1Role:
    # ... metadata creation ...
    
    # Create policy rules (this will now handle non-resource rules too)
    rules = [self._create_policy_rule(rule) for rule in spec.rules]
    
    # ... role creation ...
```

No changes needed to `generate` method - it will automatically work with the updated `_create_policy_rule`.

## Success Criteria

- ✅ `_create_policy_rule` includes `non_resource_ur_ls` parameter
- ✅ Method handles None values correctly
- ✅ Docstring explains both rule types
- ✅ Both resource and non-resource rules generate correctly
- ✅ No changes needed to `generate` method

