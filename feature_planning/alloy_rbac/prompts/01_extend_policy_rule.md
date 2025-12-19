# Agent Prompt 01: Extend PolicyRule Model

## Context

The current `PolicyRule` model in `operator/oculus_operator/k8s_models/rbac.py` only supports resource-based rules (api_groups + resources). We need to add support for non-resource URL rules (nonResourceURLs) to enable permissions like `/metrics` endpoint access.

## Task

Extend the `PolicyRule` Pydantic model to support both resource-based and non-resource URL-based RBAC rules.

## Requirements

1. **Add `non_resource_urls` field:**
   - Type: `Optional[List[str]]`
   - Alias: `nonResourceURLs` (for Kubernetes API compatibility)
   - Default: `None`
   - Description: "Non-resource URLs (e.g., /metrics, /healthz)"

2. **Make existing fields optional:**
   - `api_groups`: Change from required to `Optional[List[str]]`
   - `resources`: Change from required to `Optional[List[str]]`

3. **Add model validation:**
   - Either `resources` OR `non_resource_urls` must be provided (not both, not neither)
   - If `resources` is provided, `api_groups` is required
   - If `non_resource_urls` is provided, `api_groups` should not be specified
   - Use Pydantic's `@model_validator(mode='after')` decorator

4. **Update docstrings:**
   - Add comprehensive class docstring with examples
   - Show example of resource rule
   - Show example of non-resource URL rule

## Expected Code

```python
from pydantic import model_validator

class PolicyRule(BaseModel):
    """Policy rule for RBAC.
    
    Examples:
        Resource rule:
        ```python
        PolicyRule(
            api_groups=[""],
            resources=["pods"],
            verbs=["get", "list"]
        )
        ```
        
        Non-resource rule:
        ```python
        PolicyRule(
            api_groups=[],
            resources=[],
            non_resource_urls=["/metrics"],
            verbs=["get"]
        )
        ```
    """
    model_config = ConfigDict(populate_by_name=True)
    
    api_groups: Optional[List[str]] = Field(...)
    resources: Optional[List[str]] = Field(...)
    verbs: List[str] = Field(...)
    resource_names: Optional[List[str]] = Field(...)
    non_resource_urls: Optional[List[str]] = Field(
        None,
        alias="nonResourceURLs",
        description="Non-resource URLs"
    )
    
    @model_validator(mode='after')
    def validate_rule_type(self) -> 'PolicyRule':
        # Validation logic here
        return self
```

## Validation Logic

```python
@model_validator(mode='after')
def validate_rule_type(self) -> 'PolicyRule':
    has_resources = bool(self.resources)
    has_non_resource_urls = bool(self.non_resource_urls)
    
    # Must have one or the other
    if not has_resources and not has_non_resource_urls:
        raise ValueError("Either 'resources' or 'non_resource_urls' must be provided")
    
    # Cannot have both
    if has_resources and has_non_resource_urls:
        raise ValueError("Cannot specify both 'resources' and 'non_resource_urls'")
    
    # Resource rules require api_groups
    if has_resources and not self.api_groups:
        raise ValueError("'api_groups' is required when 'resources' is specified")
    
    # Non-resource rules should not have api_groups
    if has_non_resource_urls:
        if self.api_groups and any(self.api_groups):
            raise ValueError("'api_groups' should not be specified for non-resource rules")
        self.api_groups = []
        self.resources = []
    
    return self
```

## Testing

Verify the model works correctly:

```python
# Should work
rule1 = PolicyRule(api_groups=[""], resources=["pods"], verbs=["get"])
rule2 = PolicyRule(api_groups=[], resources=[], non_resource_urls=["/metrics"], verbs=["get"])

# Should fail
rule3 = PolicyRule(resources=[], verbs=["get"])  # Neither specified
rule4 = PolicyRule(api_groups=[""], resources=["pods"], non_resource_urls=["/metrics"], verbs=["get"])  # Both specified
rule5 = PolicyRule(resources=["pods"], verbs=["get"])  # Missing api_groups
```

## Success Criteria

- ✅ `non_resource_urls` field added with proper alias
- ✅ `api_groups` and `resources` are optional
- ✅ Validation enforces mutual exclusivity
- ✅ Validation enforces api_groups requirement for resources
- ✅ Docstrings include examples
- ✅ All test cases pass

