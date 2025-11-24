"""
Generator for Kubernetes Services.
"""

import logging
from kubernetes import client

from oculus_operator.generators.base import BaseGenerator
from oculus_operator.k8s_models.service import ServiceSpec, ServicePort

logger = logging.getLogger(__name__)


class ServiceGenerator(BaseGenerator):
    """Generates V1Service from ServiceSpec."""

    def generate(self, spec: ServiceSpec) -> client.V1Service:
        """
        Generate V1Service from ServiceSpec.

        Args:
            spec: ServiceSpec Pydantic model

        Returns:
            V1Service Kubernetes client object
        """
        try:
            # Create metadata
            metadata = self.create_metadata(
                name=spec.name,
                namespace=spec.namespace,
                labels=spec.labels,
                annotations=spec.annotations,
            )

            # Create service ports
            ports = [self._create_service_port(port) for port in spec.ports]

            # Create service spec
            service_spec = client.V1ServiceSpec(
                selector=spec.selector,
                ports=ports,
                type=spec.type,
                cluster_ip=spec.cluster_ip,
            )

            # Create service
            service = client.V1Service(
                api_version="v1",
                kind="Service",
                metadata=metadata,
                spec=service_spec,
            )

            self.logger.debug(f"Generated Service {spec.name} for namespace {spec.namespace}")
            return service

        except Exception as e:
            self.logger.error(f"Error generating Service {spec.name}: {e}", exc_info=True)
            raise

    def _create_service_port(self, port: ServicePort) -> client.V1ServicePort:
        """Create V1ServicePort from ServicePort."""
        # Handle target_port (can be int or str)
        target_port = port.target_port
        if isinstance(target_port, str):
            # Port name
            return client.V1ServicePort(
                name=port.name,
                port=port.port,
                target_port=target_port,
                protocol=port.protocol,
            )
        else:
            # Port number
            return client.V1ServicePort(
                name=port.name,
                port=port.port,
                target_port=target_port,
                protocol=port.protocol,
            )

