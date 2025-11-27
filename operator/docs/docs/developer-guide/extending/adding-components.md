# Adding Components

Complete guide to adding new observability components to the Oculus Operator.

## Overview

This guide walks through adding a new component (Alertmanager) to the Oculus Operator, covering all necessary steps from model definition to testing.

---

## Prerequisites

- Understanding of [Project Structure](../project-structure.md)
- Familiarity with [CRD Specification](../crd-specification.md)
- Python and Kubernetes knowledge
- Development environment set up

---

## Step 1: Define the Component Model

Create a Pydantic model for the component configuration.

**File**: `operator/oculus_operator/models.py`

```python
class AlertmanagerConfig(ComponentConfig):
    """Alertmanager component configuration."""
    
    model_config = ConfigDict(populate_by_name=True)
    
    # Override defaults for Alertmanager
    replicas: int = Field(default=3, ge=1, le=5, description="Number of Alertmanager replicas")
    version: str = Field(default="0.26.0", description="Alertmanager image version")
    
    # Alertmanager-specific fields
    retention: str = Field(default="120h", description="Data retention period")
    cluster_peers: Optional[List[str]] = Field(
        None, 
        alias="clusterPeers",
        description="List of cluster peer addresses"
    )
    external_url: Optional[str] = Field(
        None,
        alias="externalUrl",
        description="External URL for Alertmanager UI"
    )
```

**Add to OculusSpec**:
```python
class OculusSpec(BaseModel):
    # ... existing fields ...
    
    alertmanager: Optional[AlertmanagerConfig] = Field(
        default_factory=lambda: AlertmanagerConfig(enabled=False),
        description="Alertmanager configuration"
    )
```

---

## Step 2: Create Configuration Generator

Generate component-specific configuration files.

**File**: `operator/oculus_operator/configs/alertmanager/config.py`

```python
from typing import Dict, Any, List, Optional

def generate_alertmanager_config(
    retention: str = "120h",
    external_url: Optional[str] = None,
    cluster_peers: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Generate Alertmanager configuration."""
    
    config = {
        'global': {
            'resolve_timeout': '5m',
        },
        'route': {
            'receiver': 'default',
            'group_by': ['alertname', 'cluster'],
            'group_wait': '30s',
            'group_interval': '5m',
            'repeat_interval': '12h',
        },
        'receivers': [
            {
                'name': 'default',
            }
        ],
    }
    
    if external_url:
        config['external_url'] = external_url
    
    return config

def generate_alertmanager_args(
    retention: str,
    cluster_peers: Optional[List[str]] = None,
) -> List[str]:
    """Generate Alertmanager command-line arguments."""
    
    args = [
        '--config.file=/etc/alertmanager/alertmanager.yml',
        '--storage.path=/alertmanager',
        f'--data.retention={retention}',
        '--web.listen-address=:9093',
    ]
    
    if cluster_peers:
        for peer in cluster_peers:
            args.append(f'--cluster.peer={peer}')
    
    return args
```

---

## Step 3: Create Component Builder

Implement the builder that generates Kubernetes resources.

**File**: `operator/oculus_operator/builders/alertmanager_builder.py`

