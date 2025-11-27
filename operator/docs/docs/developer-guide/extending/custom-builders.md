# Custom Builders

Guide to creating custom resource builders for the Oculus Operator.

## Overview

Builders are responsible for generating Kubernetes resources from component configurations. This guide explains how to create custom builders for special deployment patterns or complex resource generation.

---

## Builder Architecture

### BaseComponentBuilder

All builders extend `BaseComponentBuilder`:

```python
from abc import ABC, abstractmethod
from typing import Dict, Any

class BaseComponentBuilder(ABC):
    """Abstract base class for component builders."""
    
    @abstractmethod
    def build_resources(self) -> Dict[str, Any]:
        """Generate all resources for the component."""
        pass
    
    def build_configmap(self) -> Dict[str, Any]:
        """Generate ConfigMap resource."""
        pass
    
    def build_deployment(self) -> Dict[str, Any]:
        """Generate Deployment resource."""
        pass
    
    def build_service(self) -> Dict[str, Any]:
        """Generate Service resource."""
        pass
    
    def build_hpa(self) -> Dict[str, Any]:
        """Generate HorizontalPodAutoscaler resource."""
        pass
```

---

## Creating a Custom Builder

### Step 1: Define the Builder Class

```python
from typing import Dict, Any, Optional
from oculus_operator.builders.base import BaseComponentBuilder
from oculus_operator.models import ComponentConfig

class CustomBuilder(BaseComponentBuilder):
    """Custom builder for special component."""
    
    def __init__(
        self,
        config: ComponentConfig,
        namespace: str,
        **kwargs,
    ):
        self.config = config
        self.namespace = namespace
        self.name = "custom-component"
        # Store additional dependencies
        for key, value in kwargs.items():
            setattr(self, key, value)
    
    def build_resources(self) -> Dict[str, Any]:
        """Generate all resources."""
        resources = {}
        
        # Always include these
        resources['configmap'] = self.build_configmap()
        resources['deployment'] = self.build_deployment()
        resources['service'] = self.build_service()
        
        # Conditional resources
        if self.config.hpa and self.config.hpa.enabled:
            resources['hpa'] = self.build_hpa()
        
        # Custom resources
        resources['ingress'] = self.build_ingress()
        resources['pdb'] = self.build_pod_disruption_budget()
        
        return resources
```

### Step 2: Implement Resource Generation

```python
def build_configmap(self) -> Dict[str, Any]:
    """Generate ConfigMap with component configuration."""
    
    # Generate config content
    config_content = self._generate_config()
    
    return {
        'apiVersion': 'v1',
        'kind': 'ConfigMap',
        'metadata': {
            'name': f'{self.name}-config',
            'namespace': self.namespace,
            'labels': self._build_labels(),
            'annotations': self._build_annotations(),
        },
        'data': {
            'config.yaml': config_content,
        },
    }

def build_deployment(self) -> Dict[str, Any]:
    """Generate Deployment resource."""
    
    return {
        'apiVersion': 'apps/v1',
        'kind': 'Deployment',
        'metadata': {
            'name': self.name,
            'namespace': self.namespace,
            'labels': self._build_labels(),
        },
        'spec': {
            'replicas': self.config.replicas,
            'selector': {
                'matchLabels': self._build_selector_labels(),
            },
            'template': {
                'metadata': {
                    'labels': self._build_pod_labels(),
                    'annotations': self._build_pod_annotations(),
                },
                'spec': self._build_pod_spec(),
            },
        },
    }
```

---

## Advanced Builder Patterns

### Pattern 1: Multi-Container Builder

For components that need multiple containers:

