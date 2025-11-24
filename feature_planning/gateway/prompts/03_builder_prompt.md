# Agent Prompt: Create Gateway Builder

## Objective

Create the `GatewayBuilder` class that generates all Kubernetes resources needed for the Oculus Gateway component based on Traefik.

## Context

The Oculus operator uses builder classes to generate Kubernetes resources for each component. The gateway builder will follow the same pattern as existing builders (MimirBuilder, LokiBuilder, etc.) and generate:
- RBAC resources (ServiceAccount, Role, RoleBinding)
- ConfigMaps (static and dynamic Traefik configuration)
- Deployment
- Services (main service and metrics service)
- Ingress (optional)
- HPA (optional)

## Current State

- Existing builders: `operator/src/oculus_operator/builders/`
- Base builder class: `operator/src/oculus_operator/builders/base.py`
- Generator classes: `operator/src/oculus_operator/generators/`
- Models: `operator/src/oculus_operator/models.py`

## Task

Create `operator/src/oculus_operator/builders/gateway_builder.py` that implements the gateway builder.

## Requirements

### 1. Class Structure

```python
class GatewayBuilder(BaseComponentBuilder):
    """Builder for Gateway component resources."""
    
    def __init__(self):
        """Initialize Gateway builder."""
        super().__init__('gateway')
        # Initialize generators
        
    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        """Build all Gateway resources."""
        
    def _build_rbac(self, namespace: str, spec: OculusSpec) -> List[Any]:
        """Build RBAC resources."""
        
    def _build_static_config_map(self, namespace: str, spec: OculusSpec) -> Any:
        """Build static configuration ConfigMap."""
        
    def _build_dynamic_config_map(self, namespace: str, spec: OculusSpec) -> Any:
        """Build dynamic configuration ConfigMap."""
        
    def _build_deployment(self, namespace: str, spec: OculusSpec) -> Any:
        """Build Gateway Deployment."""
        
    def _build_service(self, namespace: str, spec: OculusSpec) -> Any:
        """Build main Gateway Service."""
        
    def _build_metrics_service(self, namespace: str, spec: OculusSpec) -> Any:
        """Build metrics Service."""
        
    def _build_ingress(self, namespace: str, spec: OculusSpec) -> Optional[Any]:
        """Build Ingress resource if enabled."""
        
    def _create_container(self, spec: OculusSpec) -> ContainerSpec:
        """Create container specification."""
        
    def _generate_static_config(self, spec: OculusSpec) -> str:
        """Generate Traefik static configuration YAML."""
        
    def _generate_dynamic_config(self, namespace: str, spec: OculusSpec) -> str:
        """Generate Traefik dynamic configuration YAML."""
```

### 2. Required Imports

```python
import logging
import yaml
from typing import List, Any, Dict, Optional
from oculus_operator.models import OculusSpec, ResourceConfig, ResourceRequests, ResourceLimits
from oculus_operator.builders.base import BaseComponentBuilder
from oculus_operator.generators import (
    ConfigMapGenerator,
    DeploymentGenerator,
    ServiceGenerator,
    IngressGenerator,
    ServiceAccountGenerator,
    RoleGenerator,
    RoleBindingGenerator,
)
from oculus_operator.k8s_models.configmap import ConfigMapSpec
from oculus_operator.k8s_models.deployment import DeploymentSpec, PodTemplateSpec
from oculus_operator.k8s_models.service import ServiceSpec, ServicePort
from oculus_operator.k8s_models.ingress import IngressSpec, IngressRule, IngressBackend
from oculus_operator.k8s_models.rbac import (
    ServiceAccountSpec,
    RoleSpec,
    PolicyRule,
    RoleBindingSpec,
    RoleRef,
    Subject,
)
from oculus_operator.k8s_models.base import (
    ContainerSpec,
    PortSpec,
    VolumeMountSpec,
    VolumeSpec,
    ConfigMapVolumeSource,
    SecretVolumeSource,
    SecurityContext,
)
```

### 3. Resource Generation Details

#### RBAC Resources