```python
from typing import Dict, Any, Optional
from .base import BaseComponentBuilder
from ..models import AlertmanagerConfig
from ..configs.alertmanager.config import (
    generate_alertmanager_config,
    generate_alertmanager_args,
)
import yaml

class AlertmanagerBuilder(BaseComponentBuilder):
    """Builder for Alertmanager resources."""
    
    def __init__(
        self,
        config: AlertmanagerConfig,
        namespace: str,
        storage_config: Optional[Dict] = None,
    ):
        self.config = config
        self.namespace = namespace
        self.storage_config = storage_config or {}
        self.name = "alertmanager"
    
    def build_resources(self) -> Dict[str, Any]:
        """Generate all Alertmanager resources."""
        
        resources = {
            'configmap': self.build_configmap(),
            'service': self.build_service(),
        }
        
        # Use StatefulSet for Alertmanager (needs persistent storage)
        resources['statefulset'] = self.build_statefulset()
        
        # Add HPA if enabled
        if self.config.hpa and self.config.hpa.enabled:
            resources['hpa'] = self.build_hpa()
        
        return resources
    
    def build_configmap(self) -> Dict[str, Any]:
        """Generate ConfigMap with Alertmanager configuration."""
        
        config = generate_alertmanager_config(
            retention=self.config.retention,
            external_url=self.config.external_url,
            cluster_peers=self.config.cluster_peers,
        )
        
        return {
            'apiVersion': 'v1',
            'kind': 'ConfigMap',
            'metadata': {
                'name': f'{self.name}-config',
                'namespace': self.namespace,
                'labels': {
                    'app': self.name,
                    'component': 'alerting',
                },
            },
            'data': {
                'alertmanager.yml': yaml.dump(config),
            },
        }
    
    def build_statefulset(self) -> Dict[str, Any]:
        """Generate StatefulSet for Alertmanager."""
        
        args = generate_alertmanager_args(
            retention=self.config.retention,
            cluster_peers=self.config.cluster_peers,
        )
        
        return {
            'apiVersion': 'apps/v1',
            'kind': 'StatefulSet',
            'metadata': {
                'name': self.name,
                'namespace': self.namespace,
                'labels': {
                    'app': self.name,
                    'component': 'alerting',
                },
            },
            'spec': {
                'serviceName': self.name,
                'replicas': self.config.replicas,
                'selector': {
                    'matchLabels': {
                        'app': self.name,
                    },
                },
                'template': {
                    'metadata': {
                        'labels': {
                            'app': self.name,
                            'component': 'alerting',
                        },
                    },
                    'spec': {
                        'containers': [{
                            'name': 'alertmanager',
                            'image': f'prom/alertmanager:{self.config.version}',
                            'args': args,
                            'ports': [
                                {
                                    'name': 'http',
                                    'containerPort': 9093,
                                    'protocol': 'TCP',
                                },
                                {
                                    'name': 'cluster',
                                    'containerPort': 9094,
                                    'protocol': 'TCP',
                                },
                            ],
                            'volumeMounts': [
                                {
                                    'name': 'config',
                                    'mountPath': '/etc/alertmanager',
                                },
                                {
                                    'name': 'storage',
                                    'mountPath': '/alertmanager',
                                },
                            ],
                            'resources': self._build_resources(),
                        }],
                        'volumes': [
                            {
                                'name': 'config',
                                'configMap': {
                                    'name': f'{self.name}-config',
                                },
                            },
                        ],
                    },
                },
                'volumeClaimTemplates': [{
                    'metadata': {
                        'name': 'storage',
                    },
                    'spec': {
                        'accessModes': ['ReadWriteOnce'],
                        'resources': {
                            'requests': {
                                'storage': '10Gi',
                            },
                        },
                    },
                }],
            },
        }
    
    def build_service(self) -> Dict[str, Any]:
        """Generate Service for Alertmanager."""
        
        return {
            'apiVersion': 'v1',
            'kind': 'Service',
            'metadata': {
                'name': self.name,
                'namespace': self.namespace,
                'labels': {
                    'app': self.name,
                    'component': 'alerting',
                },
            },
            'spec': {
                'type': 'ClusterIP',
                'clusterIP': 'None',  # Headless service for StatefulSet
                'ports': [
                    {
                        'name': 'http',
                        'port': 9093,
                        'targetPort': 9093,
                        'protocol': 'TCP',
                    },
                    {
                        'name': 'cluster',
                        'port': 9094,
                        'targetPort': 9094,
                        'protocol': 'TCP',
                    },
                ],
                'selector': {
                    'app': self.name,
                },
            },
        }
    
    def _build_resources(self) -> Dict[str, Any]:
        """Build resource requests/limits."""
        
        resources = {}
        
        if self.config.resources:
            if self.config.resources.requests:
                resources['requests'] = {
                    'cpu': self.config.resources.requests.cpu,
                    'memory': self.config.resources.requests.memory,
                }
            if self.config.resources.limits:
                resources['limits'] = {
                    'cpu': self.config.resources.limits.cpu,
                    'memory': self.config.resources.limits.memory,
                }
        
        return resources
```

