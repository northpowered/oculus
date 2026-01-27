"""
Base component builder class.
"""

import logging
from abc import ABC, abstractmethod
from typing import List, Any, Dict, Optional
from oculus_operator.models import OculusSpec
from oculus_operator.image_manager import ImageManager

logger = logging.getLogger(__name__)


# Role mapping for Oculus components
COMPONENT_ROLES = {
    'mimir': 'metrics',
    'loki': 'logs',
    'tempo': 'traces',
    'grafana': 'visualization',
    'gateway': 'gateway',
    'consul': 'service-mesh',
    'minio': 'storage',
    'self-monitoring': 'agent',
}


class BaseComponentBuilder(ABC):
    """Abstract base class for component builders."""
    
    # Role for this component - can be overridden by subclasses
    ROLE: str = ""

    def __init__(self, component_name: str):
        """
        Initialize the builder.

        Args:
            component_name: Name of the component (e.g., 'mimir', 'loki')
        """
        self.component_name = component_name
        self.logger = logging.getLogger(self.__class__.__name__)
        self.image_manager = ImageManager
        # Cluster name - set by component_builder before building
        self._cluster_name: Optional[str] = None
    
    @property
    def cluster_name(self) -> Optional[str]:
        """Get the cluster name."""
        return self._cluster_name
    
    @cluster_name.setter
    def cluster_name(self, value: str):
        """Set the cluster name."""
        self._cluster_name = value
    
    @property
    def role(self) -> str:
        """Get the role for this component."""
        if self.ROLE:
            return self.ROLE
        return COMPONENT_ROLES.get(self.component_name, 'unknown')

    @abstractmethod
    def build_all(self, namespace: str, spec: OculusSpec, cluster_name: Optional[str] = None) -> List[Any]:
        """
        Build all resources for this component.

        Args:
            namespace: Kubernetes namespace
            spec: OculusSpec with platform configuration
            cluster_name: Optional cluster name from OculusPlatform CRD metadata.name

        Returns:
            List of Kubernetes client API objects
        """
        pass

    def is_enabled(self, spec: OculusSpec) -> bool:
        """
        Check if component is enabled in spec.

        Args:
            spec: OculusSpec

        Returns:
            True if component is enabled
        """
        component_config = self._get_component_config(spec)
        return component_config and component_config.enabled

    def _get_component_config(self, spec: OculusSpec):
        """Get component config from spec."""
        if self.component_name == 'mimir':
            return spec.mimir
        elif self.component_name == 'loki':
            return spec.loki
        elif self.component_name == 'tempo':
            return spec.tempo
        elif self.component_name == 'grafana':
            return spec.grafana
        elif self.component_name == 'gateway':
            return spec.gateway
        elif self.component_name == 'consul':
            return spec.consul
        elif self.component_name == 'minio':
            return spec.minio
        return None

    def get_image(self, spec: OculusSpec) -> str:
        """
        Get component image from ImageManager.

        Args:
            spec: OculusSpec

        Returns:
            Full image reference
        """
        return self.image_manager.get_image(self.component_name, spec)

    def get_version(self, spec: OculusSpec) -> str:
        """
        Get component version from spec or default.

        Args:
            spec: OculusSpec

        Returns:
            Version string
        """
        return self.image_manager.get_version(self.component_name, spec)

    def get_replicas(self, spec: OculusSpec) -> int:
        """
        Get replica count for component.

        Args:
            spec: OculusSpec

        Returns:
            Number of replicas
        """
        component_config = self._get_component_config(spec)
        if component_config:
            return component_config.replicas
        return 3  # Default

    def _get_node_selector(self, spec: OculusSpec) -> Optional[Dict[str, str]]:
        """
        Get nodeSelector for this component with merge logic.
        Per-component nodeSelector overrides global nodeSelector.
        
        Args:
            spec: OculusSpec
        
        Returns:
            Merged nodeSelector dict or None if neither is set
        """
        component_config = self._get_component_config(spec)
        
        # Start with global nodeSelector if present
        node_selector = {}
        if spec.node_selector:
            node_selector.update(spec.node_selector)
        
        # Override with component-specific nodeSelector if present
        if component_config and hasattr(component_config, 'node_selector') and component_config.node_selector:
            node_selector.update(component_config.node_selector)
        
        return node_selector if node_selector else None

    def get_oculus_labels(self, microservice: Optional[str] = None) -> Dict[str, str]:
        """
        Get Oculus-specific labels for component resources.
        
        These labels enable auto-discovery by the self-monitoring agent.

        Args:
            microservice: Optional microservice name (e.g., 'distributor', 'ingester')

        Returns:
            Dictionary of Oculus-specific labels with oculus.io/ prefix
        """
        labels = {
            'oculus.io/component': self.component_name,
            'oculus.io/role': self.role,
        }
        
        # Add cluster name if set
        if self._cluster_name:
            labels['oculus.io/cluster'] = self._cluster_name
        
        # Add microservice label if provided
        if microservice:
            labels['oculus.io/microservice'] = microservice
        
        return labels

    def get_base_labels(self, microservice: Optional[str] = None) -> Dict[str, str]:
        """
        Get base labels for component resources.
        
        Includes both standard Kubernetes labels and Oculus-specific labels
        for auto-discovery by the self-monitoring agent.

        Args:
            microservice: Optional microservice name (e.g., 'distributor', 'ingester')

        Returns:
            Dictionary of labels
        """
        # Standard Kubernetes labels
        labels = {
            'app': self.component_name,
            'component': self.component_name,
            'app.kubernetes.io/name': self.component_name,
            'app.kubernetes.io/component': microservice if microservice else self.component_name,
            'app.kubernetes.io/part-of': 'oculus',
            'app.kubernetes.io/managed-by': 'oculus-operator',
        }
        
        if microservice:
            labels['microservice'] = microservice
        
        # Add Oculus-specific labels for auto-discovery
        labels.update(self.get_oculus_labels(microservice))
        
        return labels

    def get_selector_labels(self, microservice: Optional[str] = None) -> Dict[str, str]:
        """
        Get selector labels for services.
        
        Uses minimal labels to ensure stable selection across updates.

        Args:
            microservice: Optional microservice name

        Returns:
            Dictionary of selector labels
        """
        labels = {
            'app': self.component_name,
        }
        if microservice:
            labels['microservice'] = microservice
        return labels

