"""
Kopf handlers for Oculus operator.
"""

import logging
import kopf
import time
from datetime import datetime
from typing import Dict, Any

from oculus_operator.models import OculusSpec, TenantSpec
from oculus_operator.oculus_handler import OculusDeploymentManager
from oculus_operator.tenant_handler import TenantManager
from oculus_operator.serialization import from_crd_dict, to_crd_dict
from oculus_operator.metrics import (
    record_resource_operation,
    record_webhook_request,
    record_error,
    update_oculus_platform_status,
    update_tenant_status,
    update_component_status,
    record_reconcile,
)

logger = logging.getLogger(__name__)

# Initialize managers
oculus_manager = OculusDeploymentManager()
tenant_manager = TenantManager()


# ============================================================================
# Webhook Validation Handlers
# ============================================================================

@kopf.on.validate('oculus.io', 'v1', 'oculusplatforms')
def validate_oculus_platform(spec: Dict[str, Any], name: str, namespace: str, **kwargs) -> None:
    """
    Validate OculusPlatform resource before creation/update.
    
    This webhook validates:
    - Required fields (storage.s3.endpoint)
    - Namespace name format
    - Replica counts (1-10)
    - Storage configuration
    """
    logger.info(f"Validating OculusPlatform {name} in namespace {namespace}")
    start_time = time.time()
    
    try:
        # Deserialize from Kubernetes CRD format (camelCase) using Pydantic
        oculus_spec = from_crd_dict(OculusSpec, spec)
        
        # Additional business logic validations
        if not oculus_spec.storage.s3 or not oculus_spec.storage.s3.endpoint:
            raise kopf.AdmissionError("storage.s3.endpoint is required", code=400)
        
        # Validate namespace name format (Kubernetes DNS-1123 label)
        namespace_name = oculus_spec.namespace
        if len(namespace_name) > 63:
            raise kopf.AdmissionError(
                f"namespace '{namespace_name}' exceeds maximum length of 63 characters",
                code=400
            )
        
        # Validate at least one component is enabled
        enabled_components = [
            oculus_spec.mimir.enabled,
            oculus_spec.loki.enabled,
            oculus_spec.tempo.enabled,
            oculus_spec.grafana.enabled
        ]
        if not any(enabled_components):
            raise kopf.AdmissionError(
                "At least one component (mimir, loki, tempo, grafana) must be enabled",
                code=400
            )
        
        logger.info(f"OculusPlatform {name} validation passed")
        duration = time.time() - start_time
        record_webhook_request("oculusplatform", "allowed", duration)
        
    except kopf.AdmissionError:
        duration = time.time() - start_time
        record_webhook_request("oculusplatform", "denied", duration)
        record_error("validation_error", "oculusplatform")
        # Re-raise admission errors as-is
        raise
    except Exception as e:
        duration = time.time() - start_time
        record_webhook_request("oculusplatform", "error", duration)
        record_error("validation_exception", "oculusplatform")
        logger.error(f"Validation error for OculusPlatform {name}: {e}", exc_info=True)
        raise kopf.AdmissionError(
            f"Validation failed: {str(e)}",
            code=400
        )


@kopf.on.validate('oculus.io', 'v1', 'tenants')
def validate_tenant(spec: Dict[str, Any], name: str, namespace: str, **kwargs) -> None:
    """
    Validate Tenant resource before creation/update.
    
    This webhook validates:
    - Required tenantId field
    - Tenant ID format (DNS-1123 label)
    - Tenant ID uniqueness (if needed)
    """
    logger.info(f"Validating Tenant {name} in namespace {namespace}")
    start_time = time.time()
    
    try:
        # Deserialize from Kubernetes CRD format (camelCase) using Pydantic
        tenant_spec = from_crd_dict(TenantSpec, spec)
        
        # Additional business logic validations
        if not tenant_spec.tenant_id:
            raise kopf.AdmissionError("tenantId is required", code=400)
        
        # Validate tenant ID format (already done in Pydantic, but add explicit check)
        tenant_id = tenant_spec.tenant_id
        if len(tenant_id) > 63:
            raise kopf.AdmissionError(
                f"tenantId '{tenant_id}' exceeds maximum length of 63 characters",
                code=400
            )
        
        # Check for reserved tenant IDs
        reserved_ids = ['default', 'system', 'admin', 'kube-system']
        if tenant_id.lower() in reserved_ids:
            raise kopf.AdmissionError(
                f"tenantId '{tenant_id}' is reserved and cannot be used",
                code=400
            )
        
        logger.info(f"Tenant {name} validation passed")
        duration = time.time() - start_time
        record_webhook_request("tenant", "allowed", duration)
        
    except kopf.AdmissionError:
        duration = time.time() - start_time
        record_webhook_request("tenant", "denied", duration)
        record_error("validation_error", "tenant")
        # Re-raise admission errors as-is
        raise
    except Exception as e:
        duration = time.time() - start_time
        record_webhook_request("tenant", "error", duration)
        record_error("validation_exception", "tenant")
        logger.error(f"Validation error for Tenant {name}: {e}", exc_info=True)
        raise kopf.AdmissionError(
            f"Validation failed: {str(e)}",
            code=400
        )


