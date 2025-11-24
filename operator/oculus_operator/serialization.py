"""
Serialization utilities for CRD resources using Pydantic.
"""

from typing import Dict, Any, TypeVar, Type
from pydantic import BaseModel

T = TypeVar('T', bound=BaseModel)


def from_crd_dict(model_class: Type[T], data: Dict[str, Any]) -> T:
    """
    Deserialize a Kubernetes CRD dictionary (camelCase) to a Pydantic model.

    Args:
        model_class: The Pydantic model class to instantiate
        data: Dictionary with camelCase keys from Kubernetes CRD

    Returns:
        Instance of the Pydantic model

    Raises:
        ValidationError: If the data doesn't match the model schema
    """
    return model_class.model_validate(data)


def to_crd_dict(model: BaseModel, exclude_none: bool = True) -> Dict[str, Any]:
    """
    Serialize a Pydantic model to a Kubernetes CRD dictionary (camelCase).

    Args:
        model: The Pydantic model instance
        exclude_none: Whether to exclude None values from the output

    Returns:
        Dictionary with camelCase keys suitable for Kubernetes CRD
    """
    return model.model_dump(by_alias=True, exclude_none=exclude_none)
