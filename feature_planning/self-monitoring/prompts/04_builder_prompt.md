# Agent Prompt: Create Alloy Builder

## Objective

Create the `AlloyBuilder` class that generates all Kubernetes resources needed for the self-monitoring component based on Grafana Alloy.

## Context

The Oculus operator uses builder classes to generate Kubernetes resources for each component. The Alloy builder will follow the same pattern as existing builders and generate:
- RBAC resources (ServiceAccount, Role, RoleBinding)
- ConfigMap (Alloy River configuration)
- Deployment
- Service (for metrics exposure)

## Current State

- Existing builders: `operator/oculus_operator/builders/`
- Renderer: `operator/oculus_operator/renderers/alloy_renderer.py` (created in previous step)
- Models: `operator/oculus_operator/models.py` (includes SelfMonitoringConfig)

## Task

Create `operator/oculus_operator/builders/alloy_builder.py` that implements the Alloy builder.

## Requirements

### 1. Create AlloyBuilder Class

**File**: `operator/oculus_operator/builders/alloy_builder.py`

```python
"""Builder for self-monitoring Alloy resources."""

import logging
from typing import List, Any, Dict, Optional

from oculus_operator.models import OculusSpec, ResourceConfig, ResourceRequests, ResourceLimits
from oculus_operator.builders.base import BaseComponentBuilder
from oculus_operator.renderers.alloy_renderer import AlloyRenderer


logger = logging.getLogger(__name__)


class AlloyBuilder(BaseComponentBuilder):
    """Builder for self-monitoring Alloy component resources.
    
    Generates Kubernetes resources for the Grafana Alloy agent that
    collects metrics and logs from Oculus components.
    
    Resources generated:
    - ServiceAccount: For RBAC
    - Role: Namespace-scoped permissions
    - RoleBinding: Links ServiceAccount to Role
    - ConfigMap: Alloy River configuration
    - Deployment: Alloy pods
    - Service: Metrics exposure
    """

    COMPONENT_NAME = "self-monitoring"
    
    # Default image
    IMAGE = "grafana/alloy"
    DEFAULT_VERSION = "1.4.0"

    # Default resources
    DEFAULT_RESOURCES = ResourceConfig(
        requests=ResourceRequests(cpu="100m", memory="256Mi"),
        limits=ResourceLimits(cpu="500m", memory="512Mi"),
    )

    def __init__(self):
        """Initialize Alloy builder."""
        super().__init__(self.COMPONENT_NAME)
        self.renderer = None

    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        """Build all Alloy resources.
        
        Args:
            namespace: Kubernetes namespace
            spec: OculusPlatform specification
            
        Returns:
            List of Kubernetes resource manifests
        """
        # Check if self-monitoring is enabled
        if not self._is_enabled(spec):
            logger.info("Self-monitoring is disabled, skipping Alloy resources")
            return []

        # Check if gateway is enabled (required for self-monitoring)
        if not spec.gateway or not spec.gateway.enabled:
            logger.warning("Gateway is disabled, self-monitoring requires gateway - skipping")
            return []

        # Initialize renderer with spec
        self.renderer = AlloyRenderer(namespace, spec)

        resources = []

        # Build resources in order
        resources.extend(self._build_rbac(namespace, spec))
        resources.append(self._build_configmap(namespace, spec))
        resources.append(self._build_deployment(namespace, spec))
        resources.append(self._build_service(namespace, spec))

        logger.info(f"Built {len(resources)} self-monitoring resources")
        return resources

    def _is_enabled(self, spec: OculusSpec) -> bool:
        """Check if self-monitoring is enabled.
        
        Args:
            spec: OculusPlatform specification
            
        Returns:
            True if self-monitoring should be deployed
        """
        if spec.self_monitoring is None:
            return True  # Default to enabled
        return spec.self_monitoring.enabled

    def _get_version(self, spec: OculusSpec) -> str:
        """Get Alloy version from spec.
        
        Args:
            spec: OculusPlatform specification
            
        Returns:
            Version string
        """
        if spec.self_monitoring and spec.self_monitoring.version:
            return spec.self_monitoring.version
        return self.DEFAULT_VERSION

    def _get_replicas(self, spec: OculusSpec) -> int:
        """Get replica count from spec.
        
        Args:
            spec: OculusPlatform specification
            
        Returns:
            Number of replicas
        """
        if spec.self_monitoring and spec.self_monitoring.replicas:
            return spec.self_monitoring.replicas
        return 1

    def _get_resources(self, spec: OculusSpec) -> ResourceConfig:
        """Get resource configuration from spec.
        
        Args:
            spec: OculusPlatform specification
            
        Returns:
            Resource configuration
        """
        if spec.self_monitoring and spec.self_monitoring.resources:
            return spec.self_monitoring.resources
        return self.DEFAULT_RESOURCES

    def _get_labels(self) -> Dict[str, str]:
        """Get standard labels for all resources.
        
        Returns:
            Label dictionary
        """
        return {
            "app.kubernetes.io/name": "self-monitoring",
            "app.kubernetes.io/component": "alloy",
            "app.kubernetes.io/part-of": "oculus",
            "app.kubernetes.io/managed-by": "oculus-operator",
        }

    def _get_selector_labels(self) -> Dict[str, str]:
        """Get selector labels for deployment and service.
        
        Returns:
            Selector label dictionary
        """
        return {
            "app.kubernetes.io/name": "self-monitoring",
            "app.kubernetes.io/component": "alloy",
        }

    def _build_rbac(self, namespace: str, spec: OculusSpec) -> List[Dict[str, Any]]:
        """Build RBAC resources.
        
        Args:
            namespace: Kubernetes namespace
            spec: OculusPlatform specification
            
        Returns:
            List of RBAC resource manifests
        """
        resources = []
        labels = self._get_labels()

        # ServiceAccount
        sa = {
            "apiVersion": "v1",
            "kind": "ServiceAccount",
            "metadata": {
                "name": "oculus-self-monitoring",
                "namespace": namespace,
                "labels": labels,
            },
        }
        resources.append(sa)

        # Role (namespace-scoped, not ClusterRole)
        role = {
            "apiVersion": "rbac.authorization.k8s.io/v1",
            "kind": "Role",
            "metadata": {
                "name": "oculus-self-monitoring",
                "namespace": namespace,
                "labels": labels,
            },
            "rules": [
                {
                    "apiGroups": [""],
                    "resources": ["pods", "pods/log"],
                    "verbs": ["get", "list", "watch"],
                },
                {
                    "apiGroups": [""],
                    "resources": ["services", "endpoints"],
                    "verbs": ["get", "list", "watch"],
                },
                {
                    "apiGroups": [""],
                    "resources": ["configmaps"],
                    "verbs": ["get", "list", "watch"],
                },
            ],
        }
        resources.append(role)

        # RoleBinding
        role_binding = {
            "apiVersion": "rbac.authorization.k8s.io/v1",
            "kind": "RoleBinding",
            "metadata": {
                "name": "oculus-self-monitoring",
                "namespace": namespace,
                "labels": labels,
            },
            "roleRef": {
                "apiGroup": "rbac.authorization.k8s.io",
                "kind": "Role",
                "name": "oculus-self-monitoring",
            },
            "subjects": [
                {
                    "kind": "ServiceAccount",
                    "name": "oculus-self-monitoring",
                    "namespace": namespace,
                },
            ],
        }
        resources.append(role_binding)

        return resources

    def _build_configmap(self, namespace: str, spec: OculusSpec) -> Dict[str, Any]:
        """Build ConfigMap with Alloy configuration.
        
        Args:
            namespace: Kubernetes namespace
            spec: OculusPlatform specification
            
        Returns:
            ConfigMap manifest
        """
        labels = self._get_labels()
        
        # Generate River configuration
        config = self.renderer.render("config")

        return {
            "apiVersion": "v1",
            "kind": "ConfigMap",
            "metadata": {
                "name": "oculus-self-monitoring-config",
                "namespace": namespace,
                "labels": labels,
            },
            "data": {
                "config.river": config,
            },
        }

    def _build_deployment(self, namespace: str, spec: OculusSpec) -> Dict[str, Any]:
        """Build Deployment for Alloy.
        
        Args:
            namespace: Kubernetes namespace
            spec: OculusPlatform specification
            
        Returns:
            Deployment manifest
        """
        labels = self._get_labels()
        selector_labels = self._get_selector_labels()
        version = self._get_version(spec)
        replicas = self._get_replicas(spec)
        resources = self._get_resources(spec)

        return {
            "apiVersion": "apps/v1",
            "kind": "Deployment",
            "metadata": {
                "name": "oculus-self-monitoring",
                "namespace": namespace,
                "labels": labels,
            },
            "spec": {
                "replicas": replicas,
                "selector": {
                    "matchLabels": selector_labels,
                },
                "template": {
                    "metadata": {
                        "labels": {
                            **labels,
                            # Add prometheus scrape annotation
                            "prometheus.io/scrape": "true",
                        },
                        "annotations": {
                            "prometheus.io/scrape": "true",
                            "prometheus.io/port": "12345",
                            "prometheus.io/path": "/metrics",
                        },
                    },
                    "spec": {
                        "serviceAccountName": "oculus-self-monitoring",
                        "securityContext": {
                            "runAsNonRoot": True,
                            "runAsUser": 65534,
                            "fsGroup": 65534,
                        },
                        "containers": [
                            {
                                "name": "alloy",
                                "image": f"{self.IMAGE}:v{version}",
                                "args": [
                                    "run",
                                    "--server.http.listen-addr=0.0.0.0:12345",
                                    "--storage.path=/var/lib/alloy/data",
                                    "/etc/alloy/config.river",
                                ],
                                "env": [
                                    {
                                        "name": "NAMESPACE",
                                        "valueFrom": {
                                            "fieldRef": {
                                                "fieldPath": "metadata.namespace",
                                            },
                                        },
                                    },
                                ],
                                "ports": [
                                    {
                                        "name": "http",
                                        "containerPort": 12345,
                                        "protocol": "TCP",
                                    },
                                ],
                                "volumeMounts": [
                                    {
                                        "name": "config",
                                        "mountPath": "/etc/alloy",
                                        "readOnly": True,
                                    },
                                    {
                                        "name": "data",
                                        "mountPath": "/var/lib/alloy/data",
                                    },
                                ],
                                "resources": {
                                    "requests": {
                                        "cpu": resources.requests.cpu if resources.requests else "100m",
                                        "memory": resources.requests.memory if resources.requests else "256Mi",
                                    },
                                    "limits": {
                                        "cpu": resources.limits.cpu if resources.limits else "500m",
                                        "memory": resources.limits.memory if resources.limits else "512Mi",
                                    },
                                },
                                "livenessProbe": {
                                    "httpGet": {
                                        "path": "/-/healthy",
                                        "port": "http",
                                    },
                                    "initialDelaySeconds": 30,
                                    "periodSeconds": 30,
                                    "timeoutSeconds": 5,
                                    "failureThreshold": 3,
                                },
                                "readinessProbe": {
                                    "httpGet": {
                                        "path": "/-/ready",
                                        "port": "http",
                                    },
                                    "initialDelaySeconds": 10,
                                    "periodSeconds": 10,
                                    "timeoutSeconds": 5,
                                    "failureThreshold": 3,
                                },
                                "securityContext": {
                                    "allowPrivilegeEscalation": False,
                                    "readOnlyRootFilesystem": True,
                                    "capabilities": {
                                        "drop": ["ALL"],
                                    },
                                },
                            },
                        ],
                        "volumes": [
                            {
                                "name": "config",
                                "configMap": {
                                    "name": "oculus-self-monitoring-config",
                                },
                            },
                            {
                                "name": "data",
                                "emptyDir": {},
                            },
                        ],
                    },
                },
            },
        }

    def _build_service(self, namespace: str, spec: OculusSpec) -> Dict[str, Any]:
        """Build Service for Alloy metrics.
        
        Args:
            namespace: Kubernetes namespace
            spec: OculusPlatform specification
            
        Returns:
            Service manifest
        """
        labels = self._get_labels()
        selector_labels = self._get_selector_labels()

        return {
            "apiVersion": "v1",
            "kind": "Service",
            "metadata": {
                "name": "oculus-self-monitoring",
                "namespace": namespace,
                "labels": labels,
                "annotations": {
                    "prometheus.io/scrape": "true",
                    "prometheus.io/port": "12345",
                },
            },
            "spec": {
                "type": "ClusterIP",
                "ports": [
                    {
                        "name": "http",
                        "port": 12345,
                        "targetPort": "http",
                        "protocol": "TCP",
                    },
                ],
                "selector": selector_labels,
            },
        }
```