# ============================================================================
# Oculus Platform Handlers
# ============================================================================

@kopf.on.create('oculus.io', 'v1', 'oculusplatforms')
@kopf.on.update('oculus.io', 'v1', 'oculusplatforms')
def oculus_platform_handler(spec: Dict[str, Any], name: str, namespace: str, **kwargs):
    """
    Handle Oculus platform creation and updates.
    
    This handler is triggered when an OculusPlatform resource is created or updated.
    """
    start_time = time.time()
    # Determine operation from handler decorator context
    operation = "create" if 'on.create' in str(kwargs.get('event', '')) else "update"
    
    logger.info("")
    logger.info("="*100)
    logger.info(f"🎯 OCULUS PLATFORM EVENT: {operation.upper()}")
    logger.info(f"   Resource: {name}")
    logger.info(f"   Namespace: {namespace}")
    logger.info("="*100)
    
    try:
        # Deserialize from Kubernetes CRD format (camelCase) using Pydantic
        logger.info("📋 Validating OculusPlatform specification...")
        oculus_spec = from_crd_dict(OculusSpec, spec)
        logger.info(f"✅ Spec validated - Target namespace: {oculus_spec.namespace}")
        
        # List enabled components
        enabled = []
        if oculus_spec.mimir.enabled:
            enabled.append("Mimir")
        if oculus_spec.loki.enabled:
            enabled.append("Loki")
        if oculus_spec.tempo.enabled:
            enabled.append("Tempo")
        if oculus_spec.grafana.enabled:
            enabled.append("Grafana")
        if oculus_spec.gateway.enabled:
            enabled.append("Gateway")
        if oculus_spec.minio and oculus_spec.minio.enabled:
            enabled.append("MinIO")
        logger.info(f"📦 Enabled components: {', '.join(enabled)}")
        logger.info("")
        
        # Deploy namespace
        logger.info(f"🏗️  Step 1: Creating namespace '{oculus_spec.namespace}'...")
        if not oculus_manager.deploy_namespace(oculus_spec.namespace):
            raise kopf.PermanentError("Failed to create namespace")
        logger.info("✅ Namespace ready")
        logger.info("")
        
        # Deploy secrets
        logger.info("🔐 Step 2: Deploying secrets...")
        if not oculus_manager.deploy_secrets(oculus_spec.namespace, oculus_spec):
            logger.warning("⚠️  Failed to deploy secrets, but continuing")
        else:
            logger.info("✅ Secrets deployed")
        logger.info("")
        
        # Deploy resources using dynamic generation or legacy method
        if oculus_spec.use_dynamic_generation:
            logger.info("🔄 Step 3: Using dynamic manifest generation")
            logger.info(f"   Cluster name: {name}")
            # Deploy all resources using dynamic generation
            # Pass 'name' (from CRD metadata.name) as cluster_name for oculus.io/cluster label
            if not oculus_manager.deploy_all_resources(
                oculus_spec.namespace, oculus_spec, cluster_name=name
            ):
                logger.warning(
                    "⚠️  Failed to deploy resources via dynamic generation, "
                    "but continuing"
                )
        else:
            logger.info("📝 Step 3: Using legacy static manifest approach")
            # Legacy approach: update existing resources
            # Deploy ConfigMaps (with namespace-aware updates)
            if not oculus_manager.deploy_configmaps(
                oculus_spec.namespace, oculus_spec
            ):
                logger.warning("⚠️  Failed to deploy ConfigMaps, but continuing")
            
            # Update resource images and resources from CRD
            if not oculus_manager.resource_updater.update_all_resources(
                oculus_spec.namespace, oculus_spec
            ):
                logger.warning(
                    "⚠️  Failed to update resource images/resources, but continuing"
                )
        logger.info("")
        
        # Deploy HPAs if configured (works with both approaches)
        logger.info("📊 Step 4: Deploying Horizontal Pod Autoscalers...")
        if not oculus_manager.hpa_manager.deploy_hpas(
            oculus_spec.namespace, oculus_spec
        ):
            logger.warning("⚠️  Failed to deploy HPAs, but continuing")
        else:
            logger.info("✅ HPAs deployed")
        logger.info("")
        
        # Get status
        logger.info("🔍 Step 5: Checking platform status...")
        status = oculus_manager.get_overall_status(oculus_spec.namespace, oculus_spec)
        status.observed_generation = kwargs.get('body', {}).get('metadata', {}).get('generation', 0)
        logger.info(f"📊 Platform status: {status.phase}")
        logger.info(f"📦 Component statuses: {dict(status.components)}")
        logger.info("")
        
        # Update metrics
        duration = time.time() - start_time
        record_resource_operation("oculusplatform", operation, "success", duration)
        update_oculus_platform_status(name, namespace, status.phase)
        record_reconcile("oculusplatform", "success", duration)
        
        # Update component status metrics
        for component, component_status in status.components.items():
            update_component_status(name, namespace, component, component_status)
        
        logger.info("="*100)
        logger.info(f"🎉 OCULUS PLATFORM {operation.upper()} COMPLETE")
        logger.info(f"   Duration: {duration:.2f}s")
        logger.info(f"   Status: {status.phase}")
        logger.info("="*100)
        logger.info("")
        
        # Serialize status to Kubernetes CRD format (camelCase)
        return to_crd_dict(status)
    
    except Exception as e:
        duration = time.time() - start_time
        record_resource_operation("oculusplatform", operation, "error", duration)
        record_error("handler_exception", "oculusplatform")
        record_reconcile("oculusplatform", "error", duration)
        logger.error("="*100)
        logger.error(f"❌ OCULUS PLATFORM {operation.upper()} FAILED")
        logger.error(f"   Resource: {name}")
        logger.error(f"   Namespace: {namespace}")
        logger.error(f"   Error: {e}")
        logger.error(f"   Duration: {duration:.2f}s")
        logger.error("="*100)
        logger.error("Full error details:", exc_info=True)
        raise kopf.PermanentError(f"Failed to process OculusPlatform: {str(e)}")


