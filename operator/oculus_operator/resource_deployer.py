"""
Resource deployer for Oculus platform components.
Deploys ConfigMaps, Deployments, StatefulSets, and Services dynamically.
"""

import logging
import yaml
from typing import Dict, Any, Optional
from kubernetes import client
from kubernetes.client.rest import ApiException


logger = logging.getLogger(__name__)


class ResourceDeployer:
    """Deploys Kubernetes resources for Oculus components."""
    
    def __init__(self, core_v1, apps_v1):
        """Initialize with Kubernetes API clients."""
        self.core_v1 = core_v1
        self.apps_v1 = apps_v1
    
    def deploy_configmap(
        self,
        namespace: str,
        name: str,
        data: Dict[str, str],
        labels: Optional[Dict[str, str]] = None
    ) -> bool:
        """Deploy or update a ConfigMap."""
        try:
            # Try to read existing ConfigMap
            existing = self.core_v1.read_namespaced_config_map(
                name=name,
                namespace=namespace
            )
            # Update if exists
            existing.data = data
            if labels:
                existing.metadata.labels = labels
            self.core_v1.patch_namespaced_config_map(
                name=name,
                namespace=namespace,
                body=existing
            )
            logger.info(f"Updated ConfigMap {name} in namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                # Create if doesn't exist
                configmap = client.V1ConfigMap(
                    metadata=client.V1ObjectMeta(
                        name=name,
                        namespace=namespace,
                        labels=labels or {}
                    ),
                    data=data
                )
                self.core_v1.create_namespaced_config_map(
                    namespace=namespace,
                    body=configmap
                )
                logger.info(f"Created ConfigMap {name} in namespace {namespace}")
                return True
            else:
                logger.error(f"Error deploying ConfigMap {name}: {e}")
                return False
    
    def deploy_service(
        self,
        namespace: str,
        name: str,
        selector: Dict[str, str],
        ports: list,
        labels: Optional[Dict[str, str]] = None,
        service_type: str = "ClusterIP"
    ) -> bool:
        """Deploy or update a Service."""
        try:
            # Try to read existing Service
            existing = self.core_v1.read_namespaced_service(
                name=name,
                namespace=namespace
            )
            # Update if exists
            existing.spec.selector = selector
            existing.spec.ports = ports
            existing.spec.type = service_type
            if labels:
                existing.metadata.labels = labels
            self.core_v1.patch_namespaced_service(
                name=name,
                namespace=namespace,
                body=existing
            )
            logger.info(f"Updated Service {name} in namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                # Create if doesn't exist
                service = client.V1Service(
                    metadata=client.V1ObjectMeta(
                        name=name,
                        namespace=namespace,
                        labels=labels or {}
                    ),
                    spec=client.V1ServiceSpec(
                        selector=selector,
                        ports=ports,
                        type=service_type
                    )
                )
                self.core_v1.create_namespaced_service(
                    namespace=namespace,
                    body=service
                )
                logger.info(f"Created Service {name} in namespace {namespace}")
                return True
            else:
                logger.error(f"Error deploying Service {name}: {e}")
                return False
    
    def deploy_deployment(
        self,
        namespace: str,
        name: str,
        spec: Dict[str, Any]
    ) -> bool:
        """Deploy or update a Deployment from a spec dictionary."""
        try:
            # Convert dict to V1Deployment - create manually from spec dict
            # Convert camelCase keys to snake_case for Kubernetes client
            spec_dict = spec.get("spec", {})
            # Handle matchLabels -> match_labels conversion
            if "selector" in spec_dict and "matchLabels" in spec_dict["selector"]:
                spec_dict["selector"]["match_labels"] = spec_dict["selector"].pop("matchLabels")
            
            deployment = client.V1Deployment(
                api_version=spec.get("apiVersion", "apps/v1"),
                kind=spec.get("kind", "Deployment"),
                metadata=client.V1ObjectMeta(
                    name=name,
                    namespace=namespace,
                    labels=spec.get("metadata", {}).get("labels"),
                    annotations=spec.get("metadata", {}).get("annotations"),
                ),
                spec=client.V1DeploymentSpec(**spec_dict)
            )
            
            # Try to read existing
            try:
                existing = self.apps_v1.read_namespaced_deployment(
                    name=name,
                    namespace=namespace
                )
                # Update
                self.apps_v1.patch_namespaced_deployment(
                    name=name,
                    namespace=namespace,
                    body=deployment
                )
                logger.info(f"Updated Deployment {name} in namespace {namespace}")
            except ApiException as e:
                if e.status == 404:
                    # Create
                    self.apps_v1.create_namespaced_deployment(
                        namespace=namespace,
                        body=deployment
                    )
                    logger.info(f"Created Deployment {name} in namespace {namespace}")
                else:
                    raise
            return True
        except Exception as e:
            logger.error(f"Error deploying Deployment {name}: {e}")
            return False
    
    def deploy_statefulset(
        self,
        namespace: str,
        name: str,
        spec: Dict[str, Any]
    ) -> bool:
        """Deploy or update a StatefulSet from a spec dictionary."""
        try:
            # Convert dict to V1StatefulSet - create manually from spec dict
            # Convert camelCase keys to snake_case for Kubernetes client
            spec_dict = spec.get("spec", {})
            # Handle serviceName -> service_name conversion
            if "serviceName" in spec_dict:
                spec_dict["service_name"] = spec_dict.pop("serviceName")
            # Handle matchLabels -> match_labels conversion
            if "selector" in spec_dict and "matchLabels" in spec_dict["selector"]:
                spec_dict["selector"]["match_labels"] = spec_dict["selector"].pop("matchLabels")
            
            statefulset = client.V1StatefulSet(
                api_version=spec.get("apiVersion", "apps/v1"),
                kind=spec.get("kind", "StatefulSet"),
                metadata=client.V1ObjectMeta(
                    name=name,
                    namespace=namespace,
                    labels=spec.get("metadata", {}).get("labels"),
                    annotations=spec.get("metadata", {}).get("annotations"),
                ),
                spec=client.V1StatefulSetSpec(**spec_dict)
            )
            
            # Try to read existing
            try:
                existing = self.apps_v1.read_namespaced_stateful_set(
                    name=name,
                    namespace=namespace
                )
                # Update
                self.apps_v1.patch_namespaced_stateful_set(
                    name=name,
                    namespace=namespace,
                    body=statefulset
                )
                logger.info(f"Updated StatefulSet {name} in namespace {namespace}")
            except ApiException as e:
                if e.status == 404:
                    # Create
                    self.apps_v1.create_namespaced_stateful_set(
                        namespace=namespace,
                        body=statefulset
                    )
                    logger.info(f"Created StatefulSet {name} in namespace {namespace}")
                else:
                    raise
            return True
        except Exception as e:
            logger.error(f"Error deploying StatefulSet {name}: {e}")
            return False
    
    def apply_manifest_with_namespace(
        self,
        manifest_content: str,
        namespace: str
    ) -> bool:
        """Apply a Kubernetes manifest YAML with namespace override."""
        try:
            # Parse YAML
            resources = yaml.safe_load_all(manifest_content)
            
            for resource in resources:
                if not resource:
                    continue
                
                kind = resource.get('kind')
                metadata = resource.get('metadata', {})
                name = metadata.get('name')
                
                # Override namespace
                metadata['namespace'] = namespace
                
                # Update service references in ConfigMaps if needed
                if kind == 'ConfigMap':
                    data = resource.get('data', {})
                    for key, value in data.items():
                        if isinstance(value, str):
                            # Replace hardcoded namespace references in config
                            value = value.replace(
                                '.oculus.svc.cluster.local',
                                f'.{namespace}.svc.cluster.local'
                            )
                            data[key] = value
                
                # Apply based on kind
                if kind == 'ConfigMap':
                    self.deploy_configmap(
                        namespace=namespace,
                        name=name,
                        data=resource.get('data', {}),
                        labels=metadata.get('labels')
                    )
                elif kind == 'Service':
                    spec = resource.get('spec', {})
                    self.deploy_service(
                        namespace=namespace,
                        name=name,
                        selector=spec.get('selector', {}),
                        ports=spec.get('ports', []),
                        labels=metadata.get('labels'),
                        service_type=spec.get('type', 'ClusterIP')
                    )
                elif kind == 'Deployment':
                    self.deploy_deployment(
                        namespace=namespace,
                        name=name,
                        spec=resource
                    )
                elif kind == 'StatefulSet':
                    self.deploy_statefulset(
                        namespace=namespace,
                        name=name,
                        spec=resource
                    )
                else:
                    logger.warning(f"Unsupported resource kind: {kind}")
            
            return True
        except Exception as e:
            logger.error(f"Error applying manifest: {e}", exc_info=True)
            return False

