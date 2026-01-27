"""
Generator for Kubernetes ConfigMaps.
"""

import logging
from kubernetes import client

from oculus_operator.generators.base import BaseGenerator
from oculus_operator.k8s_models.configmap import ConfigMapSpec

logger = logging.getLogger(__name__)


class ConfigMapGenerator(BaseGenerator):
    """Generates V1ConfigMap from ConfigMapSpec."""

    def generate(self, spec: ConfigMapSpec) -> client.V1ConfigMap:
        """
        Generate V1ConfigMap from ConfigMapSpec.

        Args:
            spec: ConfigMapSpec Pydantic model

        Returns:
            V1ConfigMap Kubernetes client object
        """
        try:
            # Create metadata
            metadata = self.create_metadata(
                name=spec.name,
                namespace=spec.namespace,
                labels=spec.labels,
                annotations=spec.annotations,
            )

            # Create configmap
            configmap = client.V1ConfigMap(
                api_version="v1",
                kind="ConfigMap",
                metadata=metadata,
                data=spec.data,
            )

            self.logger.debug(
                f"Generated ConfigMap {spec.name} for namespace {spec.namespace}"
            )
            return configmap

        except Exception as e:
            self.logger.error(
                f"Error generating ConfigMap {spec.name}: {e}", exc_info=True
            )
            raise

