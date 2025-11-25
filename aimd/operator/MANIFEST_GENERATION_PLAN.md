# Plan: Dynamic Manifest Generation from Pydantic Models

## Executive Summary

This document outlines a plan to transition from static Kubernetes manifests in `k8s/` to dynamic manifest generation in the operator using Pydantic models. This will enable the operator to generate all Kubernetes resources on-the-fly based on the `OculusPlatform` CRD specification.

## Current State

### Static Manifests (`k8s/`)
- **Location**: `/k8s/` directory
- **Structure**: Individual YAML files for each resource
- **Components**: Mimir, Loki, Tempo, Grafana, Consul, MinIO
- **Resources per component**:
  - ConfigMaps (per microservice)
  - Deployments (distributor, querier, query-frontend)
  - StatefulSets (ingester, compactor, store-gateway)
  - Services (per microservice)
  - RBAC (ServiceAccounts, Roles, RoleBindings)

### Operator Current Behavior
- Updates existing resources (images, resources, namespaces)
- Creates namespaces and secrets
- Updates ConfigMaps with namespace-aware references
- Deploys HPAs
- **Does NOT**: Generate or deploy the base manifests

## Target State

### Dynamic Generation
- **All manifests generated from Pydantic models**
- **Single source of truth**: CRD spec + Pydantic models
- **No static YAML files** (or minimal templates)
- **Operator generates and applies** all resources

### Benefits
1. **Consistency**: All resources follow the same model
2. **Maintainability**: Changes in one place propagate everywhere
3. **Flexibility**: Easy to add new components or microservices
4. **Validation**: Pydantic ensures type safety and validation
5. **Namespace-aware**: Built-in namespace handling
6. **Version control**: All logic in code, not scattered YAML

## Architecture Overview

```
┌─────────────────┐
│  OculusPlatform │
│      CRD        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  OculusSpec     │
│  (Pydantic)     │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────┐
│  Manifest Generators            │
│  - DeploymentGenerator          │
│  - StatefulSetGenerator         │
│  - ServiceGenerator             │
│  - ConfigMapGenerator            │
│  - RBACGenerator                 │
└────────┬────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│  Kubernetes Resource Builders   │
│  (kubernetes.client models)     │
└────────┬────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│  Apply to Kubernetes Cluster   │
└─────────────────────────────────┘
```

## Implementation Plan

### Phase 1: Foundation - Pydantic Models for Kubernetes Resources

**Goal**: Create Pydantic models that represent Kubernetes resources

**Tasks**:
1. Create base models for common Kubernetes resources
2. Create component-specific models
3. Create microservice-specific models

**Files to Create**:
- `operator/src/oculus_operator/k8s_models/__init__.py`
- `operator/src/oculus_operator/k8s_models/base.py` - Base resource models
- `operator/src/oculus_operator/k8s_models/deployment.py` - Deployment models
- `operator/src/oculus_operator/k8s_models/statefulset.py` - StatefulSet models
- `operator/src/oculus_operator/k8s_models/service.py` - Service models
- `operator/src/oculus_operator/k8s_models/configmap.py` - ConfigMap models
- `operator/src/oculus_operator/k8s_models/rbac.py` - RBAC models

**Pydantic Models Needed**:
```python
# Base models
- ContainerSpec
- PodTemplateSpec
- ResourceRequirements
- ProbeSpec
- VolumeSpec
- EnvVarSpec

# Resource models
- DeploymentSpec
- StatefulSetSpec
- ServiceSpec
- ConfigMapSpec
- ServiceAccountSpec
- RoleSpec
- RoleBindingSpec

# Component-specific
- MimirMicroserviceSpec
- LokiMicroserviceSpec
- TempoMicroserviceSpec
- GrafanaSpec
- ConsulSpec
- MinIOSpec
```

### Phase 2: Manifest Generators

**Goal**: Create generators that build Kubernetes resources from Pydantic models

