"""
Pydantic models for Kubernetes RBAC resources.
"""

from typing import Optional, List, Dict
from pydantic import BaseModel, Field, ConfigDict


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
    """Policy rule for RBAC."""
    model_config = ConfigDict(populate_by_name=True)
    
    api_groups: List[str] = Field(
        ...,
        alias="apiGroups",
        description="API groups (empty string for core API)"
    )
    resources: List[str] = Field(..., description="Resource names")
    verbs: List[str] = Field(..., description="Verbs (get, list, watch, create, update, patch, delete)")
    resource_names: Optional[List[str]] = Field(
        None,
        alias="resourceNames",
        description="Specific resource names"
    )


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

