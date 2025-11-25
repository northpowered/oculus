# Manifest Generation System

This document provides a comprehensive guide to the Oculus operator's dynamic manifest generation system. The operator generates all Kubernetes resources on-the-fly from the `OculusPlatform` CRD specification using Pydantic models and component builders.

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [How It Works](#how-it-works)
4. [Component Builders](#component-builders)
5. [Resource Generators](#resource-generators)
6. [Configuration Templates](#configuration-templates)
7. [Extending the System](#extending-the-system)
8. [Troubleshooting](#troubleshooting)
9. [Migration Guide](#migration-guide)

## Overview

The manifest generation system eliminates the need for static Kubernetes YAML manifests. Instead, all resources are generated dynamically from:

- **OculusPlatform CRD**: User-defined platform configuration
- **Pydantic Models**: Type-safe data structures
- **Component Builders**: Component-specific resource generators
- **Resource Generators**: Kubernetes resource creators

### Key Benefits

- ✅ **Single Source of Truth**: CRD spec is the only configuration needed
- ✅ **Type Safety**: Pydantic ensures valid configurations at runtime
- ✅ **Namespace Flexibility**: Built-in namespace handling for all resources
- ✅ **Consistency**: All resources follow the same patterns and conventions
- ✅ **Maintainability**: Changes in one place propagate everywhere
- ✅ **Version Control**: All logic in code, easier to review and test

## Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│              OculusPlatform CRD                              │
│  (User-defined platform configuration)                      │
└──────────────────────┬────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              OculusSpec (Pydantic Model)                     │
│  • Validates CRD spec                                        │
│  • Converts camelCase → snake_case                          │
│  • Type checking and validation                             │
└──────────────────────┬────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              ComponentBuilder (Orchestrator)                │
│  • Coordinates all component builders                       │
│  • Builds resources in dependency order                     │
│  • Handles errors gracefully                                │
└──────────────────────┬────────────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
        ▼              ▼              ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ MimirBuilder │ │ LokiBuilder  │ │ TempoBuilder │
│              │ │              │ │              │
│ • Distributor│ │ • Distributor│ │ • Distributor│
│ • Ingester   │ │ • Ingester   │ │ • Ingester   │
│ • Querier    │ │ • Querier    │ │ • Querier    │
│ • QueryFront │ │ • QueryFront │ │ • Compactor  │
│ • StoreGW    │ │ • Compactor  │ │              │
│ • Compactor  │ │              │ │              │
└──────┬───────┘ └──────┬───────┘ └──────┬───────┘
       │                │                │
       └────────────────┼────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│              Resource Generators                            │
│  • DeploymentGenerator                                      │
│  • StatefulSetGenerator                                     │
│  • ServiceGenerator                                         │
│  • ConfigMapGenerator                                       │
│  • RBACGenerator (ServiceAccount, Role, RoleBinding)        │
└──────────────────────┬────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              Kubernetes Client Objects                       │
│  • V1Deployment                                             │
│  • V1StatefulSet                                           │
│  • V1Service                                               │
│  • V1ConfigMap                                             │
│  • V1ServiceAccount                                        │
│  • V1Role / V1RoleBinding                                  │
└──────────────────────┬────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              ResourceApplier                                │
│  • Applies resources to Kubernetes cluster                  │
│  • Handles create/update logic                             │
│  • Manages resource dependencies                            │
└─────────────────────────────────────────────────────────────┘
```

### Component Flow

```
OculusPlatform CRD
    │
    ├─> OculusSpec (Pydantic)
    │       │
    │       ├─> ComponentConfig (mimir, loki, tempo, etc.)
    │       │       ├─> enabled: bool
    │       │       ├─> replicas: int
    │       │       ├─> version: str
    │       │       ├─> resources: ResourceConfig
    │       │       └─> hpa: HPAConfig
    │       │
    │       ├─> StorageConfig
    │       │       ├─> s3.endpoint
    │       │       ├─> s3.bucketName
    │       │       └─> components (per-component buckets)
    │       │
    │       └─> MultitenancyConfig
    │
    └─> ComponentBuilder.build_all()
            │
            ├─> MimirBuilder.build_all()
            │       ├─> _build_rbac() → ServiceAccount, Role, RoleBinding
            │       ├─> _build_distributor() → Deployment, Service, ConfigMap
            │       ├─> _build_ingester() → StatefulSet, Service, ConfigMap
            │       ├─> _build_querier() → Deployment, Service, ConfigMap
            │       ├─> _build_query_frontend() → Deployment, Service, ConfigMap
            │       ├─> _build_store_gateway() → StatefulSet, Service, ConfigMap
            │       └─> _build_compactor() → StatefulSet, Service, ConfigMap
            │
            ├─> LokiBuilder.build_all()
            │       └─> (similar structure)
            │
            └─> ... (other components)
```

## How It Works

### Step-by-Step Process

1. **User Creates/Updates OculusPlatform CRD**
   ```yaml
   apiVersion: oculus.io/v1
   kind: OculusPlatform
   metadata:
     name: oculus-prod
   spec:
     useDynamicGeneration: true
     namespace: oculus-production
     storage:
       s3:
         endpoint: s3.amazonaws.com
         bucketName: oculus-prod-data
     mimir:
       enabled: true
       replicas: 3
       version: "2.15.0"
   ```

2. **Operator Handler Receives Event**
   - `@kopf.on.create` or `@kopf.on.update` handler is triggered
   - CRD spec is deserialized from camelCase to snake_case
   - Validated using Pydantic `OculusSpec` model

3. **Component Builder Orchestration**
   - `ComponentBuilder.build_all()` is called
   - Builds resources in dependency order:
     1. Consul (if needed)
     2. MinIO (if enabled)
     3. Mimir, Loki, Tempo (observability components)
     4. Grafana (visualization)

4. **Component-Specific Building**
   - Each component builder (e.g., `MimirBuilder`) generates all its resources
   - For each microservice:
     - RBAC resources (ServiceAccount, Role, RoleBinding)
     - ConfigMap with component configuration
     - Deployment or StatefulSet
     - Service for discovery

5. **Resource Generation**
   - Generators create Kubernetes client objects:
     - `DeploymentGenerator` → `V1Deployment`
     - `StatefulSetGenerator` → `V1StatefulSet`
     - `ServiceGenerator` → `V1Service`
     - `ConfigMapGenerator` → `V1ConfigMap`
     - `RBACGenerator` → `V1ServiceAccount`, `V1Role`, `V1RoleBinding`

6. **Resource Application**
   - `ResourceApplier.apply_all()` applies all resources
   - Uses Kubernetes API clients to create or update resources
   - Handles errors gracefully (continues if some resources fail)

7. **HPA Deployment** (if configured)
   - HPAs are deployed separately after base resources
   - Only for Deployment resources (not StatefulSets)

### Code Flow Example

```python
# In handlers.py
@kopf.on.create('oculus.io', 'v1', 'oculusplatforms')
def oculus_platform_handler(spec: Dict[str, Any], ...):
    oculus_spec = from_crd_dict(OculusSpec, spec)
    
    if oculus_spec.use_dynamic_generation:
        # Deploy all resources using dynamic generation
        oculus_manager.deploy_all_resources(
            oculus_spec.namespace, oculus_spec
        )

# In oculus_handler.py
def deploy_all_resources(self, namespace: str, spec: OculusSpec) -> bool:
    # Build all resources from spec
    component_builder = ComponentBuilder()
    resources = component_builder.build_all(namespace, spec)
    
    # Apply all resources
    results = self.resource_applier.apply_all(resources)
    return all(results.values())
```

## Component Builders

Each component has a dedicated builder that generates all its Kubernetes resources.

### MimirBuilder

Generates resources for Mimir microservices:

- **Distributor** (Deployment)
  - ConfigMap: `mimir-distributor-config`
  - Service: `mimir-distributor`
  - Deployment: `mimir-distributor`

- **Ingester** (StatefulSet)
  - ConfigMap: `mimir-ingester-config`
  - Service: `mimir-ingester`
  - StatefulSet: `mimir-ingester`

- **Querier** (Deployment)
  - ConfigMap: `mimir-querier-config`
  - Service: `mimir-querier`
  - Deployment: `mimir-querier`

- **Query Frontend** (Deployment)
  - ConfigMap: `mimir-query-frontend-config`
  - Service: `mimir-query-frontend`
  - Deployment: `mimir-query-frontend`

- **Store Gateway** (StatefulSet)
  - ConfigMap: `mimir-store-gateway-config`
  - Service: `mimir-store-gateway`
  - StatefulSet: `mimir-store-gateway`

- **Compactor** (StatefulSet)
  - ConfigMap: `mimir-compactor-config`
  - Service: `mimir-compactor`
  - StatefulSet: `mimir-compactor`

- **Shared RBAC**
  - ServiceAccount: `mimir`
  - Role: `mimir`
  - RoleBinding: `mimir`

### LokiBuilder

Similar structure to MimirBuilder, generates:
- Distributor (Deployment)
- Ingester (StatefulSet)
- Querier (Deployment)
- Query Frontend (Deployment)
- Compactor (StatefulSet)
- Shared RBAC

### TempoBuilder

Generates:
- Distributor (Deployment)
- Ingester (StatefulSet)
- Querier (Deployment)
- Compactor (StatefulSet)
- Shared RBAC

### GrafanaBuilder

Generates:
- Grafana Deployment
- ConfigMap: `grafana-config`
- Service: `grafana`
- Ingress: `grafana` (optional)
- RBAC resources

### ConsulBuilder

Generates:
- Consul StatefulSet
- ConfigMap: `consul-config`
- Service: `consul`
- RBAC resources

### MinIOBuilder

Generates:
- MinIO StatefulSet
- ConfigMap: `minio-config`
- Service: `minio`
- Job: `minio-create-buckets`
- RBAC resources

## Resource Generators

Generators convert Pydantic models and component configurations into Kubernetes client objects.

### DeploymentGenerator

Creates `V1Deployment` objects with:
- Container specifications (image, args, env, resources)
- Pod template (containers, service account, volumes)
- Replica count
- Labels and selectors
- Probes (liveness, readiness)

**Example:**
```python
deployment = deployment_gen.generate(
    name="mimir-distributor",
    namespace="oculus",
    component_config=spec.mimir,
    spec=spec,
    target="distributor",
    args=["-target=distributor", "-config.file=/etc/mimir/mimir.yaml"]
)
```

### StatefulSetGenerator

Creates `V1StatefulSet` objects with:
- Similar to Deployment, but with:
  - Persistent volume claims
  - Ordered pod management
  - Stable network identities

### ServiceGenerator

Creates `V1Service` objects with:
- Service type (ClusterIP, NodePort, LoadBalancer)
- Port mappings
- Selectors matching pod labels
- Session affinity (if needed)

### ConfigMapGenerator

Creates `V1ConfigMap` objects with:
- Component configuration YAML/JSON
- Generated from configuration templates
- Namespace-aware service references

### RBACGenerator

Creates RBAC resources:
- `V1ServiceAccount`
- `V1Role` (with permissions)
- `V1RoleBinding` (binding role to service account)

## Configuration Templates

Configuration templates generate component-specific configuration files that are stored in ConfigMaps.

### MimirConfigTemplate

Generates Mimir configuration YAML with:
- Server settings (ports, addresses)
- Consul integration
- S3 storage configuration
- Multitenancy settings
- Component-specific settings (distributor, ingester, etc.)

**Example:**
```python
config = MimirConfigTemplate.distributor_config(
    namespace="oculus",
    spec=spec
)
# Returns YAML string for distributor configuration
```

### LokiConfigTemplate

Generates Loki configuration YAML with:
- Server settings
- Consul integration
- S3 storage configuration
- Schema configuration
- Component-specific settings

### TempoConfigTemplate

Generates Tempo configuration YAML with:
- Server settings
- Consul integration
- S3 storage configuration
- Component-specific settings

### GrafanaConfigTemplate

Generates Grafana configuration with:
- Server settings
- Data source configurations (Mimir, Loki, Tempo)
- Authentication settings
- Dashboard provisioning

### ConsulConfigTemplate

Generates Consul configuration JSON with:
- Server settings
- Bootstrap configuration
- ACL settings (if enabled)

## Extending the System

### Adding a New Component

To add a new component to the manifest generation system:

1. **Create Component Builder**

   Create `operator/src/oculus_operator/builders/new_component_builder.py`:

   ```python
   from .base import BaseComponentBuilder
   from ..models import OculusSpec
   from ..generators.configmap_generator import ConfigMapGenerator
   from ..generators.deployment_generator import DeploymentGenerator
   from ..generators.service_generator import ServiceGenerator
   from ..generators.rbac_generator import RBACGenerator

   class NewComponentBuilder(BaseComponentBuilder):
       def __init__(self):
           super().__init__('new_component')
           self.configmap_gen = ConfigMapGenerator()
           self.deployment_gen = DeploymentGenerator()
           self.service_gen = ServiceGenerator()
           self.rbac_gen = RBACGenerator()

       def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
           if not self.is_enabled(spec):
               return []

           resources = []

           # Build RBAC resources
           resources.extend(self._build_rbac(namespace, spec))

           # Build main deployment
           resources.extend(self._build_main(namespace, spec))

           return resources

       def _build_rbac(self, namespace: str, spec: OculusSpec) -> List[Any]:
           """Build RBAC resources."""
           resources = []
           
           # ServiceAccount
           sa = self.rbac_gen.generate_service_account(
               name="new-component",
               namespace=namespace
           )
           resources.append(sa)

           # Role
           role = self.rbac_gen.generate_role(
               name="new-component",
               namespace=namespace,
               rules=[
                   {
                       "apiGroups": [""],
                       "resources": ["configmaps"],
                       "verbs": ["get", "list", "watch"]
                   }
               ]
           )
           resources.append(role)

           # RoleBinding
           rb = self.rbac_gen.generate_role_binding(
               name="new-component",
               namespace=namespace,
               role_ref="new-component",
               service_account="new-component"
           )
           resources.append(rb)

           return resources

       def _build_main(self, namespace: str, spec: OculusSpec) -> List[Any]:
           """Build main deployment resources."""
           resources = []
           component_config = getattr(spec, 'new_component')

           # ConfigMap
           config = NewComponentConfigTemplate.main_config(namespace, spec)
           cm = self.configmap_gen.generate(
               name="new-component-config",
               namespace=namespace,
               data={"config.yaml": config}
           )
           resources.append(cm)

           # Deployment
           deployment = self.deployment_gen.generate(
               name="new-component",
               namespace=namespace,
               component_config=component_config,
               spec=spec,
               target="new-component",
               args=["-config.file=/etc/new-component/config.yaml"]
           )
           resources.append(deployment)

           # Service
           service = self.service_gen.generate(
               name="new-component",
               namespace=namespace,
               selector={"app": "new-component"},
               ports=[{"name": "http", "port": 8080, "targetPort": 8080}]
           )
           resources.append(service)

           return resources
   ```

2. **Register Builder in ComponentBuilder**

   Update `operator/src/oculus_operator/builders/component_builder.py`:

   ```python
   from .new_component_builder import NewComponentBuilder

   class ComponentBuilder:
       def __init__(self):
           self.builders = {
               'mimir': MimirBuilder(),
               'loki': LokiBuilder(),
               # ... existing builders ...
               'new_component': NewComponentBuilder(),
           }
   ```

3. **Add Component Config to Models**

   Update `operator/src/oculus_operator/models.py`:

   ```python
   class OculusSpec(BaseModel):
       # ... existing fields ...
       new_component: ComponentConfig = Field(
           default_factory=lambda: ComponentConfig(
               replicas=2,
               version="1.0.0"
           ),
           description="New component configuration"
       )
   ```

4. **Create Configuration Template**

   Create `operator/src/oculus_operator/templates/new_component_config.py`:

   ```python
   class NewComponentConfigTemplate:
       @staticmethod
       def main_config(namespace: str, spec: OculusSpec) -> str:
           """Generate new component configuration."""
           consul_host = f"consul.{namespace}.svc.cluster.local:8500"
           return f"""
   server:
     http_listen_port: 8080
   
   storage:
     backend: s3
     s3:
       endpoint: {spec.storage.s3.endpoint}
       bucket: {spec.storage.s3.bucket_name}
   
   consul:
     host: {consul_host}
   """
   ```

5. **Update CRD**

   Update `operator/k8s/crd.yaml` to include the new component in the spec.

### Adding a New Microservice to Existing Component

To add a new microservice to an existing component (e.g., add a new Mimir microservice):

1. **Add Build Method to Component Builder**

   ```python
   def _build_new_microservice(self, namespace: str, spec: OculusSpec) -> List[Any]:
       """Build new microservice resources."""
       resources = []
       component_config = spec.mimir

       # ConfigMap
       config = MimirConfigTemplate.new_microservice_config(namespace, spec)
       cm = self.configmap_gen.generate(
           name="mimir-new-microservice-config",
           namespace=namespace,
           data={"mimir.yaml": config}
       )
       resources.append(cm)

       # Deployment or StatefulSet
       deployment = self.deployment_gen.generate(
           name="mimir-new-microservice",
           namespace=namespace,
           component_config=component_config,
           spec=spec,
           target="new-microservice",
           args=["-target=new-microservice", "-config.file=/etc/mimir/mimir.yaml"]
       )
       resources.append(deployment)

       # Service
       service = self.service_gen.generate(
           name="mimir-new-microservice",
           namespace=namespace,
           selector={"app": "mimir", "component": "new-microservice"},
           ports=[{"name": "http", "port": 8080}]
       )
       resources.append(service)

       return resources
   ```

2. **Call Build Method in build_all()**

   ```python
   def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
       # ... existing code ...
       resources.extend(self._build_new_microservice(namespace, spec))
       return resources
   ```

3. **Add Configuration Template Method**

   ```python
   @staticmethod
   def new_microservice_config(namespace: str, spec: OculusSpec) -> str:
       """Generate configuration for new microservice."""
       # ... configuration generation ...
   ```

### Adding a New Resource Type

To add support for a new Kubernetes resource type:

1. **Create Generator**

   Create `operator/src/oculus_operator/generators/new_resource_generator.py`:

   ```python
   from .base import BaseGenerator
   from kubernetes import client

   class NewResourceGenerator(BaseGenerator):
       def generate(
           self,
           name: str,
           namespace: str,
           # ... other parameters ...
       ) -> client.V1NewResource:
           """Generate new resource."""
           return client.V1NewResource(
               api_version="v1",
               kind="NewResource",
               metadata=client.V1ObjectMeta(
                   name=name,
                   namespace=namespace,
                   labels=self._get_labels(name)
               ),
               spec=client.V1NewResourceSpec(
                   # ... spec fields ...
               )
           )
   ```

2. **Add to ResourceApplier**

   Update `operator/src/oculus_operator/resource_applier.py`:

   ```python
   def apply(self, resource: Any) -> bool:
       # ... existing code ...
       elif isinstance(resource, client.V1NewResource):
           return self._apply_new_resource(resource, namespace, name)
   ```

3. **Implement Apply Method**

   ```python
   def _apply_new_resource(
       self,
       resource: client.V1NewResource,
       namespace: str,
       name: str
   ) -> bool:
       """Apply new resource to cluster."""
       try:
           # Use appropriate API client
           api = client.NewResourceV1Api()
           try:
               api.create_namespaced_new_resource(namespace, resource)
               logger.info(f"Created NewResource {name}")
           except ApiException as e:
               if e.status == 409:  # Already exists
                   api.patch_namespaced_new_resource(name, namespace, resource)
                   logger.info(f"Updated NewResource {name}")
               else:
                   raise
           return True
       except Exception as e:
           logger.error(f"Error applying NewResource: {e}")
           return False
   ```

## Troubleshooting

### Resources Not Being Created

**Symptoms:**
- OculusPlatform status shows "Deploying" but resources don't appear
- Operator logs show "Failed to deploy resources"

**Diagnosis:**
```bash
# Check operator logs
kubectl logs -n oculus-operator deployment/oculus-operator | grep "deploy_all_resources"

# Check if dynamic generation is enabled
kubectl get oculusplatform <name> -o yaml | grep useDynamicGeneration

# Check resource generation
kubectl logs -n oculus-operator deployment/oculus-operator | grep "Generated"
```

**Solutions:**
1. Verify `useDynamicGeneration: true` in CRD
2. Check operator logs for Pydantic validation errors
3. Verify component is enabled in spec
4. Check RBAC permissions for operator

### Generation Errors

**Symptoms:**
- Operator logs show "Error building X resources"
- Pydantic validation errors

**Diagnosis:**
```bash
# Check for Pydantic validation errors
kubectl logs -n oculus-operator deployment/oculus-operator | grep "Error"

# Check component builder errors
kubectl logs -n oculus-operator deployment/oculus-operator | grep "Error building"

# Check specific component
kubectl logs -n oculus-operator deployment/oculus-operator | grep "MimirBuilder"
```

**Solutions:**
1. Verify CRD spec is valid (check required fields)
2. Check Pydantic model validation errors
3. Verify component configuration (replicas, version, etc.)
4. Check configuration template generation

### Resource Application Failures

**Symptoms:**
- Resources generated but not applied
- Partial resource creation

**Diagnosis:**
```bash
# Check resource applier logs
kubectl logs -n oculus-operator deployment/oculus-operator | grep "apply"

# Check for API errors
kubectl logs -n oculus-operator deployment/oculus-operator | grep "ApiException"

# Check resource status
kubectl get all -n <namespace>
```

**Solutions:**
1. Check RBAC permissions for operator
2. Verify namespace exists
3. Check for resource conflicts
4. Verify resource specifications are valid

### Configuration Template Errors

**Symptoms:**
- ConfigMaps created but with incorrect content
- Components fail to start due to config errors

**Diagnosis:**
```bash
# Check ConfigMap content
kubectl get configmap <name> -n <namespace> -o yaml

# Check component logs
kubectl logs -n <namespace> deployment/<component> | grep "config"
```

**Solutions:**
1. Verify configuration template generation
2. Check template parameters (namespace, spec values)
3. Validate generated YAML/JSON syntax
4. Check component-specific configuration requirements

### Performance Issues

**Symptoms:**
- Slow resource generation
- Operator timeouts

**Diagnosis:**
```bash
# Check generation time
kubectl logs -n oculus-operator deployment/oculus-operator | grep "Generated"

# Check resource count
kubectl get all -n <namespace> | wc -l
```

**Solutions:**
1. Optimize configuration template generation
2. Consider caching for frequently generated resources
3. Check for unnecessary resource regeneration
4. Profile component builder performance

## Migration Guide

### From Static Manifests to Dynamic Generation

If you're currently using static manifests and want to migrate to dynamic generation:

1. **Backup Current State**
   ```bash
   # Export current resources
   kubectl get all -n <namespace> -o yaml > backup.yaml
   kubectl get configmaps -n <namespace> -o yaml >> backup.yaml
   ```

2. **Test Dynamic Generation**
   ```bash
   # Create test platform
   kubectl apply -f - <<EOF
   apiVersion: oculus.io/v1
   kind: OculusPlatform
   metadata:
     name: oculus-test
   spec:
     useDynamicGeneration: true
     namespace: oculus-test
     # ... your configuration ...
   EOF
   ```

3. **Verify Resources**
   ```bash
   # Check all resources are created
   kubectl get all -n oculus-test
   kubectl get configmaps -n oculus-test
   kubectl get statefulsets -n oculus-test
   kubectl get deployments -n oculus-test
   ```

4. **Compare with Static Manifests**
   ```bash
   # Export generated resources
   kubectl get deployment mimir-distributor -n oculus-test -o yaml > generated.yaml
   
   # Compare with static manifest (if available)
   diff generated.yaml k8s/mimir/distributor-deployment.yaml
   ```

5. **Migrate Production**
   ```bash
   # Update production CRD
   kubectl patch oculusplatform <name> --type merge -p '{"spec":{"useDynamicGeneration":true}}'
   
   # Monitor migration
   kubectl logs -n oculus-operator deployment/oculus-operator -f
   ```

6. **Cleanup Static Manifests** (optional)
   - Once validated, static manifests in `k8s/` can be removed
   - Keep as backup during initial migration period

### From Dynamic Generation to Legacy Mode

If you need to revert to static manifests:

1. **Set useDynamicGeneration to false**
   ```bash
   kubectl patch oculusplatform <name> --type merge -p '{"spec":{"useDynamicGeneration":false}}'
   ```

2. **Ensure Static Manifests Exist**
   - Verify static manifests are available in `k8s/` directory
   - Operator will use legacy approach

3. **Monitor Operator Logs**
   ```bash
   kubectl logs -n oculus-operator deployment/oculus-operator | grep "legacy"
   ```

## Best Practices

1. **Always Use Dynamic Generation for New Deployments**
   - Dynamic generation is the recommended approach
   - Provides better maintainability and consistency

2. **Test Before Production**
   - Always test in non-production environment first
   - Verify all resources are created correctly

3. **Monitor Operator Logs**
   - Watch logs during initial deployment
   - Check for generation or application errors

4. **Version Control**
   - Keep CRD specs in version control
   - Track changes to component configurations

5. **Gradual Migration**
   - Migrate existing deployments one at a time
   - Keep static manifests as backup during migration

6. **Document Customizations**
   - Document any custom component configurations
   - Keep track of component-specific settings

## Additional Resources

- **[OPERATOR_FLOWS.md](OPERATOR_FLOWS.md)**: Detailed operational flows including manifest generation
- **[DYNAMIC_GENERATION.md](DYNAMIC_GENERATION.md)**: Quick overview of dynamic generation
- **[README.md](README.md)**: Operator overview and usage guide