**Files to Create**:
- `operator/src/oculus_operator/generators/__init__.py`
- `operator/src/oculus_operator/generators/base.py` - Base generator
- `operator/src/oculus_operator/generators/deployment_generator.py`
- `operator/src/oculus_operator/generators/statefulset_generator.py`
- `operator/src/oculus_operator/generators/service_generator.py`
- `operator/src/oculus_operator/generators/configmap_generator.py`
- `operator/src/oculus_operator/generators/rbac_generator.py`
- `operator/src/oculus_operator/generators/component_generator.py` - Orchestrates all generators

**Generator Pattern**:
```python
class DeploymentGenerator:
    def generate(
        self,
        name: str,
        namespace: str,
        component_config: ComponentConfig,
        spec: OculusSpec
    ) -> client.V1Deployment:
        """Generate a Deployment from component config."""
        # Build container spec
        # Build pod template
        # Build deployment spec
        # Return V1Deployment
```

### Phase 3: Component-Specific Builders

**Goal**: Create builders for each component that generate all its microservices

**Files to Create**:
- `operator/src/oculus_operator/builders/__init__.py`
- `operator/src/oculus_operator/builders/mimir_builder.py`
- `operator/src/oculus_operator/builders/loki_builder.py`
- `operator/src/oculus_operator/builders/tempo_builder.py`
- `operator/src/oculus_operator/builders/grafana_builder.py`
- `operator/src/oculus_operator/builders/consul_builder.py`
- `operator/src/oculus_operator/builders/minio_builder.py`

**Builder Pattern**:
```python
class MimirBuilder:
    def build_all(self, namespace: str, spec: OculusSpec) -> List[K8sResource]:
        """Build all Mimir resources."""
        resources = []
        
        if spec.mimir.enabled:
            # Distributor
            resources.append(self._build_distributor(namespace, spec))
            # Ingester
            resources.append(self._build_ingester(namespace, spec))
            # Querier
            resources.append(self._build_querier(namespace, spec))
            # ... etc
        
        return resources
```

### Phase 4: Configuration Templates

**Goal**: Extract configuration templates from static ConfigMaps

**Files to Create**:
- `operator/src/oculus_operator/templates/__init__.py`
- `operator/src/oculus_operator/templates/mimir_config.py` - Mimir config templates
- `operator/src/oculus_operator/templates/loki_config.py` - Loki config templates
- `operator/src/oculus_operator/templates/tempo_config.py` - Tempo config templates
- `operator/src/oculus_operator/templates/grafana_config.py` - Grafana config templates
- `operator/src/oculus_operator/templates/consul_config.py` - Consul config templates

**Template Pattern**:
```python
class MimirConfigTemplate:
    @staticmethod
    def distributor_config(namespace: str, spec: OculusSpec) -> str:
        """Generate Mimir distributor configuration."""
        consul_host = f"consul.{namespace}.svc.cluster.local:8500"
        return f"""
target: distributor
server:
  http_listen_port: 8080
  grpc_listen_port: 9095
distributor:
  ring:
    kvstore:
      store: consul
      consul:
        host: {consul_host}
# ... etc
"""
```

### Phase 5: Integration with Operator

**Goal**: Integrate manifest generation into operator handlers

**Files to Modify**:
- `operator/src/oculus_operator/oculus_handler.py` - Add manifest generation
- `operator/src/oculus_operator/handlers.py` - Update to use generators

**Integration Pattern**:
```python
class OculusDeploymentManager:
    def deploy_all_resources(self, namespace: str, spec: OculusSpec) -> bool:
        """Generate and deploy all resources."""
        # Build all resources
        builder = ComponentBuilder()
        resources = builder.build_all(namespace, spec)
        
        # Apply to cluster
        for resource in resources:
            self._apply_resource(resource)
```

### Phase 6: Migration Strategy

**Goal**: Migrate from static manifests to dynamic generation