```python
def _build_pod_spec(self) -> Dict[str, Any]:
    """Build pod spec with multiple containers."""
    
    return {
        'containers': [
            self._build_main_container(),
            self._build_sidecar_container(),
        ],
        'initContainers': [
            self._build_init_container(),
        ],
        'volumes': self._build_volumes(),
    }

def _build_main_container(self) -> Dict[str, Any]:
    """Build main application container."""
    return {
        'name': self.name,
        'image': f'{self.name}:{self.config.version}',
        'ports': self._build_ports(),
        'env': self._build_env_vars(),
        'volumeMounts': self._build_volume_mounts(),
        'resources': self._build_resources(),
        'livenessProbe': self._build_liveness_probe(),
        'readinessProbe': self._build_readiness_probe(),
    }

def _build_sidecar_container(self) -> Dict[str, Any]:
    """Build sidecar container (e.g., log collector)."""
    return {
        'name': f'{self.name}-sidecar',
        'image': 'fluent-bit:latest',
        'volumeMounts': [
            {
                'name': 'shared-logs',
                'mountPath': '/var/log/app',
            },
        ],
    }
```

### Pattern 2: StatefulSet Builder

For components needing persistent storage:

```python
def build_statefulset(self) -> Dict[str, Any]:
    """Generate StatefulSet instead of Deployment."""
    
    return {
        'apiVersion': 'apps/v1',
        'kind': 'StatefulSet',
        'metadata': {
            'name': self.name,
            'namespace': self.namespace,
        },
        'spec': {
            'serviceName': self.name,
            'replicas': self.config.replicas,
            'selector': {
                'matchLabels': self._build_selector_labels(),
            },
            'template': {
                'metadata': {
                    'labels': self._build_pod_labels(),
                },
                'spec': self._build_pod_spec(),
            },
            'volumeClaimTemplates': self._build_volume_claim_templates(),
        },
    }

def _build_volume_claim_templates(self) -> list:
    """Build PVC templates for StatefulSet."""
    return [{
        'metadata': {
            'name': 'data',
        },
        'spec': {
            'accessModes': ['ReadWriteOnce'],
            'resources': {
                'requests': {
                    'storage': '50Gi',
                },
            },
            'storageClassName': self.storage_class,
        },
    }]
```

### Pattern 3: DaemonSet Builder

For components that run on every node:

```python
def build_daemonset(self) -> Dict[str, Any]:
    """Generate DaemonSet for node-level components."""
    
    return {
        'apiVersion': 'apps/v1',
        'kind': 'DaemonSet',
        'metadata': {
            'name': self.name,
            'namespace': self.namespace,
        },
        'spec': {
            'selector': {
                'matchLabels': self._build_selector_labels(),
            },
            'template': {
                'metadata': {
                    'labels': self._build_pod_labels(),
                },
                'spec': {
                    'hostNetwork': True,
                    'hostPID': True,
                    'containers': [self._build_privileged_container()],
                    'tolerations': self._build_tolerations(),
                },
            },
        },
    }

def _build_privileged_container(self) -> Dict[str, Any]:
    """Build container with host access."""
    return {
        'name': self.name,
        'image': f'{self.name}:{self.config.version}',
        'securityContext': {
            'privileged': True,
        },
        'volumeMounts': [
            {
                'name': 'host-root',
                'mountPath': '/host',
                'readOnly': True,
            },
        ],
    }
```

### Pattern 4: Job Builder

For one-time or periodic tasks:

```python
def build_job(self) -> Dict[str, Any]:
    """Generate Job for one-time tasks."""
    
    return {
        'apiVersion': 'batch/v1',
        'kind': 'Job',
        'metadata': {
            'name': f'{self.name}-setup',
            'namespace': self.namespace,
        },
        'spec': {
            'template': {
                'spec': {
                    'containers': [{
                        'name': 'setup',
                        'image': f'{self.name}:{self.config.version}',
                        'command': ['setup.sh'],
                    }],
                    'restartPolicy': 'OnFailure',
                },
            },
            'backoffLimit': 3,
        },
    }

def build_cronjob(self) -> Dict[str, Any]:
    """Generate CronJob for periodic tasks."""
    
    return {
        'apiVersion': 'batch/v1',
        'kind': 'CronJob',
        'metadata': {
            'name': f'{self.name}-backup',
            'namespace': self.namespace,
        },
        'spec': {
            'schedule': '0 2 * * *',  # Daily at 2 AM
            'jobTemplate': {
                'spec': {
                    'template': {
                        'spec': {
                            'containers': [{
                                'name': 'backup',
                                'image': f'{self.name}:{self.config.version}',
                                'command': ['backup.sh'],
                            }],
                            'restartPolicy': 'OnFailure',
                        },
                    },
                },
            },
        },
    }
```