@kopf.on.delete('oculus.io', 'v1', 'oculusplatforms')
def oculus_platform_delete_handler(spec: Dict[str, Any], name: str, namespace: str, **kwargs):
    """
    Handle Oculus platform deletion.
    
    Note: This is a cleanup handler. The actual deletion of resources
    should be handled carefully to avoid data loss.
    """
    logger.info("")
    logger.info("="*100)
    logger.info(f"🗑️  OCULUS PLATFORM DELETION")
    logger.info(f"   Resource: {name}")
    logger.info(f"   Namespace: {namespace}")
    logger.info("="*100)
    
    try:
        oculus_spec = from_crd_dict(OculusSpec, spec)
        logger.info(f"🔍 Target namespace: {oculus_spec.namespace}")
        logger.info("ℹ️  Kubernetes will handle resource cleanup via owner references")
        logger.info("⚠️  Persistent data (PVCs, S3 buckets) may require manual cleanup")
        # Add cleanup logic here if needed
        # Be careful not to delete data!
        logger.info("✅ Cleanup complete")
        logger.info("="*100)
        logger.info("")
    except Exception as e:
        logger.error("❌ Error during cleanup:", exc_info=True)
        logger.error("="*100)
        logger.error("")


@kopf.timer('oculus.io', 'v1', 'oculusplatforms', interval=30)
def oculus_platform_timer(spec: Dict[str, Any], name: str, namespace: str, status: Dict[str, Any], **kwargs):
    """
    Periodic status check for Oculus platform.
    
    This runs every 30 seconds to update the status of the platform.
    """
    start_time = time.time()
    try:
        oculus_spec = from_crd_dict(OculusSpec, spec)
        current_status = oculus_manager.get_overall_status(oculus_spec.namespace, oculus_spec)
        current_status.observed_generation = kwargs.get('body', {}).get('metadata', {}).get('generation', 0)
        
        # Update metrics
        update_oculus_platform_status(name, namespace, current_status.phase)
        for component, component_status in current_status.components.items():
            update_component_status(name, namespace, component, component_status)
        
        # Update status if it changed
        current_phase = status.get('phase', 'Unknown')
        if current_phase != current_status.phase:
            logger.info(f"Status changed for {name}: {current_phase} -> {current_status.phase}")
            duration = time.time() - start_time
            record_reconcile("oculusplatform", "success", duration)
            # Serialize status to Kubernetes CRD format (camelCase)
            return to_crd_dict(current_status)
        else:
            duration = time.time() - start_time
            record_reconcile("oculusplatform", "no_change", duration)
    except Exception as e:
        duration = time.time() - start_time
        record_reconcile("oculusplatform", "error", duration)
        record_error("timer_exception", "oculusplatform")
        logger.error(f"Error in timer for {name}: {e}", exc_info=True)


