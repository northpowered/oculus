"""
Handler for Oculus platform deployment.
"""

import logging
from kubernetes import client, config
from kubernetes.client.rest import ApiException

from oculus_operator.models import OculusSpec, OculusStatus
from oculus_operator.resource_deployer import ResourceDeployer
from oculus_operator.resource_applier import ResourceApplier

logger = logging.getLogger(__name__)


class OculusDeploymentManager:
    """Manages Oculus platform deployment."""
    
    def __init__(self):
        """Initialize Kubernetes client."""
        try:
            config.load_incluster_config()
        except Exception:
            try:
                config.load_kube_config()
            except Exception:
                raise RuntimeError("Could not load Kubernetes configuration")
        
        self.core_v1 = client.CoreV1Api()
        self.apps_v1 = client.AppsV1Api()
        self.rbac_v1 = client.RbacAuthorizationV1Api()
        self.networking_v1 = client.NetworkingV1Api()
        self.autoscaling_v1 = client.AutoscalingV2Api()
        self.resource_deployer = ResourceDeployer(self.core_v1, self.apps_v1)
        from oculus_operator.resource_updater import ResourceUpdater
        self.resource_updater = ResourceUpdater(self.core_v1, self.apps_v1)
        from oculus_operator.hpa_manager import HPAManager
        self.hpa_manager = HPAManager(self.autoscaling_v1)
        self.resource_applier = ResourceApplier(
            self.core_v1,
            self.apps_v1,
            self.rbac_v1,
            self.networking_v1
        )
        # Initialize ComponentBuilder lazily (only when needed)
        self._component_builder = None
    
    def deploy_namespace(self, namespace: str) -> bool:
        """Create namespace if it doesn't exist."""
        try:
            self.core_v1.read_namespace(name=namespace)
            logger.info(f"Namespace {namespace} already exists")
            return True
        except ApiException as e:
            if e.status == 404:
                namespace_body = client.V1Namespace(
                    metadata=client.V1ObjectMeta(name=namespace)
                )
                self.core_v1.create_namespace(body=namespace_body)
                logger.info(f"Created namespace {namespace}")
                return True
            else:
                logger.error(f"Error checking namespace: {e}")
                return False
    
    def deploy_secrets(self, namespace: str, spec: OculusSpec) -> bool:
        """Deploy S3 secrets for components."""
        if not spec.storage.s3:
            logger.warning("No S3 configuration provided")
            return False
        
        s3_config = spec.storage.s3
        
        # Create secrets for each component with component-specific bucket configuration
        components = ['mimir', 'loki', 'tempo']
        for component in components:
            secret_name = f"{component}-secret"
            
            # Get component-specific S3 configuration
            component_config = None
            if s3_config.components and component in s3_config.components:
                component_config = s3_config.components[component]
            
            # Determine endpoint, region, and force_path_style
            # (component overrides global)
            if component_config and component_config.endpoint:
                endpoint = component_config.endpoint
            else:
                endpoint = s3_config.endpoint

            if component_config and component_config.region:
                region = component_config.region
            else:
                region = s3_config.region

            if (component_config and
                    component_config.force_path_style is not None):
                force_path_style = component_config.force_path_style
            else:
                force_path_style = s3_config.force_path_style
            
            # Determine bucket name
            if component_config:
                bucket_name = component_config.bucket
            else:
                bucket_name = f"{component}-data"
            
            # Map component names to bucket environment variable names
            bucket_env_map = {
                'mimir': 'MIMIR_BUCKET_NAME',
                'loki': 'LOKI_BUCKET_NAME',
                'tempo': 'TEMPO_BUCKET_NAME'
            }
            bucket_env_name = bucket_env_map.get(
                component, f"{component.upper()}_BUCKET_NAME"
            )
            
            try:
                # Check if secret exists
                self.core_v1.read_namespaced_secret(
                    name=secret_name,
                    namespace=namespace
                )
                logger.info(f"Secret {secret_name} already exists")
            except ApiException as e:
                if e.status == 404:
                    secret_data = {
                        "S3_ACCESS_KEY_ID": s3_config.access_key_id or "",
                        "S3_SECRET_ACCESS_KEY": s3_config.secret_access_key or "",
                        "S3_ENDPOINT": endpoint,
                        "S3_REGION": region,
                        "S3_FORCE_PATH_STYLE": str(force_path_style).lower(),
                        bucket_env_name: bucket_name
                    }
                    
                    secret = client.V1Secret(
                        metadata=client.V1ObjectMeta(
                            name=secret_name,
                            namespace=namespace
                        ),
                        type="Opaque",
                        string_data=secret_data
                    )
                    
                    self.core_v1.create_namespaced_secret(
                        namespace=namespace,
                        body=secret
                    )
                    logger.info(
                        f"Created secret {secret_name} "
                        f"with bucket {bucket_name}"
                    )
                else:
                    logger.error(
                        f"Error creating secret {secret_name}: {e}"
                    )
                    return False
        
        return True
    
    def deploy_configmaps(self, namespace: str, spec: OculusSpec) -> bool:
        """Deploy ConfigMaps for all enabled components with namespace-aware updates."""
        consul_host = f"consul.{namespace}.svc.cluster.local:8500"
        
        # Update Consul ConfigMap first
        self._update_configmap_namespace_references(
            namespace, 'consul-config', consul_host
        )
        
        # Deploy ConfigMaps for each enabled component
        # This updates Consul host references to use the namespace from CRD
        
        components_configmaps = {
            'mimir': [
                'mimir-distributor-config',
                'mimir-ingester-config',
                'mimir-querier-config',
                'mimir-query-frontend-config',
                'mimir-store-gateway-config',
                'mimir-compactor-config'
            ],
            'loki': [
                'loki-distributor-config',
                'loki-ingester-config',
                'loki-querier-config',
                'loki-query-frontend-config',
                'loki-compactor-config'
            ],
            'tempo': [
                'tempo-distributor-config',
                'tempo-ingester-config',
                'tempo-querier-config',
                'tempo-compactor-config'
            ]
        }
        
        for component, configmap_names in components_configmaps.items():
            if not self._is_component_enabled(spec, component):
                continue
            
            for configmap_name in configmap_names:
                self._update_configmap_namespace_references(
                    namespace, configmap_name, consul_host
                )
        
        return True
    
    def _update_configmap_namespace_references(
        self, namespace: str, configmap_name: str, consul_host: str
    ) -> None:
        """Update namespace references in a ConfigMap."""
        try:
            existing = self.core_v1.read_namespaced_config_map(
                name=configmap_name,
                namespace=namespace
            )
            # Update Consul host reference in config data
            updated_data = {}
            for key, value in existing.data.items():
                if isinstance(value, str):
                    # Replace namespace placeholders and hardcoded references
                    updated_value = value.replace(
                        'consul.${NAMESPACE}.svc.cluster.local',
                        consul_host.split(':')[0]
                    )
                    updated_value = updated_value.replace(
                        'consul.oculus.svc.cluster.local',
                        consul_host.split(':')[0]
                    )
                    # Also update retry_join references in Consul config
                    updated_value = updated_value.replace(
                        'consul-0.consul.${NAMESPACE}.svc.cluster.local',
                        f'consul-0.consul.{namespace}.svc.cluster.local'
                    )
                    updated_value = updated_value.replace(
                        'consul-1.consul.${NAMESPACE}.svc.cluster.local',
                        f'consul-1.consul.{namespace}.svc.cluster.local'
                    )
                    updated_value = updated_value.replace(
                        'consul-2.consul.${NAMESPACE}.svc.cluster.local',
                        f'consul-2.consul.{namespace}.svc.cluster.local'
                    )
                    updated_data[key] = updated_value
                else:
                    updated_data[key] = value
            
            # Update ConfigMap
            existing.data = updated_data
            self.core_v1.patch_namespaced_config_map(
                name=configmap_name,
                namespace=namespace,
                body=existing
            )
            logger.info(
                f"Updated ConfigMap {configmap_name} "
                f"in namespace {namespace} with Consul host {consul_host}"
            )
        except ApiException as e:
            if e.status == 404:
                logger.debug(
                    f"ConfigMap {configmap_name} not found, "
                    f"will be created by deployment manifests"
                )
            else:
                logger.warning(
                    f"Error updating ConfigMap {configmap_name}: {e}"
                )
    
    def _is_component_enabled(self, spec: OculusSpec, component: str) -> bool:
        """Check if a component is enabled in the spec."""
        if component == 'mimir':
            return spec.mimir.enabled
        elif component == 'loki':
            return spec.loki.enabled
        elif component == 'tempo':
            return spec.tempo.enabled
        return False
    
    def get_component_status(self, namespace: str, component: str) -> str:
        """Get deployment status for a component."""
        try:
            if component == "grafana":
                deployment = self.apps_v1.read_namespaced_deployment(
                    name=component,
                    namespace=namespace
                )
                ready = deployment.status.ready_replicas or 0
                expected = deployment.spec.replicas
                if ready == expected:
                    return "Ready"
                elif ready > 0:
                    return "PartiallyReady"
                else:
                    return "NotReady"
            else:
                statefulset = self.apps_v1.read_namespaced_stateful_set(
                    name=component,
                    namespace=namespace
                )
                ready = statefulset.status.ready_replicas or 0
                expected = statefulset.spec.replicas
                if ready == expected:
                    return "Ready"
                elif ready > 0:
                    return "PartiallyReady"
                else:
                    return "NotReady"
        except ApiException as e:
            if e.status == 404:
                return "NotDeployed"
            else:
                logger.error(
                    f"Error checking {component} status: {e}"
                )
                return "Unknown"
    
    def deploy_all_resources(self, namespace: str, spec: OculusSpec, cluster_name: str = None) -> bool:
        """
        Deploy all resources using dynamic manifest generation.
        
        This method generates all Kubernetes resources from Pydantic models
        and applies them to the cluster.
        
        Args:
            namespace: Target namespace
            spec: OculusSpec with component configurations
            cluster_name: Cluster name from OculusPlatform CRD metadata.name.
                          Used for oculus.io/cluster label on all resources.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Lazy initialization of ComponentBuilder
            if self._component_builder is None:
                from oculus_operator.builders.component_builder import ComponentBuilder
                self._component_builder = ComponentBuilder()
            
            logger.info("="*100)
            logger.info(f"🎯 DEPLOYING OCULUS PLATFORM TO NAMESPACE: {namespace}")
            if cluster_name:
                logger.info(f"   Cluster name: {cluster_name}")
            logger.info("="*100)
            
            # Build all resources from spec, passing cluster_name for label generation
            logger.info("🔨 Phase 1: Resource Generation")
            resources = self._component_builder.build_all(namespace, spec, cluster_name)
            
            if not resources:
                logger.warning("⚠️  No resources generated - check component configuration")
                return False
            
            logger.info(f"✅ Phase 1 Complete: Generated {len(resources)} resources")
            logger.info("")
            
            # Apply all resources
            logger.info("🚀 Phase 2: Resource Deployment")
            results = self.resource_applier.apply_all(resources)
            logger.info("")
            
            # Check results
            failed = [name for name, success in results.items() if not success]
            successful = len(results) - len(failed)
            
            if failed:
                logger.warning("="*100)
                logger.warning(f"⚠️  DEPLOYMENT PARTIALLY COMPLETE")
                logger.warning(f"   Successful: {successful}/{len(results)}")
                logger.warning(f"   Failed: {len(failed)}/{len(results)}")
                logger.warning(f"   Failed resources: {failed[:5]}" + (f" ... and {len(failed)-5} more" if len(failed) > 5 else ""))
                logger.warning("="*100)
                # Don't fail completely, some resources may have succeeded
                # Return True if at least some resources were applied
                return len(failed) < len(results)
            
            logger.info("="*100)
            logger.info(f"🎉 DEPLOYMENT SUCCESSFUL")
            logger.info(f"   All {len(results)} resources deployed successfully!")
            logger.info("="*100)
            return True
        
        except Exception as e:
            logger.error("="*100)
            logger.error(f"❌ DEPLOYMENT FAILED")
            logger.error(f"   Error: {e}")
            logger.error("="*100)
            logger.error(
                f"Full error details:",
                exc_info=True
            )
            return False
    
    def get_overall_status(self, namespace: str, spec: OculusSpec) -> OculusStatus:
        """Get overall platform status."""
        components_status = {}
        
        # Check each component
        if spec.mimir.enabled:
            components_status["mimir"] = self.get_component_status(
                namespace, "mimir"
            )
        
        if spec.loki.enabled:
            components_status["loki"] = self.get_component_status(
                namespace, "loki"
            )
        
        if spec.tempo.enabled:
            components_status["tempo"] = self.get_component_status(
                namespace, "tempo"
            )
        
        if spec.grafana.enabled:
            components_status["grafana"] = self.get_component_status(
                namespace, "grafana"
            )
        
        # Determine overall phase
        all_ready = all(
            status == "Ready" for status in components_status.values()
        )
        any_ready = any(
            status == "Ready" for status in components_status.values()
        )
        any_not_deployed = any(
            status == "NotDeployed"
            for status in components_status.values()
        )

        if all_ready:
            phase = "Ready"
        elif any_ready:
            phase = "PartiallyReady"
        elif any_not_deployed:
            phase = "Deploying"
        else:
            phase = "Pending"
        
        return OculusStatus(
            phase=phase,
            components=components_status,
            message=f"Platform status: {phase}"
        )