ServiceAccount: `oculus-gateway`
- Labels: `app: gateway, component: gateway`

Role: `oculus-gateway`
- Permissions:
  - ConfigMaps: get, list, watch
  - Secrets: get, list, watch
  - Services: get, list, watch

RoleBinding: `oculus-gateway`
- Links ServiceAccount to Role

#### Static Configuration ConfigMap

Name: `oculus-gateway-static-config`
Content: Traefik static configuration (YAML)
- EntryPoints: web (:8080), websecure (:8443), metrics (:9090)
- Providers: file provider (directory: /etc/traefik/dynamic)
- Metrics: Prometheus endpoint
- Logging: INFO level
- Access logs (if enabled)

#### Dynamic Configuration ConfigMap

Name: `oculus-gateway-dynamic-config`
Content: Traefik dynamic configuration (YAML)
- HTTP routers for each backend:
  - mimir-write: `/api/v1/push` → mimir-distributor:8080
  - mimir-query: `/prometheus/*` → mimir-query-frontend:8080
  - loki-write: `/loki/api/v1/push` → loki-distributor:8080
  - loki-query: `/loki/api/v1/query*` → loki-query-frontend:8080
  - tempo-write: `/api/v2/spans` → tempo-distributor:8080
  - tempo-query: `/api/traces/*` → tempo-query-frontend:8080
- Services (backends) with health checks
- Middlewares:
  - tenant-header (add X-Scope-OrgID)
  - compression (if enabled)
  - rate-limit (if enabled)

#### Deployment

Name: `oculus-gateway`
- Replicas: from spec (default 3)
- Container: traefik
- Image: from ImageManager
- Args:
  - `--configFile=/etc/traefik/traefik.yaml`
- Ports:
  - 8080 (web)
  - 8443 (websecure)
  - 9090 (metrics)
- Volume mounts:
  - /etc/traefik/traefik.yaml (static config)
  - /etc/traefik/dynamic (dynamic config)
  - /etc/traefik/certs (TLS certs, if mTLS enabled)
- Probes:
  - Readiness: GET /ping on port 8080
  - Liveness: GET /ping on port 8080
- Resources: from spec or defaults
- Security context: non-root user

#### Main Service

Name: `oculus-gateway`
- Type: from spec (default LoadBalancer)
- Ports:
  - 80 → 8080 (http)
  - 443 → 8443 (https)
- Selector: `app: gateway`
- Annotations: from spec

#### Metrics Service

Name: `oculus-gateway-metrics`
- Type: ClusterIP
- Port: 9090 → 9090
- Selector: `app: gateway`
- Labels: for ServiceMonitor

#### Ingress

Name: `oculus-gateway`
- Class: from spec (default nginx)
- Host: from spec
- TLS: from spec
- Rules: route all paths to gateway service
- Annotations: from spec

### 4. Configuration Generation

#### Static Config Structure

```yaml
entryPoints:
  web:
    address: ":8080"
  websecure:
    address: ":8443"
    http:
      tls: {}
  metrics:
    address: ":9090"

providers:
  file:
    directory: /etc/traefik/dynamic
    watch: true

metrics:
  prometheus:
    entryPoint: metrics
    addEntryPointsLabels: true
    addServicesLabels: true

log:
  level: INFO
  format: json

# Access log (conditional)
accessLog:
  format: json
```

#### Dynamic Config Structure

```yaml
http:
  routers:
    mimir-write:
      rule: "PathPrefix(`/api/v1/push`)"
      service: mimir-distributor
      entryPoints: [websecure]
    # ... more routers

  services:
    mimir-distributor:
      loadBalancer:
        servers:
          - url: "http://mimir-distributor.{namespace}.svc.cluster.local:8080"
        healthCheck:
          path: /ready
          interval: 10s
    # ... more services

  middlewares:
    tenant-header:
      headers:
        customRequestHeaders:
          X-Scope-OrgID: "{defaultTenant}"
    # ... more middlewares
```

### 5. mTLS Support

If `spec.gateway.mtls.enabled`:
1. Add volume mount for CA certificate
2. Add volume mount for server certificate
3. Update static config with TLS options:

