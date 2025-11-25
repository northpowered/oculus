"""
Serialization utilities for converting between CRD and Pydantic models.

This module provides utilities for converting Kubernetes CRD YAML/dict format
(camelCase keys) to/from Pydantic model instances (snake_case keys).
"""

from typing import Any, Dict, Type, TypeVar
from pydantic import BaseModel


T = TypeVar("T", bound=BaseModel)


def from_crd_dict(model_class: Type[T], data: Dict[str, Any]) -> T:
    """
    Parse a CRD dictionary (camelCase) into a Pydantic model instance.

    Args:
        model_class: The Pydantic model class to instantiate
        data: Dictionary from Kubernetes CRD (camelCase keys)

    Returns:
        Instance of model_class

    Example:
        >>> data = {
        ...     "tenantHeader": "X-Scope-OrgID",
        ...     "defaultTenant": "default"
        ... }
        >>> config = from_crd_dict(MultitenancyConfig, data)
        >>> config.tenant_header
        'X-Scope-OrgID'
    """
    return model_class.model_validate(data)


def to_crd_dict(model: BaseModel, exclude_none: bool = True) -> Dict[str, Any]:
    """
    Serialize a Pydantic model to CRD dictionary format (camelCase).

    Args:
        model: Pydantic model instance to serialize
        exclude_none: Whether to exclude None values from output

    Returns:
        Dictionary in Kubernetes CRD format (camelCase keys)

    Example:
        >>> config = MultitenancyConfig(tenant_header="X-Scope-OrgID")
        >>> to_crd_dict(config)
        {'enabled': True, 'tenantHeader': 'X-Scope-OrgID', ...}
    """
    return model.model_dump(by_alias=True, exclude_none=exclude_none)
