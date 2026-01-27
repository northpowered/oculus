"""
Handler for tenant management.
"""

import logging
from kubernetes import client, config
from kubernetes.client.rest import ApiException

from oculus_operator.models import TenantSpec, TenantStatus

logger = logging.getLogger(__name__)


class TenantManager:
    """Manages tenant resources."""
    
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
        self.custom_objects_api = client.CustomObjectsApi()
    
    def create_tenant_configmap(self, namespace: str, tenant_spec: TenantSpec) -> bool:
        """Create ConfigMap for tenant configuration."""
        configmap_name = f"tenant-{tenant_spec.tenant_id}-config"
        
        try:
            self.core_v1.read_namespaced_config_map(
                name=configmap_name,
                namespace=namespace
            )
            logger.info(f"ConfigMap {configmap_name} already exists")
            return True
        except ApiException as e:
            if e.status == 404:
                configmap_data = {
                    "tenant_id": tenant_spec.tenant_id,
                    "description": tenant_spec.description or "",
                }
                
                if tenant_spec.limits:
                    import json
                    configmap_data["limits"] = json.dumps(tenant_spec.limits)
                
                configmap = client.V1ConfigMap(
                    metadata=client.V1ObjectMeta(
                        name=configmap_name,
                        namespace=namespace,
                        labels={
                            "app": "oculus",
                            "component": "tenant",
                            "tenant-id": tenant_spec.tenant_id
                        },
                        annotations=tenant_spec.annotations or {}
                    ),
                    data=configmap_data
                )
                
                self.core_v1.create_namespaced_config_map(
                    namespace=namespace,
                    body=configmap
                )
                logger.info(f"Created ConfigMap {configmap_name}")
                return True
            else:
                logger.error(f"Error creating ConfigMap: {e}")
                return False
    
    def get_tenant_status(self, namespace: str, tenant_id: str) -> TenantStatus:
        """Get tenant status."""
        configmap_name = f"tenant-{tenant_id}-config"
        
        try:
            configmap = self.core_v1.read_namespaced_config_map(
                name=configmap_name,
                namespace=namespace
            )
            
            created_at = configmap.metadata.creation_timestamp.isoformat() if configmap.metadata.creation_timestamp else None
            last_updated = (
                configmap.metadata.managed_fields[0].time.isoformat() 
                if configmap.metadata.managed_fields and len(configmap.metadata.managed_fields) > 0 
                else None
            )
            
            return TenantStatus(
                phase="Active",
                created_at=created_at,
                last_updated=last_updated,
                message=f"Tenant {tenant_id} is active"
            )
        except ApiException as e:
            if e.status == 404:
                return TenantStatus(
                    phase="Pending",
                    message=f"Tenant {tenant_id} not found"
                )
            else:
                logger.error(f"Error getting tenant status: {e}")
                return TenantStatus(
                    phase="Unknown",
                    message=f"Error: {str(e)}"
                )
    
    def delete_tenant_resources(self, namespace: str, tenant_id: str) -> bool:
        """Delete tenant resources."""
        configmap_name = f"tenant-{tenant_id}-config"
        
        try:
            self.core_v1.delete_namespaced_config_map(
                name=configmap_name,
                namespace=namespace
            )
            logger.info(f"Deleted ConfigMap {configmap_name}")
            return True
        except ApiException as e:
            if e.status == 404:
                logger.info(f"ConfigMap {configmap_name} already deleted")
                return True
            else:
                logger.error(f"Error deleting ConfigMap: {e}")
                return False

