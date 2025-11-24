"""
Resource applier for applying generated Kubernetes resources to the cluster.
"""

import logging
from typing import Any, List, Dict
from kubernetes import client
from kubernetes.client.rest import ApiException

logger = logging.getLogger(__name__)


class ResourceApplier:
    """Applies Kubernetes resources to the cluster."""
    
    def __init__(
        self,
        core_v1: client.CoreV1Api,
        apps_v1: client.AppsV1Api,
        rbac_v1: client.RbacAuthorizationV1Api,
        networking_v1: client.NetworkingV1Api
    ):
        """
        Initialize ResourceApplier with Kubernetes API clients.
        
        Args:
            core_v1: Core V1 API client (for ConfigMaps, Services, ServiceAccounts)
            apps_v1: Apps V1 API client (for Deployments, StatefulSets)
            rbac_v1: RBAC V1 API client (for Roles, RoleBindings)
            networking_v1: Networking V1 API client (for Ingress)
        """
        self.core_v1 = core_v1
        self.apps_v1 = apps_v1
        self.rbac_v1 = rbac_v1
        self.networking_v1 = networking_v1
    
    def apply(self, resource: Any) -> bool:
        """
        Apply a Kubernetes resource to the cluster.
        
        Creates the resource if it doesn't exist, or patches it if it does.
        
        Args:
            resource: Kubernetes resource object (V1Deployment, V1Service, etc.)
        
        Returns:
            True if successful, False otherwise
        """
        try:
            resource_type = type(resource).__name__
            namespace = self._get_namespace(resource)
            name = self._get_name(resource)
            
            logger.debug(
                f"Applying {resource_type} {name} in namespace {namespace}"
            )
            
            # Route to appropriate handler based on resource type
            if isinstance(resource, client.V1Deployment):
                return self._apply_deployment(resource, namespace, name)
            elif isinstance(resource, client.V1StatefulSet):
                return self._apply_statefulset(resource, namespace, name)
            elif isinstance(resource, client.V1Service):
                return self._apply_service(resource, namespace, name)
            elif isinstance(resource, client.V1ConfigMap):
                return self._apply_configmap(resource, namespace, name)
            elif isinstance(resource, client.V1ServiceAccount):
                return self._apply_serviceaccount(resource, namespace, name)
            elif isinstance(resource, client.V1Role):
                return self._apply_role(resource, namespace, name)
            elif isinstance(resource, client.V1RoleBinding):
                return self._apply_rolebinding(resource, namespace, name)
            elif isinstance(resource, client.V1Ingress):
                return self._apply_ingress(resource, namespace, name)
            elif isinstance(resource, client.V1Job):
                return self._apply_job(resource, namespace, name)
            else:
                logger.warning(
                    f"Unsupported resource type: {resource_type}"
                )
                return False
        
        except Exception as e:
            logger.error(
                f"Error applying resource: {e}",
                exc_info=True
            )
            return False
    
    def apply_all(self, resources: List[Any]) -> Dict[str, bool]:
        """
        Apply multiple resources to the cluster.
        
        Args:
            resources: List of Kubernetes resource objects
        
        Returns:
            Dictionary mapping resource names to success status
        """
        results = {}
        
        # Group resources by type for better logging
        resource_types = {}
        for resource in resources:
            resource_type = type(resource).__name__
            resource_types[resource_type] = resource_types.get(resource_type, 0) + 1
        
        logger.info(f"📦 Applying {len(resources)} resources: {dict(resource_types)}")
        
        for idx, resource in enumerate(resources, 1):
            name = self._get_name(resource)
            namespace = self._get_namespace(resource)
            resource_type = type(resource).__name__
            key = f"{namespace}/{name}"
            
            try:
                logger.info(f"  [{idx}/{len(resources)}] Applying {resource_type}: {name} (namespace: {namespace})")
                success = self.apply(resource)
                results[key] = success
                
                if success:
                    logger.info(f"  ✅ Successfully applied {resource_type}: {name}")
                else:
                    logger.warning(f"  ⚠️  Failed to apply {resource_type}: {name}")
            
            except Exception as e:
                logger.error(f"  ❌ Error applying {resource_type}: {name} - {e}", exc_info=True)
                results[key] = False
        
        # Summary logging
        successful = sum(1 for v in results.values() if v)
        failed = len(results) - successful
        logger.info(f"📊 Resource application complete: {successful} successful, {failed} failed")
        
        return results
    
    def delete(self, resource: Any) -> bool:
        """
        Delete a Kubernetes resource from the cluster.
        
        Args:
            resource: Kubernetes resource object
        
        Returns:
            True if successful or resource doesn't exist, False on error
        """
        try:
            resource_type = type(resource).__name__
            namespace = self._get_namespace(resource)
            name = self._get_name(resource)
            
            logger.debug(
                f"Deleting {resource_type} {name} from namespace {namespace}"
            )
            
            # Route to appropriate handler
            if isinstance(resource, client.V1Deployment):
                return self._delete_deployment(namespace, name)
            elif isinstance(resource, client.V1StatefulSet):
                return self._delete_statefulset(namespace, name)
            elif isinstance(resource, client.V1Service):
                return self._delete_service(namespace, name)
            elif isinstance(resource, client.V1ConfigMap):
                return self._delete_configmap(namespace, name)
            elif isinstance(resource, client.V1ServiceAccount):
                return self._delete_serviceaccount(namespace, name)
            elif isinstance(resource, client.V1Role):
                return self._delete_role(namespace, name)
            elif isinstance(resource, client.V1RoleBinding):
                return self._delete_rolebinding(namespace, name)
            elif isinstance(resource, client.V1Ingress):
                return self._delete_ingress(namespace, name)
            elif isinstance(resource, client.V1Job):
                return self._delete_job(namespace, name)
            else:
                logger.warning(
                    f"Unsupported resource type for deletion: {resource_type}"
                )
                return False
        
        except Exception as e:
            logger.error(
                f"Error deleting resource: {e}",
                exc_info=True
            )
            return False
    
    def delete_all(self, resources: List[Any]) -> Dict[str, bool]:
        """
        Delete multiple resources from the cluster.
        
        Args:
            resources: List of Kubernetes resource objects
        
        Returns:
            Dictionary mapping resource names to success status
        """
        results = {}
        
        for resource in resources:
            name = self._get_name(resource)
            namespace = self._get_namespace(resource)
            key = f"{namespace}/{name}"
            
            try:
                success = self.delete(resource)
                results[key] = success
                
                if success:
                    logger.debug(f"Successfully deleted {key}")
                else:
                    logger.warning(f"Failed to delete {key}")
            
            except Exception as e:
                logger.error(f"Error deleting {key}: {e}", exc_info=True)
                results[key] = False
        
        return results
    
    # Deployment methods
    def _apply_deployment(
        self, resource: client.V1Deployment, namespace: str, name: str
    ) -> bool:
        """Apply a Deployment."""
        try:
            # Try to read existing deployment
            self.apps_v1.read_namespaced_deployment(
                name=name,
                namespace=namespace
            )
            # Update existing
            self.apps_v1.patch_namespaced_deployment(
                name=name,
                namespace=namespace,
                body=resource
            )
            logger.info(f"Updated Deployment {name} in namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                # Create new
                self.apps_v1.create_namespaced_deployment(
                    namespace=namespace,
                    body=resource
                )
                logger.info(f"Created Deployment {name} in namespace {namespace}")
                return True
            else:
                logger.error(f"Error applying Deployment {name}: {e}")
                return False
    
    def _delete_deployment(self, namespace: str, name: str) -> bool:
        """Delete a Deployment."""
        try:
            self.apps_v1.delete_namespaced_deployment(
                name=name,
                namespace=namespace
            )
            logger.info(f"Deleted Deployment {name} from namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                logger.debug(f"Deployment {name} not found, skipping deletion")
                return True
            else:
                logger.error(f"Error deleting Deployment {name}: {e}")
                return False
    
    # StatefulSet methods
    def _apply_statefulset(
        self, resource: client.V1StatefulSet, namespace: str, name: str
    ) -> bool:
        """Apply a StatefulSet."""
        try:
            # Try to read existing statefulset
            self.apps_v1.read_namespaced_stateful_set(
                name=name,
                namespace=namespace
            )
            # Update existing
            self.apps_v1.patch_namespaced_stateful_set(
                name=name,
                namespace=namespace,
                body=resource
            )
            logger.info(f"Updated StatefulSet {name} in namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                # Create new
                self.apps_v1.create_namespaced_stateful_set(
                    namespace=namespace,
                    body=resource
                )
                logger.info(f"Created StatefulSet {name} in namespace {namespace}")
                return True
            else:
                logger.error(f"Error applying StatefulSet {name}: {e}")
                return False
    
    def _delete_statefulset(self, namespace: str, name: str) -> bool:
        """Delete a StatefulSet."""
        try:
            self.apps_v1.delete_namespaced_stateful_set(
                name=name,
                namespace=namespace
            )
            logger.info(f"Deleted StatefulSet {name} from namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                logger.debug(f"StatefulSet {name} not found, skipping deletion")
                return True
            else:
                logger.error(f"Error deleting StatefulSet {name}: {e}")
                return False
    
    # Service methods
    def _apply_service(
        self, resource: client.V1Service, namespace: str, name: str
    ) -> bool:
        """Apply a Service."""
        try:
            # Try to read existing service
            self.core_v1.read_namespaced_service(
                name=name,
                namespace=namespace
            )
            # Update existing
            self.core_v1.patch_namespaced_service(
                name=name,
                namespace=namespace,
                body=resource
            )
            logger.info(f"Updated Service {name} in namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                # Create new
                self.core_v1.create_namespaced_service(
                    namespace=namespace,
                    body=resource
                )
                logger.info(f"Created Service {name} in namespace {namespace}")
                return True
            else:
                logger.error(f"Error applying Service {name}: {e}")
                return False
    
    def _delete_service(self, namespace: str, name: str) -> bool:
        """Delete a Service."""
        try:
            self.core_v1.delete_namespaced_service(
                name=name,
                namespace=namespace
            )
            logger.info(f"Deleted Service {name} from namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                logger.debug(f"Service {name} not found, skipping deletion")
                return True
            else:
                logger.error(f"Error deleting Service {name}: {e}")
                return False
    
    # ConfigMap methods
    def _apply_configmap(
        self, resource: client.V1ConfigMap, namespace: str, name: str
    ) -> bool:
        """Apply a ConfigMap."""
        try:
            # Try to read existing configmap
            self.core_v1.read_namespaced_config_map(
                name=name,
                namespace=namespace
            )
            # Update existing
            self.core_v1.patch_namespaced_config_map(
                name=name,
                namespace=namespace,
                body=resource
            )
            logger.info(f"Updated ConfigMap {name} in namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                # Create new
                self.core_v1.create_namespaced_config_map(
                    namespace=namespace,
                    body=resource
                )
                logger.info(f"Created ConfigMap {name} in namespace {namespace}")
                return True
            else:
                logger.error(f"Error applying ConfigMap {name}: {e}")
                return False
    
    def _delete_configmap(self, namespace: str, name: str) -> bool:
        """Delete a ConfigMap."""
        try:
            self.core_v1.delete_namespaced_config_map(
                name=name,
                namespace=namespace
            )
            logger.info(f"Deleted ConfigMap {name} from namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                logger.debug(f"ConfigMap {name} not found, skipping deletion")
                return True
            else:
                logger.error(f"Error deleting ConfigMap {name}: {e}")
                return False
    
    # ServiceAccount methods
    def _apply_serviceaccount(
        self, resource: client.V1ServiceAccount, namespace: str, name: str
    ) -> bool:
        """Apply a ServiceAccount."""
        try:
            # Try to read existing serviceaccount
            self.core_v1.read_namespaced_service_account(
                name=name,
                namespace=namespace
            )
            # Update existing
            self.core_v1.patch_namespaced_service_account(
                name=name,
                namespace=namespace,
                body=resource
            )
            logger.info(f"Updated ServiceAccount {name} in namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                # Create new
                self.core_v1.create_namespaced_service_account(
                    namespace=namespace,
                    body=resource
                )
                logger.info(
                    f"Created ServiceAccount {name} in namespace {namespace}"
                )
                return True
            else:
                logger.error(f"Error applying ServiceAccount {name}: {e}")
                return False
    
    def _delete_serviceaccount(self, namespace: str, name: str) -> bool:
        """Delete a ServiceAccount."""
        try:
            self.core_v1.delete_namespaced_service_account(
                name=name,
                namespace=namespace
            )
            logger.info(
                f"Deleted ServiceAccount {name} from namespace {namespace}"
            )
            return True
        except ApiException as e:
            if e.status == 404:
                logger.debug(
                    f"ServiceAccount {name} not found, skipping deletion"
                )
                return True
            else:
                logger.error(f"Error deleting ServiceAccount {name}: {e}")
                return False
    
    # Role methods
    def _apply_role(
        self, resource: client.V1Role, namespace: str, name: str
    ) -> bool:
        """Apply a Role."""
        try:
            # Try to read existing role
            self.rbac_v1.read_namespaced_role(
                name=name,
                namespace=namespace
            )
            # Update existing
            self.rbac_v1.patch_namespaced_role(
                name=name,
                namespace=namespace,
                body=resource
            )
            logger.info(f"Updated Role {name} in namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                # Create new
                self.rbac_v1.create_namespaced_role(
                    namespace=namespace,
                    body=resource
                )
                logger.info(f"Created Role {name} in namespace {namespace}")
                return True
            else:
                logger.error(f"Error applying Role {name}: {e}")
                return False
    
    def _delete_role(self, namespace: str, name: str) -> bool:
        """Delete a Role."""
        try:
            self.rbac_v1.delete_namespaced_role(
                name=name,
                namespace=namespace
            )
            logger.info(f"Deleted Role {name} from namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                logger.debug(f"Role {name} not found, skipping deletion")
                return True
            else:
                logger.error(f"Error deleting Role {name}: {e}")
                return False
    
    # RoleBinding methods
    def _apply_rolebinding(
        self, resource: client.V1RoleBinding, namespace: str, name: str
    ) -> bool:
        """Apply a RoleBinding."""
        try:
            # Try to read existing rolebinding
            self.rbac_v1.read_namespaced_role_binding(
                name=name,
                namespace=namespace
            )
            # Update existing
            self.rbac_v1.patch_namespaced_role_binding(
                name=name,
                namespace=namespace,
                body=resource
            )
            logger.info(f"Updated RoleBinding {name} in namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                # Create new
                self.rbac_v1.create_namespaced_role_binding(
                    namespace=namespace,
                    body=resource
                )
                logger.info(
                    f"Created RoleBinding {name} in namespace {namespace}"
                )
                return True
            else:
                logger.error(f"Error applying RoleBinding {name}: {e}")
                return False
    
    def _delete_rolebinding(self, namespace: str, name: str) -> bool:
        """Delete a RoleBinding."""
        try:
            self.rbac_v1.delete_namespaced_role_binding(
                name=name,
                namespace=namespace
            )
            logger.info(
                f"Deleted RoleBinding {name} from namespace {namespace}"
            )
            return True
        except ApiException as e:
            if e.status == 404:
                logger.debug(
                    f"RoleBinding {name} not found, skipping deletion"
                )
                return True
            else:
                logger.error(f"Error deleting RoleBinding {name}: {e}")
                return False
    
    # Ingress methods
    def _apply_ingress(
        self, resource: client.V1Ingress, namespace: str, name: str
    ) -> bool:
        """Apply an Ingress."""
        try:
            # Try to read existing ingress
            self.networking_v1.read_namespaced_ingress(
                name=name,
                namespace=namespace
            )
            # Update existing
            self.networking_v1.patch_namespaced_ingress(
                name=name,
                namespace=namespace,
                body=resource
            )
            logger.info(f"Updated Ingress {name} in namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                # Create new
                self.networking_v1.create_namespaced_ingress(
                    namespace=namespace,
                    body=resource
                )
                logger.info(f"Created Ingress {name} in namespace {namespace}")
                return True
            else:
                logger.error(f"Error applying Ingress {name}: {e}")
                return False
    
    def _delete_ingress(self, namespace: str, name: str) -> bool:
        """Delete an Ingress."""
        try:
            self.networking_v1.delete_namespaced_ingress(
                name=name,
                namespace=namespace
            )
            logger.info(f"Deleted Ingress {name} from namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                logger.debug(f"Ingress {name} not found, skipping deletion")
                return True
            else:
                logger.error(f"Error deleting Ingress {name}: {e}")
                return False
    
    # Job methods
    def _apply_job(
        self, resource: client.V1Job, namespace: str, name: str
    ) -> bool:
        """Apply a Job."""
        try:
            # Try to read existing job
            batch_v1 = client.BatchV1Api()
            batch_v1.read_namespaced_job(
                name=name,
                namespace=namespace
            )
            # Jobs are typically not updated, but we'll delete and recreate
            # or just log a warning
            logger.warning(
                f"Job {name} already exists. Jobs are immutable. "
                f"Consider deleting and recreating."
            )
            return False
        except ApiException as e:
            if e.status == 404:
                # Create new
                batch_v1 = client.BatchV1Api()
                batch_v1.create_namespaced_job(
                    namespace=namespace,
                    body=resource
                )
                logger.info(f"Created Job {name} in namespace {namespace}")
                return True
            else:
                logger.error(f"Error applying Job {name}: {e}")
                return False
    
    def _delete_job(self, namespace: str, name: str) -> bool:
        """Delete a Job."""
        try:
            batch_v1 = client.BatchV1Api()
            batch_v1.delete_namespaced_job(
                name=name,
                namespace=namespace
            )
            logger.info(f"Deleted Job {name} from namespace {namespace}")
            return True
        except ApiException as e:
            if e.status == 404:
                logger.debug(f"Job {name} not found, skipping deletion")
                return True
            else:
                logger.error(f"Error deleting Job {name}: {e}")
                return False
    
    # Helper methods
    def _get_namespace(self, resource: Any) -> str:
        """Extract namespace from resource metadata."""
        if hasattr(resource, 'metadata') and resource.metadata:
            if hasattr(resource.metadata, 'namespace') and resource.metadata.namespace:
                return resource.metadata.namespace
        return "default"
    
    def _get_name(self, resource: Any) -> str:
        """Extract name from resource metadata."""
        if hasattr(resource, 'metadata') and resource.metadata:
            if hasattr(resource.metadata, 'name') and resource.metadata.name:
                return resource.metadata.name
        return "unknown"

