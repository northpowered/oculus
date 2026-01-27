"""
Resource updater for setting image versions and resources in Kubernetes resources.
"""

import logging
from kubernetes import client
from kubernetes.client.rest import ApiException

from oculus_operator.models import OculusSpec, ResourceConfig
from oculus_operator.image_manager import ImageManager

logger = logging.getLogger(__name__)


class ResourceUpdater:
    """Updates Kubernetes resources with image versions from CRD."""
    
    def __init__(self, core_v1, apps_v1):
        """Initialize with Kubernetes API clients."""
        self.core_v1 = core_v1
        self.apps_v1 = apps_v1
    
    def update_deployment_images(
        self, namespace: str, spec: OculusSpec
    ) -> bool:
        """Update image versions and resources in all Deployments."""
        images = ImageManager.get_all_images(spec)
        
        # Map component names to deployment names
        deployments = {
            'mimir': [
                'mimir-distributor',
                'mimir-querier',
                'mimir-query-frontend'
            ],
            'loki': [
                'loki-distributor',
                'loki-querier',
                'loki-query-frontend'
            ],
            'tempo': [
                'tempo-distributor',
                'tempo-querier'
            ],
            'grafana': ['grafana'],
            'consul': [],  # Consul uses StatefulSet
            'minio': []  # MinIO uses StatefulSet
        }
        
        for component, image in images.items():
            if component not in deployments:
                continue
            
            component_config = self._get_component_config(component, spec)
            
            for deployment_name in deployments[component]:
                try:
                    deployment = self.apps_v1.read_namespaced_deployment(
                        name=deployment_name,
                        namespace=namespace
                    )
                    
                    # Update container image
                    if deployment.spec.template.spec.containers:
                        container = deployment.spec.template.spec.containers[0]
                        container.image = image
                        
                        # Update resources
                        if component_config and component_config.resources:
                            container.resources = self._build_resource_requirements(
                                component_config.resources
                            )
                        
                        self.apps_v1.patch_namespaced_deployment(
                            name=deployment_name,
                            namespace=namespace,
                            body=deployment
                        )
                        logger.info(
                            f"Updated Deployment {deployment_name} "
                            f"image to {image}"
                        )
                except ApiException as e:
                    if e.status != 404:
                        logger.warning(
                            f"Error updating Deployment {deployment_name}: {e}"
                        )
        
        return True
    
    def update_statefulset_images(
        self, namespace: str, spec: OculusSpec
    ) -> bool:
        """Update image versions and resources in all StatefulSets."""
        images = ImageManager.get_all_images(spec)
        
        # Map component names to statefulset names
        statefulsets = {
            'mimir': [
                'mimir-ingester',
                'mimir-store-gateway',
                'mimir-compactor'
            ],
            'loki': [
                'loki-ingester',
                'loki-compactor'
            ],
            'tempo': [
                'tempo-ingester',
                'tempo-compactor'
            ],
            'consul': ['consul'],
            'minio': ['minio']
        }
        
        for component, image in images.items():
            if component not in statefulsets:
                continue
            
            component_config = self._get_component_config(component, spec)
            
            for statefulset_name in statefulsets[component]:
                try:
                    statefulset = (
                        self.apps_v1.read_namespaced_stateful_set(
                            name=statefulset_name,
                            namespace=namespace
                        )
                    )
                    
                    # Update container image and resources
                    if statefulset.spec.template.spec.containers:
                        container = statefulset.spec.template.spec.containers[0]
                        container.image = image
                        
                        # Update resources
                        if component_config and component_config.resources:
                            container.resources = self._build_resource_requirements(
                                component_config.resources
                            )
                        
                        self.apps_v1.patch_namespaced_stateful_set(
                            name=statefulset_name,
                            namespace=namespace,
                            body=statefulset
                        )
                        logger.info(
                            f"Updated StatefulSet {statefulset_name} "
                            f"image to {image}"
                        )
                except ApiException as e:
                    if e.status != 404:
                        logger.warning(
                            f"Error updating StatefulSet {statefulset_name}: {e}"
                        )
        
        return True
    
    def _build_resource_requirements(
        self, resource_config: ResourceConfig
    ) -> client.V1ResourceRequirements:
        """Build Kubernetes ResourceRequirements from config."""
        requests = {}
        limits = {}
        
        if resource_config.requests:
            if resource_config.requests.cpu:
                requests['cpu'] = resource_config.requests.cpu
            if resource_config.requests.memory:
                requests['memory'] = resource_config.requests.memory
        
        if resource_config.limits:
            if resource_config.limits.cpu:
                limits['cpu'] = resource_config.limits.cpu
            if resource_config.limits.memory:
                limits['memory'] = resource_config.limits.memory
        
        return client.V1ResourceRequirements(
            requests=requests if requests else None,
            limits=limits if limits else None
        )
    
    def _get_component_config(self, component: str, spec: OculusSpec):
        """Get component config from spec."""
        if component == 'mimir':
            return spec.mimir
        elif component == 'loki':
            return spec.loki
        elif component == 'tempo':
            return spec.tempo
        elif component == 'grafana':
            return spec.grafana
        elif component == 'consul':
            # Consul doesn't have a direct config, use minio as fallback or return None
            return spec.minio if spec.minio else None
        elif component == 'minio':
            return spec.minio
        return None
    
    def update_all_resources(self, namespace: str, spec: OculusSpec) -> bool:
        """Update all resources with image versions from CRD."""
        self.update_deployment_images(namespace, spec)
        self.update_statefulset_images(namespace, spec)
        return True

