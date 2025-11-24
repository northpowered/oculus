"""
Base generator class for Kubernetes resource generators.
"""

import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from pydantic import BaseModel
from kubernetes.client import V1ObjectMeta

logger = logging.getLogger(__name__)


class BaseGenerator(ABC):
    """Abstract base class for all Kubernetes resource generators."""

    def __init__(self):
        """Initialize the generator."""
        self.logger = logging.getLogger(self.__class__.__name__)

    @abstractmethod
    def generate(self, spec: BaseModel) -> Any:
        """
        Generate a Kubernetes client API object from a Pydantic model.

        Args:
            spec: Pydantic model specification

        Returns:
            Kubernetes client API object (e.g., V1Deployment, V1Service)
        """
        pass

    def create_metadata(
        self,
        name: str,
        namespace: str,
        labels: Optional[Dict[str, str]] = None,
        annotations: Optional[Dict[str, str]] = None,
    ) -> V1ObjectMeta:
        """
        Create V1ObjectMeta for a Kubernetes resource.

        Args:
            name: Resource name
            namespace: Resource namespace
            labels: Resource labels
            annotations: Resource annotations

        Returns:
            V1ObjectMeta object
        """
        return V1ObjectMeta(
            name=name,
            namespace=namespace,
            labels=labels or {},
            annotations=annotations or {},
        )

    def merge_labels(
        self,
        base_labels: Dict[str, str],
        additional_labels: Optional[Dict[str, str]] = None,
    ) -> Dict[str, str]:
        """
        Merge label dictionaries.

        Args:
            base_labels: Base labels
            additional_labels: Additional labels to merge

        Returns:
            Merged labels dictionary
        """
        merged = base_labels.copy()
        if additional_labels:
            merged.update(additional_labels)
        return merged

