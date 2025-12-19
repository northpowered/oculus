"""Base renderer class for configuration generation."""

from abc import ABC, abstractmethod
from typing import Optional
from oculus_operator.models import OculusSpec


class ConfigRenderer(ABC):
    """Base class for configuration renderers.

    Renderers generate component-specific configuration YAML/INI
    from the OculusSpec CRD specification.
    """

    def __init__(self, namespace: str, spec: OculusSpec):
        """
        Initialize renderer.

        Args:
            namespace: Kubernetes namespace
            spec: OculusSpec with platform configuration
        """
        self.namespace = namespace
        self.spec = spec

    @abstractmethod
    def render(self, component: str) -> str:
        """
        Render configuration for a specific component.

        Args:
            component: Component/microservice name (e.g., 'distributor', 'ingester')

        Returns:
            Configuration as YAML or INI string
        """
        pass

    # Helper methods for extracting values from spec

    def get_s3_endpoint(self) -> str:
        """Get S3 endpoint from spec."""
        if self.spec.storage and self.spec.storage.s3:
            return self.spec.storage.s3.endpoint
        return "${S3_ENDPOINT}"

    def get_s3_region(self) -> str:
        """Get S3 region from spec."""
        if self.spec.storage and self.spec.storage.s3:
            return self.spec.storage.s3.region
        return "${S3_REGION:-us-east-1}"

    def get_s3_force_path_style(self) -> bool:
        """Get S3 force path style setting."""
        if self.spec.storage and self.spec.storage.s3:
            return self.spec.storage.s3.force_path_style
        return False

    def get_bucket_name(self, component: str, default: str) -> str:
        """Get component-specific bucket name."""
        if (
            self.spec.storage
            and self.spec.storage.s3
            and self.spec.storage.s3.components
        ):
            comp_config = self.spec.storage.s3.components.get(component)
            if comp_config and comp_config.bucket:
                return comp_config.bucket
        return f"${{{component.upper()}_BUCKET_NAME:-{default}}}"

    def get_multitenancy_enabled(self) -> bool:
        """Get multitenancy enabled setting."""
        if self.spec.multitenancy:
            return self.spec.multitenancy.enabled
        return False

    def get_auth_enabled(self) -> bool:
        """Get auth enabled setting."""
        if self.spec.multitenancy:
            return self.spec.multitenancy.auth_enabled
        return False

    def get_default_tenant(self) -> str:
        """Get default tenant name."""
        if self.spec.multitenancy:
            return self.spec.multitenancy.default_tenant
        return "default"

    def get_consul_host(self) -> str:
        """Get Consul host for the namespace."""
        return f"consul.{self.namespace}.svc.cluster.local:8500"

    def get_component_replicas(self, component: str) -> int:
        """Get replica count for a component.
        
        Args:
            component: Component name (e.g., 'loki', 'mimir', 'tempo')
            
        Returns:
            Number of replicas configured for the component
        """
        component_map = {
            'loki': self.spec.loki,
            'mimir': self.spec.mimir,
            'tempo': self.spec.tempo,
            'grafana': self.spec.grafana,
            'gateway': self.spec.gateway,
        }
        
        config = component_map.get(component)
        if config and hasattr(config, 'replicas'):
            return config.replicas
        return 3  # Default replica count