---

## Helper Methods

### Labels and Annotations

```python
def _build_labels(self) -> Dict[str, str]:
    """Build resource labels."""
    return {
        'app': self.name,
        'component': 'observability',
        'managed-by': 'oculus-operator',
        'version': self.config.version,
    }

def _build_selector_labels(self) -> Dict[str, str]:
    """Build selector labels (stable, don't change)."""
    return {
        'app': self.name,
    }

def _build_pod_labels(self) -> Dict[str, str]:
    """Build pod labels."""
    labels = self._build_labels()
    # Add pod-specific labels
    labels.update({
        'pod-template-hash': 'will-be-set-by-k8s',
    })
    return labels

def _build_annotations(self) -> Dict[str, str]:
    """Build resource annotations."""
    return {
        'oculus.io/managed': 'true',
        'oculus.io/component-version': self.config.version,
    }
```

### Resources

```python
def _build_resources(self) -> Dict[str, Any]:
    """Build resource requests and limits."""
    resources = {}
    
    if self.config.resources:
        if self.config.resources.requests:
            resources['requests'] = {
                'cpu': self.config.resources.requests.cpu or '100m',
                'memory': self.config.resources.requests.memory or '256Mi',
            }
        if self.config.resources.limits:
            resources['limits'] = {
                'cpu': self.config.resources.limits.cpu or '1',
                'memory': self.config.resources.limits.memory or '1Gi',
            }
    else:
        # Default resources
        resources = {
            'requests': {'cpu': '100m', 'memory': '256Mi'},
            'limits': {'cpu': '1', 'memory': '1Gi'},
        }
    
    return resources
```

### Probes

```python
def _build_liveness_probe(self) -> Dict[str, Any]:
    """Build liveness probe."""
    return {
        'httpGet': {
            'path': '/healthz',
            'port': 'http',
        },
        'initialDelaySeconds': 30,
        'periodSeconds': 10,
        'timeoutSeconds': 5,
        'failureThreshold': 3,
    }

def _build_readiness_probe(self) -> Dict[str, Any]:
    """Build readiness probe."""
    return {
        'httpGet': {
            'path': '/ready',
            'port': 'http',
        },
        'initialDelaySeconds': 10,
        'periodSeconds': 5,
        'timeoutSeconds': 3,
        'failureThreshold': 3,
    }
```

### Volumes

```python
def _build_volumes(self) -> list:
    """Build pod volumes."""
    volumes = [
        {
            'name': 'config',
            'configMap': {
                'name': f'{self.name}-config',
            },
        },
    ]
    
    # Add secrets
    if self.secrets:
        volumes.append({
            'name': 'secrets',
            'secret': {
                'secretName': f'{self.name}-secrets',
            },
        })
    
    # Add persistent volumes
    if self.persistence_enabled:
        volumes.append({
            'name': 'data',
            'persistentVolumeClaim': {
                'claimName': f'{self.name}-data',
            },
        })
    
    return volumes

def _build_volume_mounts(self) -> list:
    """Build container volume mounts."""
    mounts = [
        {
            'name': 'config',
            'mountPath': '/etc/config',
        },
    ]
    
    if self.secrets:
        mounts.append({
            'name': 'secrets',
            'mountPath': '/etc/secrets',
            'readOnly': True,
        })
    
    if self.persistence_enabled:
        mounts.append({
            'name': 'data',
            'mountPath': '/data',
        })
    
    return mounts
```

