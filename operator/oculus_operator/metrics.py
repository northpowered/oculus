"""
Prometheus metrics for Oculus operator.
"""

import logging
from prometheus_client import Counter, Histogram, Gauge, Info, CollectorRegistry, generate_latest
from typing import Optional

logger = logging.getLogger(__name__)

# Create a custom registry for operator metrics
_registry = CollectorRegistry()

# Resource operation metrics
resource_operations_total = Counter(
    'oculus_operator_resource_operations_total',
    'Total number of resource operations',
    ['resource_type', 'operation', 'status'],
    registry=_registry,
)

resource_operation_duration_seconds = Histogram(
    'oculus_operator_resource_operation_duration_seconds',
    'Duration of resource operations in seconds',
    ['resource_type', 'operation'],
    registry=_registry,
    buckets=(0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0),
)

# Resource status metrics
oculus_platform_status = Gauge(
    'oculus_operator_oculus_platform_status',
    'Status of OculusPlatform resources',
    ['name', 'namespace', 'phase'],
    registry=_registry,
)

tenant_status = Gauge(
    'oculus_operator_tenant_status',
    'Status of Tenant resources',
    ['name', 'namespace', 'tenant_id', 'phase'],
    registry=_registry,
)

# Component status metrics
component_status = Gauge(
    'oculus_operator_component_status',
    'Status of platform components',
    ['platform_name', 'namespace', 'component', 'status'],
    registry=_registry,
)

# Webhook metrics
webhook_requests_total = Counter(
    'oculus_operator_webhook_requests_total',
    'Total number of webhook requests',
    ['webhook_type', 'result'],
    registry=_registry,
)

webhook_request_duration_seconds = Histogram(
    'oculus_operator_webhook_request_duration_seconds',
    'Duration of webhook requests in seconds',
    ['webhook_type'],
    registry=_registry,
    buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 2.0),
)

# Error metrics
errors_total = Counter(
    'oculus_operator_errors_total',
    'Total number of errors',
    ['error_type', 'resource_type'],
    registry=_registry,
)

# Operator info
operator_info = Info(
    'oculus_operator_info',
    'Information about the operator',
    registry=_registry,
)

# Reconcile metrics
reconcile_attempts_total = Counter(
    'oculus_operator_reconcile_attempts_total',
    'Total number of reconcile attempts',
    ['resource_type', 'result'],
    registry=_registry,
)

reconcile_duration_seconds = Histogram(
    'oculus_operator_reconcile_duration_seconds',
    'Duration of reconcile operations in seconds',
    ['resource_type'],
    registry=_registry,
    buckets=(0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0),
)


def record_resource_operation(resource_type: str, operation: str, status: str, duration: Optional[float] = None):
    """Record a resource operation metric."""
    resource_operations_total.labels(
        resource_type=resource_type,
        operation=operation,
        status=status,
    ).inc()
    
    if duration is not None:
        resource_operation_duration_seconds.labels(
            resource_type=resource_type,
            operation=operation,
        ).observe(duration)


def record_webhook_request(webhook_type: str, result: str, duration: Optional[float] = None):
    """Record a webhook request metric."""
    webhook_requests_total.labels(
        webhook_type=webhook_type,
        result=result,
    ).inc()
    
    if duration is not None:
        webhook_request_duration_seconds.labels(
            webhook_type=webhook_type,
        ).observe(duration)


def record_error(error_type: str, resource_type: str = "unknown"):
    """Record an error metric."""
    errors_total.labels(
        error_type=error_type,
        resource_type=resource_type,
    ).inc()


def update_oculus_platform_status(name: str, namespace: str, phase: str):
    """Update OculusPlatform status metric."""
    # Set status (Prometheus client handles label updates automatically)
    oculus_platform_status.labels(
        name=name,
        namespace=namespace,
        phase=phase,
    ).set(1.0 if phase == "Ready" else 0.0)


def update_tenant_status(name: str, namespace: str, tenant_id: str, phase: str):
    """Update Tenant status metric."""
    # Set status (Prometheus client handles label updates automatically)
    tenant_status.labels(
        name=name,
        namespace=namespace,
        tenant_id=tenant_id,
        phase=phase,
    ).set(1.0 if phase == "Active" else 0.0)


def update_component_status(platform_name: str, namespace: str, component: str, status: str):
    """Update component status metric."""
    component_status.labels(
        platform_name=platform_name,
        namespace=namespace,
        component=component,
        status=status,
    ).set(1.0 if status == "Ready" else 0.0)


def record_reconcile(resource_type: str, result: str, duration: Optional[float] = None):
    """Record a reconcile operation metric."""
    reconcile_attempts_total.labels(
        resource_type=resource_type,
        result=result,
    ).inc()
    
    if duration is not None:
        reconcile_duration_seconds.labels(
            resource_type=resource_type,
        ).observe(duration)


def get_metrics() -> bytes:
    """Get Prometheus metrics in text format."""
    return generate_latest(_registry)


def set_operator_info(version: str, build_date: str = ""):
    """Set operator information."""
    info_dict = {'version': version}
    if build_date:
        info_dict['build_date'] = build_date
    operator_info.info(info_dict)