```yaml
tls:
  options:
    default:
      clientAuth:
        caFiles:
          - /etc/traefik/certs/ca.crt
        clientAuthType: RequireAndVerifyClientCert
  certificates:
    - certFile: /etc/traefik/certs/tls.crt
      keyFile: /etc/traefik/certs/tls.key
```

## Implementation Steps

### Step 1: Create File and Basic Structure

1. Create `operator/src/oculus_operator/builders/gateway_builder.py`
2. Add imports
3. Create class extending BaseComponentBuilder
4. Initialize with component name 'gateway'
5. Initialize all generators in __init__

### Step 2: Implement build_all Method

```python
def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
    """Build all Gateway resources."""
    if not self.is_enabled(spec):
        self.logger.info("Gateway is disabled, skipping")
        return []
    
    resources = []
    
    # RBAC
    resources.extend(self._build_rbac(namespace, spec))
    
    # ConfigMaps
    resources.append(self._build_static_config_map(namespace, spec))
    resources.append(self._build_dynamic_config_map(namespace, spec))
    
    # Deployment
    resources.append(self._build_deployment(namespace, spec))
    
    # Services
    resources.append(self._build_service(namespace, spec))
    resources.append(self._build_metrics_service(namespace, spec))
    
    # Ingress (optional)
    if spec.gateway.ingress and spec.gateway.ingress.enabled:
        ingress = self._build_ingress(namespace, spec)
        if ingress:
            resources.append(ingress)
    
    self.logger.info(f"Built {len(resources)} Gateway resources")
    return resources
```

### Step 3: Implement RBAC Methods

Follow pattern from MimirBuilder._build_rbac():
- Create ServiceAccount
- Create Role with necessary permissions
- Create RoleBinding

### Step 4: Implement ConfigMap Methods

For static config:
- Generate YAML content with _generate_static_config()
- Create ConfigMapSpec
- Use ConfigMapGenerator to create resource

For dynamic config:
- Generate YAML content with _generate_dynamic_config()
- Include routing rules for all backends
- Create ConfigMapSpec
- Use ConfigMapGenerator to create resource

### Step 5: Implement Deployment Method

Follow pattern from MimirBuilder._build_deployment():
- Create container spec with _create_container()
- Create pod template
- Add volume mounts for configs
- Add volumes for ConfigMaps and Secrets (if mTLS)
- Set security context
- Create DeploymentSpec
- Use DeploymentGenerator

### Step 6: Implement Container Creation

```python
def _create_container(self, spec: OculusSpec) -> ContainerSpec:
    """Create Traefik container spec."""
    # Get resources from spec or use defaults
    resources = spec.gateway.resources or ResourceConfig(
        requests=ResourceRequests(cpu="200m", memory="256Mi"),
        limits=ResourceLimits(cpu="1000m", memory="512Mi"),
    )
    
    # Build volume mounts
    volume_mounts = [
        VolumeMountSpec(
            name="static-config",
            mount_path="/etc/traefik",
            read_only=True,
        ),
        VolumeMountSpec(
            name="dynamic-config",
            mount_path="/etc/traefik/dynamic",
            read_only=True,
        ),
    ]
    
    # Add TLS cert mounts if mTLS enabled
    if spec.gateway.mtls and spec.gateway.mtls.enabled:
        volume_mounts.append(
            VolumeMountSpec(
                name="tls-certs",
                mount_path="/etc/traefik/certs",
                read_only=True,
            )
        )
    
    return ContainerSpec(
        name="traefik",
        image=self.get_image(spec),
        args=["--configFile=/etc/traefik/traefik.yaml"],
        ports=[
            PortSpec(name="web", container_port=8080),
            PortSpec(name="websecure", container_port=8443),
            PortSpec(name="metrics", container_port=9090),
        ],
        volume_mounts=volume_mounts,
        resources=resources,
        image_pull_policy="IfNotPresent",
    )
```

### Step 7: Implement Service Methods

Main service:
- Type from spec.gateway.service.type
- Ports: 80→8080, 443→8443
- LoadBalancer annotations if applicable