**Approach**:
1. **Parallel Mode**: Generate manifests but don't apply yet
2. **Validation**: Compare generated vs static manifests
3. **Gradual Rollout**: Enable for one component at a time
4. **Full Migration**: Remove static manifests once validated

## Detailed Component Breakdown

### Mimir Resources

**Microservices**:
1. **Distributor** (Deployment)
   - ConfigMap: `mimir-distributor-config`
   - Service: `mimir-distributor`
   - HPA: If enabled

2. **Ingester** (StatefulSet)
   - ConfigMap: `mimir-ingester-config`
   - Service: `mimir-ingester`
   - No HPA (StatefulSet)

3. **Querier** (Deployment)
   - ConfigMap: `mimir-querier-config`
   - Service: `mimir-querier`
   - HPA: If enabled

4. **Query Frontend** (Deployment)
   - ConfigMap: `mimir-query-frontend-config`
   - Service: `mimir-query-frontend`
   - HPA: If enabled

5. **Store Gateway** (StatefulSet)
   - ConfigMap: `mimir-store-gateway-config`
   - Service: `mimir-store-gateway`
   - No HPA (StatefulSet)

6. **Compactor** (StatefulSet)
   - ConfigMap: `mimir-compactor-config`
   - Service: `mimir-compactor`
   - No HPA (StatefulSet)

**Shared Resources**:
- ServiceAccount: `mimir`
- Role: `mimir`
- RoleBinding: `mimir`

### Loki Resources

**Microservices**:
1. **Distributor** (Deployment)
2. **Ingester** (StatefulSet)
3. **Querier** (Deployment)
4. **Query Frontend** (Deployment)
5. **Compactor** (StatefulSet)

**Shared Resources**:
- ServiceAccount: `loki`
- Role: `loki`
- RoleBinding: `loki`

### Tempo Resources

**Microservices**:
1. **Distributor** (Deployment)
2. **Ingester** (StatefulSet)
3. **Querier** (Deployment)
4. **Compactor** (StatefulSet)

**Shared Resources**:
- ServiceAccount: `tempo`
- Role: `tempo`
- RoleBinding: `tempo`

### Grafana Resources

**Resources**:
1. **Grafana** (Deployment)
2. ConfigMap: `grafana-config`
3. Service: `grafana`
4. Ingress: `grafana` (optional)
5. ServiceAccount: `grafana`
6. Role: `grafana`
7. RoleBinding: `grafana`

### Consul Resources

**Resources**:
1. **Consul** (StatefulSet)
2. ConfigMap: `consul-config`
3. Service: `consul`
4. ServiceAccount: `consul`
5. Role: `consul`
6. RoleBinding: `consul`

### MinIO Resources

**Resources**:
1. **MinIO** (StatefulSet)
2. ConfigMap: `minio-config`
3. Service: `minio`
4. Job: `minio-create-buckets`
5. ServiceAccount: `minio`
6. Role: `minio`
7. RoleBinding: `minio`

## Data Flow

```
OculusPlatform CRD
    │
    ├─> OculusSpec (Pydantic)
    │       │
    │       ├─> ComponentConfig (mimir, loki, tempo, etc.)
    │       │       ├─> resources
    │       │       ├─> hpa
    │       │       └─> version
    │       │
    │       └─> StorageConfig
    │       └─> MultitenancyConfig
    │
    └─> ComponentBuilder
            │
            ├─> MimirBuilder
            │       ├─> DeploymentGenerator (distributor, querier, query-frontend)
            │       ├─> StatefulSetGenerator (ingester, store-gateway, compactor)
            │       ├─> ServiceGenerator (all microservices)
            │       ├─> ConfigMapGenerator (all configs)
            │       └─> RBACGenerator (serviceaccount, role, rolebinding)
            │
            ├─> LokiBuilder
            │       └─> (similar structure)
            │
            └─> ... (other components)
```

## Implementation Details

### 1. Pydantic Models Structure