### 2. Update Builders __init__.py

**File**: `operator/oculus_operator/builders/__init__.py`

Add the AlloyBuilder export:

```python
from oculus_operator.builders.alloy_builder import AlloyBuilder

__all__ = [
    # ... existing exports ...
    "AlloyBuilder",
]
```

## Implementation Steps

1. **Create alloy_builder.py**
   - Implement AlloyBuilder class
   - Implement all resource generation methods

2. **Update __init__.py**
   - Export AlloyBuilder

3. **Test the builder**
   ```python
   from oculus_operator.models import OculusSpec, SelfMonitoringConfig
   from oculus_operator.builders.alloy_builder import AlloyBuilder
   
   spec = OculusSpec(
       namespace="test",
       storage={"s3": {"endpoint": "http://test:9000"}},
       gateway={"enabled": True},
       self_monitoring=SelfMonitoringConfig(enabled=True)
   )
   
   builder = AlloyBuilder()
   resources = builder.build_all("test", spec)
   
   for r in resources:
       print(f"{r['kind']}: {r['metadata']['name']}")
   ```

## Validation Checklist

- [ ] AlloyBuilder class created
- [ ] build_all() returns correct resources
- [ ] ServiceAccount has correct namespace
- [ ] Role is namespace-scoped (not ClusterRole)
- [ ] Role has minimal required permissions
- [ ] RoleBinding links SA to Role
- [ ] ConfigMap contains River configuration
- [ ] Deployment has correct spec:
  - [ ] ServiceAccountName set
  - [ ] Volume mounts correct
  - [ ] Probes configured
  - [ ] Resources set
  - [ ] Security context non-root
