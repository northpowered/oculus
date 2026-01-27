"""
Pydantic models for Kubernetes RBAC resources.
"""

from typing import Optional, List, Dict
from pydantic import BaseModel, Field, ConfigDict, model_validator


class ServiceAccountSpec(BaseModel):
    """ServiceAccount specification."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., description="ServiceAccount name")
    namespace: str = Field(..., description="Namespace")
    labels: Dict[str, str] = Field(
        default_factory=dict,
        description="ServiceAccount labels"
    )
    annotations: Optional[Dict[str, str]] = Field(
        None,
        description="ServiceAccount annotations"
    )


class PolicyRule(BaseModel):
    """Policy rule for RBAC.
    
    A policy rule holds information that describes a policy rule, but does not contain
    information about who the rule applies to or which namespace the rule applies to.
    
    Can specify either:
    - Resource rules: api_groups + resources + verbs (e.g., pods, services)
    - Non-resource rules: non_resource_urls + verbs (e.g., /metrics, /healthz)
    
    Examples:
        Resource rule:
        ```python
        PolicyRule(
            api_groups=[""],
            resources=["pods", "services"],
            verbs=["get", "list", "watch"]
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
    
    api_groups: Optional[List[str]] = Field(
        default=None,
        alias="apiGroups",
        description="API groups (empty string for core API). Required for resource rules."
    )
    resources: Optional[List[str]] = Field(
        default=None,
        description="Resource names (e.g., pods, services). Required for resource rules."
    )
    verbs: List[str] = Field(
        ...,
        description="Verbs (get, list, watch, create, update, patch, delete)"
    )
    resource_names: Optional[List[str]] = Field(
        None,
        alias="resourceNames",
        description="Specific resource names to limit access to"
    )
    non_resource_urls: Optional[List[str]] = Field(
        None,
        alias="nonResourceURLs",
        description="Non-resource URLs (e.g., /metrics, /healthz). Used for non-resource rules."
    )
    
    @model_validator(mode='after')
    def validate_rule_type(self) -> 'PolicyRule':
        """Validate that either resources or non_resource_urls is provided, but not both."""
        has_resources = bool(self.resources)
        has_non_resource_urls = bool(self.non_resource_urls)
        
        if not has_resources and not has_non_resource_urls:
            raise ValueError("Either 'resources' or 'non_resource_urls' must be provided")
        
        if has_resources and has_non_resource_urls:
            raise ValueError("Cannot specify both 'resources' and 'non_resource_urls' in the same rule")
        
        # For resource rules, api_groups is required
        if has_resources and not self.api_groups:
            raise ValueError("'api_groups' is required when 'resources' is specified")
        
        # For non-resource rules, api_groups should be empty or None
        if has_non_resource_urls:
            if self.api_groups and any(self.api_groups):
                raise ValueError("'api_groups' should not be specified for non-resource rules")
            # Ensure api_groups is empty list for non-resource rules
            self.api_groups = []
            # Ensure resources is empty list for non-resource rules
            self.resources = []
        
        return self


class RoleSpec(BaseModel):
    """Role specification."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., description="Role name")
    namespace: str = Field(..., description="Namespace")
    rules: List[PolicyRule] = Field(..., description="Policy rules")
    labels: Dict[str, str] = Field(
        default_factory=dict,
        description="Role labels"
    )
    annotations: Optional[Dict[str, str]] = Field(
        None,
        description="Role annotations"
    )


class RoleRef(BaseModel):
    """Role reference for RoleBinding."""
    model_config = ConfigDict(populate_by_name=True)
    
    api_group: str = Field(..., alias="apiGroup", description="API group")
    kind: str = Field(..., description="Kind (Role or ClusterRole)")
    name: str = Field(..., description="Role name")


class Subject(BaseModel):
    """Subject for RoleBinding."""
    model_config = ConfigDict(populate_by_name=True)
    
    kind: str = Field(..., description="Kind (User, Group, ServiceAccount)")
    name: str = Field(..., description="Subject name")
    namespace: Optional[str] = Field(None, description="Namespace (for ServiceAccount)")


class RoleBindingSpec(BaseModel):
    """RoleBinding specification."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., description="RoleBinding name")
    namespace: str = Field(..., description="Namespace")
    role_ref: RoleRef = Field(..., alias="roleRef", description="Role reference")
    subjects: List[Subject] = Field(..., description="Subjects")
    labels: Dict[str, str] = Field(
        default_factory=dict,
        description="RoleBinding labels"
    )
    annotations: Optional[Dict[str, str]] = Field(
        None,
        description="RoleBinding annotations"
    )