```python
# Base models
class ContainerSpec(BaseModel):
    name: str
    image: str
    args: List[str] = []
    env: List[EnvVarSpec] = []
    resources: Optional[ResourceConfig] = None
    ports: List[PortSpec] = []
    volume_mounts: List[VolumeMountSpec] = []
    probes: Optional[ProbeConfig] = None

class PodTemplateSpec(BaseModel):
    containers: List[ContainerSpec]
    service_account: Optional[str] = None
    security_context: Optional[SecurityContext] = None
    volumes: List[VolumeSpec] = []

class DeploymentSpec(BaseModel):
    name: str
    namespace: str
    replicas: int
    selector: Dict[str, str]
    template: PodTemplateSpec
    labels: Dict[str, str] = {}
```

### 2. Generator Interface

```python
class BaseGenerator(ABC):
    @abstractmethod
    def generate(
        self,
        name: str,
        namespace: str,
        component_config: ComponentConfig,
        spec: OculusSpec
    ) -> Any:  # Returns kubernetes.client resource
        pass
```

### 3. Configuration Template System

```python
class ConfigTemplate(ABC):
    @abstractmethod
    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render configuration as YAML string."""
        pass
```

### 4. Resource Application

```python
class ResourceApplier:
    def apply(self, resource: Any) -> bool:
        """Apply a Kubernetes resource to the cluster."""
        # Determine resource type
        # Use appropriate API client
        # Create or update
        pass
```

## Testing Strategy

### Unit Tests
- Test each generator independently
- Test Pydantic model validation
- Test configuration template rendering
- Test resource builders

### Integration Tests
- Test full component generation
- Test resource application
- Test namespace handling
- Test version/image updates

### Comparison Tests
- Generate manifests from models
- Compare with static manifests
- Ensure parity

## Migration Path

### Step 1: Create Models and Generators (No Changes to Operator)
- Build all Pydantic models
- Build all generators
- Test generation matches static manifests

### Step 2: Add Generation to Operator (Feature Flag)
- Add `use_dynamic_generation` flag to CRD
- When enabled, generate manifests
- Still apply static manifests as fallback

### Step 3: Validate Generated Manifests
- Run in test environment
- Compare behavior
- Fix any discrepancies

### Step 4: Enable by Default
- Make dynamic generation default
- Keep static manifests as backup

### Step 5: Remove Static Manifests
- Once fully validated
- Remove `k8s/` directory
- Update documentation

## Challenges and Solutions

### Challenge 1: Configuration Complexity
**Problem**: ConfigMaps contain complex YAML configurations
**Solution**: Use template system with parameter substitution

### Challenge 2: StatefulSet Persistence
**Problem**: StatefulSets need volume claims
**Solution**: Generate PVC specs in StatefulSet generator

### Challenge 3: Service Discovery
**Problem**: Services need correct selectors
**Solution**: Use consistent labeling strategy

### Challenge 4: RBAC Complexity
**Problem**: Roles and RoleBindings are complex
**Solution**: Create RBAC templates per component

### Challenge 5: Backward Compatibility
**Problem**: Existing deployments use static manifests
**Solution**: Gradual migration with feature flag

## Success Criteria

1. ✅ All static manifests can be generated from models
2. ✅ Generated manifests match static manifests (functionally)
3. ✅ Operator successfully deploys using generated manifests
4. ✅ All features work (resources, HPA, versions, namespaces)
5. ✅ Performance is acceptable (generation time < 1s)
6. ✅ Code is maintainable and well-tested

## Timeline Estimate

- **Phase 1**: 2-3 days (Pydantic models)
- **Phase 2**: 3-4 days (Generators)
- **Phase 3**: 4-5 days (Component builders)
- **Phase 4**: 2-3 days (Config templates)
- **Phase 5**: 2-3 days (Integration)
- **Phase 6**: 3-4 days (Testing and migration)

**Total**: ~16-22 days

## Next Steps

1. Review and approve this plan
2. Create detailed task breakdown
3. Assign implementation tasks
4. Begin Phase 1 implementation