---

## Step 4: Update CRD Schema

Add the component to the CRD.

**File**: `helm/oculus-operator/templates/crd.yaml`

```yaml
spec:
  # ... existing spec fields ...
  
  alertmanager:
    type: object
    properties:
      enabled:
        type: boolean
        default: false
        description: "Enable Alertmanager for alert management"
      replicas:
        type: integer
        minimum: 1
        maximum: 5
        default: 3
        description: "Number of Alertmanager replicas"
      version:
        type: string
        default: "0.26.0"
        description: "Alertmanager image version"
      retention:
        type: string
        default: "120h"
        description: "Data retention period"
      clusterPeers:
        type: array
        items:
          type: string
        description: "List of cluster peer addresses for HA"
      externalUrl:
        type: string
        description: "External URL for Alertmanager UI"
      resources:
        # ... standard resource config ...
      hpa:
        # ... standard HPA config ...
```

---

## Step 5: Update Deployment Handler

Integrate the component into the deployment flow.

**File**: `operator/oculus_operator/oculus_handler.py`

```python
from .builders.alertmanager_builder import AlertmanagerBuilder

class OculusDeploymentManager:
    def deploy_platform(self, spec: OculusSpec):
        """Deploy the complete observability platform."""
        
        # ... existing deployment steps ...
        
        # Deploy Alertmanager if enabled
        if spec.alertmanager and spec.alertmanager.enabled:
            logger.info("Deploying Alertmanager...")
            self._deploy_alertmanager(spec.alertmanager)
    
    def _deploy_alertmanager(self, config: AlertmanagerConfig):
        """Deploy Alertmanager component."""
        
        builder = AlertmanagerBuilder(
            config=config,
            namespace=self.namespace,
            storage_config=self.storage_config,
        )
        
        resources = builder.build_resources()
        
        for resource_type, resource in resources.items():
            if resource:
                self.applier.apply(resource)
                logger.info(f"Applied Alertmanager {resource_type}")
```

---

## Step 6: Add Tests

### Unit Tests

**File**: `operator/tests/unit/test_alertmanager_builder.py`

```python
import pytest
from oculus_operator.builders.alertmanager_builder import AlertmanagerBuilder
from oculus_operator.models import AlertmanagerConfig

class TestAlertmanagerBuilder:
    def test_build_resources(self):
        """Test that all resources are generated."""
        config = AlertmanagerConfig(enabled=True, replicas=3)
        builder = AlertmanagerBuilder(config, "test-ns")
        
        resources = builder.build_resources()
        
        assert 'configmap' in resources
        assert 'statefulset' in resources
        assert 'service' in resources
    
    def test_statefulset_replicas(self):
        """Test that replicas are set correctly."""
        config = AlertmanagerConfig(enabled=True, replicas=5)
        builder = AlertmanagerBuilder(config, "test-ns")
        
        statefulset = builder.build_statefulset()
        
        assert statefulset['spec']['replicas'] == 5
    
    def test_service_type(self):
        """Test that service is headless for StatefulSet."""
        config = AlertmanagerConfig(enabled=True)
        builder = AlertmanagerBuilder(config, "test-ns")
        
        service = builder.build_service()
        
        assert service['spec']['clusterIP'] == 'None'
    
    def test_cluster_peers(self):
        """Test cluster peers configuration."""
        peers = ['alertmanager-0:9094', 'alertmanager-1:9094']
        config = AlertmanagerConfig(
            enabled=True,
            cluster_peers=peers,
        )
        builder = AlertmanagerBuilder(config, "test-ns")
        
        statefulset = builder.build_statefulset()
        args = statefulset['spec']['template']['spec']['containers'][0]['args']
        
        assert '--cluster.peer=alertmanager-0:9094' in args
        assert '--cluster.peer=alertmanager-1:9094' in args
```