Metrics service:
- Type: ClusterIP
- Port: 9090→9090
- Add label for ServiceMonitor

### Step 8: Implement Ingress Method

If ingress enabled:
- Use IngressGenerator
- Set host from spec
- Set TLS if enabled
- Add annotations from spec
- Route all paths to gateway service

### Step 9: Implement Config Generation

Static config:
- Build dict structure
- Convert to YAML string
- Include conditional sections (access log, mTLS)

Dynamic config:
- Build routers for each backend
- Build services with URLs and health checks
- Build middlewares
- Convert to YAML string
- Use namespace in service URLs

### Step 10: Test the Builder

```python
# Test script
from oculus_operator.models import OculusSpec
from oculus_operator.builders.gateway_builder import GatewayBuilder

spec = OculusSpec(
    namespace='oculus',
    storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
    gateway={'enabled': True, 'replicas': 3}
)

builder = GatewayBuilder()
resources = builder.build_all('oculus', spec)

print(f"Generated {len(resources)} resources:")
for r in resources:
    print(f"  - {r.kind}: {r.metadata.name}")
```

## Validation Checklist

- [ ] GatewayBuilder class created
- [ ] Extends BaseComponentBuilder
- [ ] All required methods implemented
- [ ] RBAC resources generated correctly
- [ ] ConfigMaps contain valid Traefik config
- [ ] Deployment uses correct image
- [ ] Container has proper volume mounts
- [ ] Services created with correct ports
- [ ] Ingress created when enabled
- [ ] mTLS configuration applied when enabled
- [ ] Resources have proper labels and selectors
- [ ] Follows existing builder patterns
- [ ] No syntax errors
- [ ] Can be imported and instantiated
- [ ] Generates resources without errors

## Testing Commands

```bash
# Test imports
cd operator/src
python3 -c "from oculus_operator.builders.gateway_builder import GatewayBuilder; print('Import OK')"

# Test resource generation
cd operator/src
python3 << 'EOF'
from oculus_operator.models import OculusSpec
from oculus_operator.builders.gateway_builder import GatewayBuilder
import yaml

spec = OculusSpec(
    namespace='test',
    storage={'s3': {'endpoint': 'http://test:9000', 'bucketName': 'test'}},
    gateway={'enabled': True, 'replicas': 2}
)

builder = GatewayBuilder()
resources = builder.build_all('test', spec)

for r in resources:
    print(f"--- {r.kind}: {r.metadata.name} ---")
    if r.kind == 'ConfigMap' and 'dynamic' in r.metadata.name:
        print(r.data.get('dynamic-config.yaml', 'No data'))
        print()
EOF
```

## Common Issues and Solutions

### Issue: Missing generator import
**Solution**: Check all generators are imported, add if missing

### Issue: YAML formatting issues
**Solution**: Use yaml.dump() with default_flow_style=False

### Issue: Volume mount paths not working
**Solution**: Ensure paths match between volumes and volumeMounts

### Issue: Service selector not matching pods
**Solution**: Verify labels in deployment match service selector

### Issue: Image not found
**Solution**: Update ImageManager with gateway/traefik image

## Expected Output

After completion:
1. GatewayBuilder can be instantiated
2. build_all() returns list of Kubernetes resources
3. Generated resources have proper structure
4. ConfigMaps contain valid YAML
5. Deployment references ConfigMaps correctly

## Next Steps

After completing this task:
1. Update ImageManager to include gateway
2. Update ComponentBuilder to include GatewayBuilder
3. Test resource generation
4. Proceed to next prompt: `04_config_template_prompt.md`

## References

- Example builder: `operator/src/oculus_operator/builders/mimir_builder.py`
- Base builder: `operator/src/oculus_operator/builders/base.py`
- Generators: `operator/src/oculus_operator/generators/`
- K8s models: `operator/src/oculus_operator/k8s_models/`
- Architecture: `feature_planning/gateway/ARCHITECTURE.md`
- Traefik docs: https://doc.traefik.io/traefik/