- [ ] Service exposes port 12345
- [ ] Labels are consistent across resources
- [ ] Returns empty list when disabled
- [ ] Returns empty list when gateway disabled

## Test Cases

### Test 1: All Resources Generated

```python
spec = OculusSpec(
    namespace="test",
    storage={"s3": {"endpoint": "http://test:9000"}},
    gateway={"enabled": True},
    self_monitoring={"enabled": True}
)

builder = AlloyBuilder()
resources = builder.build_all("test", spec)

kinds = [r["kind"] for r in resources]
assert "ServiceAccount" in kinds
assert "Role" in kinds
assert "RoleBinding" in kinds
assert "ConfigMap" in kinds
assert "Deployment" in kinds
assert "Service" in kinds
```

### Test 2: Disabled Returns Empty

```python
spec = OculusSpec(
    namespace="test",
    storage={"s3": {"endpoint": "http://test:9000"}},
    self_monitoring={"enabled": False}
)

builder = AlloyBuilder()
resources = builder.build_all("test", spec)

assert len(resources) == 0
```

### Test 3: Gateway Required

```python
spec = OculusSpec(
    namespace="test",
    storage={"s3": {"endpoint": "http://test:9000"}},
    gateway={"enabled": False},
    self_monitoring={"enabled": True}
)

builder = AlloyBuilder()
resources = builder.build_all("test", spec)

assert len(resources) == 0
```