---

## Service Builder Patterns

### ClusterIP Service

```python
def build_service(self) -> Dict[str, Any]:
    """Build standard ClusterIP service."""
    return {
        'apiVersion': 'v1',
        'kind': 'Service',
        'metadata': {
            'name': self.name,
            'namespace': self.namespace,
            'labels': self._build_labels(),
        },
        'spec': {
            'type': 'ClusterIP',
            'ports': self._build_service_ports(),
            'selector': self._build_selector_labels(),
        },
    }
```

### Headless Service

```python
def build_headless_service(self) -> Dict[str, Any]:
    """Build headless service for StatefulSet."""
    return {
        'apiVersion': 'v1',
        'kind': 'Service',
        'metadata': {
            'name': self.name,
            'namespace': self.namespace,
        },
        'spec': {
            'clusterIP': 'None',  # Headless
            'ports': self._build_service_ports(),
            'selector': self._build_selector_labels(),
        },
    }
```

### LoadBalancer Service

```python
def build_loadbalancer_service(self) -> Dict[str, Any]:
    """Build LoadBalancer service for external access."""
    return {
        'apiVersion': 'v1',
        'kind': 'Service',
        'metadata': {
            'name': f'{self.name}-external',
            'namespace': self.namespace,
            'annotations': {
                'service.beta.kubernetes.io/aws-load-balancer-type': 'nlb',
            },
        },
        'spec': {
            'type': 'LoadBalancer',
            'ports': self._build_service_ports(),
            'selector': self._build_selector_labels(),
        },
    }
```

---

## Testing Custom Builders

### Unit Testing

```python
import pytest
from your_builder import CustomBuilder
from oculus_operator.models import ComponentConfig

class TestCustomBuilder:
    def test_build_all_resources(self):
        """Test that all expected resources are generated."""
        config = ComponentConfig(replicas=3)
        builder = CustomBuilder(config, "test-ns")
        
        resources = builder.build_resources()
        
        assert 'configmap' in resources
        assert 'deployment' in resources
        assert 'service' in resources
    
    def test_deployment_replicas(self):
        """Test replica count."""
        config = ComponentConfig(replicas=5)
        builder = CustomBuilder(config, "test-ns")
        
        deployment = builder.build_deployment()
        
        assert deployment['spec']['replicas'] == 5
    
    def test_hpa_conditional(self):
        """Test HPA is only created when enabled."""
        config_without_hpa = ComponentConfig(replicas=3)
        config_with_hpa = ComponentConfig(
            replicas=3,
            hpa={'enabled': True, 'minReplicas': 2, 'maxReplicas': 10}
        )
        
        builder_without = CustomBuilder(config_without_hpa, "test-ns")
        builder_with = CustomBuilder(config_with_hpa, "test-ns")
        
        assert 'hpa' not in builder_without.build_resources()
        assert 'hpa' in builder_with.build_resources()
```

---

## Best Practices

### 1. Builder Design

- ✅ Keep builders stateless
- ✅ Use dependency injection
- ✅ Make methods reusable
- ✅ Follow single responsibility principle
- ✅ Use helper methods for common patterns

### 2. Resource Generation

- ✅ Always set apiVersion and kind
- ✅ Use consistent labeling
- ✅ Add meaningful annotations
- ✅ Set resource requests/limits
- ✅ Add probes for health checks

### 3. Configuration

- ✅ Validate inputs in model
- ✅ Provide sensible defaults
- ✅ Use type hints
- ✅ Document all options
- ✅ Handle optional fields gracefully

### 4. Testing

- ✅ Test resource generation
- ✅ Test conditional resources
- ✅ Test edge cases
- ✅ Test validation
- ✅ Mock external dependencies

---

## Next Steps

- [Custom Renderers](custom-renderers.md) - Implement custom rendering
- [Adding Components](adding-components.md) - Complete component guide
- [Project Structure](../project-structure.md) - Code organization