### Integration Tests

**File**: `operator/tests/integration/test_alertmanager_deployment.py`

```python
import pytest
from oculus_operator.models import OculusSpec, AlertmanagerConfig
from oculus_operator.oculus_handler import OculusDeploymentManager

@pytest.mark.integration
class TestAlertmanagerDeployment:
    async def test_deploy_alertmanager(self, k8s_client, namespace):
        """Test Alertmanager deployment."""
        spec = OculusSpec(
            namespace=namespace,
            alertmanager=AlertmanagerConfig(
                enabled=True,
                replicas=3,
            ),
        )
        
        handler = OculusDeploymentManager(spec)
        await handler.deploy_platform()
        
        # Verify StatefulSet created
        sts = k8s_client.get_statefulset("alertmanager", namespace)
        assert sts is not None
        assert sts.spec.replicas == 3
        
        # Verify Service created
        svc = k8s_client.get_service("alertmanager", namespace)
        assert svc is not None
        assert svc.spec.cluster_ip == "None"  # Headless
        
        # Verify ConfigMap created
        cm = k8s_client.get_configmap("alertmanager-config", namespace)
        assert cm is not None
        assert 'alertmanager.yml' in cm.data
```

---

## Step 7: Update Documentation

### User Guide

**File**: `operator/docs/docs/user-guide/components/alertmanager.md`

```markdown
# Alertmanager

Alertmanager handles alerts from Prometheus and other sources.

## Configuration

```yaml
spec:
  alertmanager:
    enabled: true
    replicas: 3
    version: "0.26.0"
    retention: "120h"
```

## Clustering

For high availability, configure cluster peers:

```yaml
spec:
  alertmanager:
    enabled: true
    replicas: 3
    clusterPeers:
      - alertmanager-0.alertmanager:9094
      - alertmanager-1.alertmanager:9094
      - alertmanager-2.alertmanager:9094
```
```

### API Reference

**File**: `operator/docs/docs/api-reference/oculusplatform.md`

Add Alertmanager section with field documentation.

---

## Testing the Component

### Local Testing

```bash
# 1. Update CRD
kubectl apply -f helm/oculus-operator/templates/crd.yaml

# 2. Apply platform with Alertmanager
cat <<EOF | kubectl apply -f -
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-platform
spec:
  namespace: test
  alertmanager:
    enabled: true
    replicas: 3
EOF

# 3. Verify resources
kubectl get statefulset -n test alertmanager
kubectl get service -n test alertmanager
kubectl get configmap -n test alertmanager-config

# 4. Check pods
kubectl get pods -n test -l app=alertmanager

# 5. Test Alertmanager UI
kubectl port-forward -n test alertmanager-0 9093:9093
# Open http://localhost:9093
```

---

## Common Pitfalls

### 1. Forgetting to Update CRD

**Error**: Field not found when applying CRD  
**Solution**: Always update and apply CRD first

### 2. Wrong Resource Type

**Error**: Using Deployment instead of StatefulSet for stateful components  
**Solution**: Use StatefulSet for components needing persistent storage

### 3. Missing Volume Mounts

**Error**: Configuration not found  
**Solution**: Ensure ConfigMap is mounted correctly

### 4. Service Configuration

**Error**: Pods can't communicate  
**Solution**: Use headless service (clusterIP: None) for StatefulSets

---

## Next Steps

- [Custom Builders](custom-builders.md) - Advanced builder patterns
- [Custom Renderers](custom-renderers.md) - Implement custom rendering
- [Project Structure](../project-structure.md) - Code organization

---

## Checklist

Use this checklist when adding a component:

- [ ] Define Pydantic model
- [ ] Create configuration generator
- [ ] Create component builder
- [ ] Update CRD schema
- [ ] Update deployment handler
- [ ] Add unit tests
- [ ] Add integration tests
- [ ] Create user guide documentation
- [ ] Update API reference
- [ ] Test locally
- [ ] Create PR with documentation