### Test 4: Custom Resources

```python
spec = OculusSpec(
    namespace="test",
    storage={"s3": {"endpoint": "http://test:9000"}},
    gateway={"enabled": True},
    self_monitoring={
        "enabled": True,
        "resources": {
            "requests": {"cpu": "200m", "memory": "512Mi"},
            "limits": {"cpu": "1", "memory": "1Gi"}
        }
    }
)

builder = AlloyBuilder()
resources = builder.build_all("test", spec)

deployment = next(r for r in resources if r["kind"] == "Deployment")
container = deployment["spec"]["template"]["spec"]["containers"][0]

assert container["resources"]["requests"]["cpu"] == "200m"
assert container["resources"]["limits"]["memory"] == "1Gi"
```

## Common Issues and Solutions

### Issue: Role permissions insufficient
**Solution**: Ensure Role has pods, pods/log, services, endpoints, configmaps access

### Issue: ConfigMap not found
**Solution**: Ensure ConfigMap name matches volume reference in Deployment

### Issue: Pod fails to start
**Solution**: Check security context allows non-root and readOnlyRootFilesystem

### Issue: Metrics not scraped
**Solution**: Verify Service has prometheus.io annotations

## Next Steps

After completing this task:
1. Test resource generation
2. Validate resources can be applied to cluster
3. Proceed to next prompt: `05_integration_prompt.md`

## References

- Base builder: `operator/oculus_operator/builders/base.py`
- Example builder: `operator/oculus_operator/builders/` (any existing builder)
- Alloy documentation: https://grafana.com/docs/alloy/latest/

