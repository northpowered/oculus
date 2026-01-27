"""
Generator for Kubernetes StatefulSets.
"""

import logging
from kubernetes import client

from oculus_operator.generators.base import BaseGenerator
from oculus_operator.generators.deployment_generator import DeploymentGenerator
from oculus_operator.k8s_models.statefulset import StatefulSetSpec, VolumeClaimTemplate

logger = logging.getLogger(__name__)


class StatefulSetGenerator(BaseGenerator):
    """Generates V1StatefulSet from StatefulSetSpec."""

    def __init__(self):
        """Initialize StatefulSet generator."""
        super().__init__()
        # Reuse deployment generator for pod template conversion
        self._deployment_gen = DeploymentGenerator()

    def generate(self, spec: StatefulSetSpec) -> client.V1StatefulSet:
        """
        Generate V1StatefulSet from StatefulSetSpec.

        Args:
            spec: StatefulSetSpec Pydantic model

        Returns:
            V1StatefulSet Kubernetes client object
        """
        try:
            # Create metadata
            metadata = self.create_metadata(
                name=spec.name,
                namespace=spec.namespace,
                labels=spec.labels,
                annotations=spec.annotations,
            )

            # Create pod template (reuse deployment generator logic)
            pod_template = self._deployment_gen._create_pod_template_spec(spec.template)

            # Create selector
            selector = client.V1LabelSelector(match_labels=spec.selector)

            # Create volume claim templates
            volume_claim_templates = None
            if spec.volume_claim_templates:
                volume_claim_templates = [
                    self._create_volume_claim_template(vct)
                    for vct in spec.volume_claim_templates
                ]

            # Create statefulset spec
            statefulset_spec = client.V1StatefulSetSpec(
                service_name=spec.service_name,
                replicas=spec.replicas,
                selector=selector,
                template=pod_template,
                volume_claim_templates=volume_claim_templates,
                pod_management_policy=spec.pod_management_policy,
            )

            # Create statefulset
            statefulset = client.V1StatefulSet(
                api_version="apps/v1",
                kind="StatefulSet",
                metadata=metadata,
                spec=statefulset_spec,
            )

            self.logger.debug(
                f"Generated StatefulSet {spec.name} for namespace {spec.namespace}"
            )
            return statefulset

        except Exception as e:
            self.logger.error(
                f"Error generating StatefulSet {spec.name}: {e}", exc_info=True
            )
            raise

    def _create_volume_claim_template(
        self, vct: VolumeClaimTemplate
    ) -> client.V1PersistentVolumeClaim:
        """Create V1PersistentVolumeClaim from VolumeClaimTemplate."""
        # Create metadata
        metadata = client.V1ObjectMeta(name=vct.name)

        # Create storage resource requirements
        resources = client.V1ResourceRequirements(
            requests=vct.resources.requests
        )

        # Create persistent volume claim spec
        pvc_spec = client.V1PersistentVolumeClaimSpec(
            access_modes=vct.access_modes,
            resources=resources,
            storage_class_name=vct.storage_class,
        )

        return client.V1PersistentVolumeClaim(
            metadata=metadata,
            spec=pvc_spec,
        )

