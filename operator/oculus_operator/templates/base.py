"""
Base template class for configuration templates.
"""

import logging
from abc import ABC, abstractmethod
from oculus_operator.models import OculusSpec

logger = logging.getLogger(__name__)


class ConfigTemplate(ABC):
    """Abstract base class for configuration templates."""

    def __init__(self):
        """Initialize the template."""
        self.logger = logging.getLogger(self.__class__.__name__)

    @abstractmethod
    def render(self, namespace: str, spec: OculusSpec) -> str:
        """
        Render configuration template.

        Args:
            namespace: Kubernetes namespace
            spec: OculusSpec with platform configuration

        Returns:
            Rendered configuration as string (YAML or JSON)
        """
        pass

    def get_consul_host(self, namespace: str) -> str:
        """
        Get Consul host for the namespace.

        Args:
            namespace: Kubernetes namespace

        Returns:
            Consul host string
        """
        return f"consul.{namespace}.svc.cluster.local:8500"

    def get_s3_endpoint(self, spec: OculusSpec) -> str:
        """
        Get S3 endpoint from spec.

        Args:
            spec: OculusSpec

        Returns:
            S3 endpoint string
        """
        if spec.storage.s3:
            return spec.storage.s3.endpoint
        return ""

    def get_s3_region(self, spec: OculusSpec) -> str:
        """
        Get S3 region from spec.

        Args:
            spec: OculusSpec

        Returns:
            S3 region string
        """
        if spec.storage.s3:
            return spec.storage.s3.region
        return "us-east-1"

    def get_s3_force_path_style(self, spec: OculusSpec) -> bool:
        """
        Get S3 force path style setting from spec.

        Args:
            spec: OculusSpec

        Returns:
            Force path style boolean
        """
        if spec.storage.s3:
            return spec.storage.s3.force_path_style
        return False

    def get_component_bucket(
        self, spec: OculusSpec, component: str, default_bucket: str
    ) -> str:
        """
        Get component-specific bucket name.

        Args:
            spec: OculusSpec
            component: Component name (mimir, loki, tempo)
            default_bucket: Default bucket name

        Returns:
            Bucket name (component-specific override or default)
        """
        if spec.storage.s3 and spec.storage.s3.components:
            component_config = spec.storage.s3.components.get(component)
            if component_config and component_config.bucket:
                return component_config.bucket
        return default_bucket

    def get_multitenancy_enabled(self, spec: OculusSpec) -> bool:
        """
        Get multitenancy enabled setting.

        Args:
            spec: OculusSpec

        Returns:
            Multitenancy enabled boolean
        """
        return spec.multitenancy.enabled

    def get_tenant_header(self, spec: OculusSpec) -> str:
        """
        Get tenant header name.

        Args:
            spec: OculusSpec

        Returns:
            Tenant header name
        """
        return spec.multitenancy.tenant_header

    def get_default_tenant(self, spec: OculusSpec) -> str:
        """
        Get default tenant ID.

        Args:
            spec: OculusSpec

        Returns:
            Default tenant ID
        """
        return spec.multitenancy.default_tenant

    def get_auth_enabled(self, spec: OculusSpec) -> bool:
        """
        Get auth enabled setting.

        Args:
            spec: OculusSpec

        Returns:
            Auth enabled boolean
        """
        return spec.multitenancy.auth_enabled

    def substitute_namespace(self, template: str, namespace: str) -> str:
        """
        Substitute ${NAMESPACE} placeholder in template.

        Args:
            template: Template string
            namespace: Kubernetes namespace

        Returns:
            Template with namespace substituted
        """
        return template.replace("${NAMESPACE}", namespace)