# ============================================================================
# Tenant Handlers
# ============================================================================

@kopf.on.create('oculus.io', 'v1', 'tenants')
@kopf.on.update('oculus.io', 'v1', 'tenants')
def tenant_handler(spec: Dict[str, Any], name: str, namespace: str, **kwargs):
    """
    Handle tenant creation and updates.
    """
    logger.info(f"Processing Tenant {name} in namespace {namespace}")
    start_time = time.time()
    # Determine operation from handler decorator context
    operation = "create" if 'on.create' in str(kwargs.get('event', '')) else "update"
    
    try:
        # Deserialize from Kubernetes CRD format (camelCase) using Pydantic
        tenant_spec = from_crd_dict(TenantSpec, spec)
        logger.info(f"Validated tenant spec: tenant_id={tenant_spec.tenant_id}")
        
        # Create tenant ConfigMap
        if not tenant_manager.create_tenant_configmap(namespace, tenant_spec):
            raise kopf.PermanentError("Failed to create tenant ConfigMap")
        
        # Get status
        status = tenant_manager.get_tenant_status(namespace, tenant_spec.tenant_id)
        if not status.last_updated:
            status.last_updated = datetime.utcnow().isoformat()
        status.observed_generation = kwargs.get('body', {}).get('metadata', {}).get('generation', 0)
        
        # Update metrics
        duration = time.time() - start_time
        record_resource_operation("tenant", operation, "success", duration)
        update_tenant_status(name, namespace, tenant_spec.tenant_id, status.phase)
        record_reconcile("tenant", "success", duration)
        
        logger.info(f"Tenant {name} status: {status.phase}")
        
        # Serialize status to Kubernetes CRD format (camelCase)
        return to_crd_dict(status)
    
    except Exception as e:
        duration = time.time() - start_time
        record_resource_operation("tenant", operation, "error", duration)
        record_error("handler_exception", "tenant")
        record_reconcile("tenant", "error", duration)
        logger.error(f"Error processing Tenant {name}: {e}", exc_info=True)
        raise kopf.PermanentError(f"Failed to process Tenant: {str(e)}")


@kopf.on.delete('oculus.io', 'v1', 'tenants')
def tenant_delete_handler(spec: Dict[str, Any], name: str, namespace: str, **kwargs):
    """
    Handle tenant deletion.
    """
    logger.info(f"Tenant {name} is being deleted")
    
    try:
        tenant_spec = from_crd_dict(TenantSpec, spec)
        tenant_manager.delete_tenant_resources(namespace, tenant_spec.tenant_id)
        logger.info(f"Deleted resources for tenant {tenant_spec.tenant_id}")
    except Exception as e:
        logger.error(f"Error during tenant deletion: {e}", exc_info=True)


@kopf.timer('oculus.io', 'v1', 'tenants', interval=60)
def tenant_timer(spec: Dict[str, Any], name: str, namespace: str, status: Dict[str, Any], **kwargs):
    """
    Periodic status check for tenants.
    """
    start_time = time.time()
    try:
        tenant_spec = from_crd_dict(TenantSpec, spec)
        current_status = tenant_manager.get_tenant_status(namespace, tenant_spec.tenant_id)
        if not current_status.last_updated:
            current_status.last_updated = datetime.utcnow().isoformat()
        current_status.observed_generation = kwargs.get('body', {}).get('metadata', {}).get('generation', 0)
        
        # Update metrics
        update_tenant_status(name, namespace, tenant_spec.tenant_id, current_status.phase)
        
        # Update status if it changed
        current_phase = status.get('phase', 'Unknown')
        if current_phase != current_status.phase:
            logger.info(f"Status changed for tenant {name}: {current_phase} -> {current_status.phase}")
            duration = time.time() - start_time
            record_reconcile("tenant", "success", duration)
            # Serialize status to Kubernetes CRD format (camelCase)
            return to_crd_dict(current_status)
        else:
            duration = time.time() - start_time
            record_reconcile("tenant", "no_change", duration)
    except Exception as e:
        duration = time.time() - start_time
        record_reconcile("tenant", "error", duration)
        record_error("timer_exception", "tenant")
        logger.error(f"Error in timer for tenant {name}: {e}", exc_info=True)

