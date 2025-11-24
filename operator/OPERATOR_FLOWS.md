# Oculus Operator - Operational Flows and Developer Guide

This document describes how the Oculus operator works, its operational flows, and provides instructions for operator developers.

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Operational Flows](#operational-flows)
3. [Resource Lifecycle Management](#resource-lifecycle-management)
4. [Developer Guide](#developer-guide)
5. [Troubleshooting](#troubleshooting)

## Architecture Overview

### Components

The Oculus operator consists of the following components:

```
┌─────────────────────────────────────────────────────────────┐
│                    Kubernetes API Server                     │
│  ┌──────────────────┐         ┌──────────────────┐       │
│  │ OculusPlatform CRD│         │    Tenant CRD    │       │
│  └────────┬──────────┘         └────────┬─────────┘       │
└───────────┼──────────────────────────────┼──────────────────┘
            │                              │
            │  Watch Events                 │
            │  (Create/Update/Delete)      │
            ▼                              ▼
┌─────────────────────────────────────────────────────────────┐
│              Oculus Operator (Kopf Framework)               │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              Event Handlers                          │  │
│  │  • @kopf.on.create                                   │  │
│  │  • @kopf.on.update                                   │  │
│  │  • @kopf.on.delete                                   │  │
│  │  • @kopf.on.validate (Webhooks)                      │  │
│  │  • @kopf.timer (Reconciliation)                      │  │
│  └──────────────────┬───────────────────────────────────┘  │
│                     │                                        │
│  ┌──────────────────▼───────────────────────────────────┐  │
│  │              Managers                                  │  │
│  │  • OculusDeploymentManager                            │  │
│  │    - Namespace management                             │  │
│  │    - Secret creation                                 │  │
│  │    - Manifest generation (dynamic)                    │  │
│  │    - Component status checking                        │  │
│  │  • TenantManager                                      │  │
│  │    - Tenant ConfigMap creation                        │  │
│  │    - Tenant status management                        │  │
│  └──────────────────┬───────────────────────────────────┘  │
│                     │                                        │
│  ┌──────────────────▼───────────────────────────────────┐  │
│  │              Models (Pydantic)                        │  │
│  │  • OculusSpec / OculusStatus                          │  │
│  │  • TenantSpec / TenantStatus                          │  │
│  │  • S3StorageConfig / ComponentS3Config                │  │
│  └───────────────────────────────────────────────────────┘  │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              Serialization Layer                       │  │
│  │  • from_crd_dict() - camelCase → snake_case           │  │
│  │  • to_crd_dict() - snake_case → camelCase             │  │
│  └───────────────────────────────────────────────────────┘  │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │         Manifest Generation (Dynamic)                  │  │
│  │  • ComponentBuilder - Orchestrates all builders       │  │
│  │  • Component Builders (Mimir, Loki, Tempo, etc.)     │  │
│  │  • Resource Generators (Deployment, Service, etc.)    │  │
│  │  • Configuration Templates                            │  │
│  │  • ResourceApplier - Applies to cluster                │  │
│  └───────────────────────────────────────────────────────┘  │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            │ Create/Update Resources
                            ▼
┌─────────────────────────────────────────────────────────────┐
│         Kubernetes Resources (Managed by Operator)          │
│  • Namespaces                                               │
│  • Secrets (S3 credentials, component-specific buckets)      │
│  • ConfigMaps (Component configurations, tenant configs)      │
│  • Deployments (Component microservices)                    │
│  • StatefulSets (Stateful components)                       │
│  • Services (Service discovery)                              │
│  • RBAC (ServiceAccounts, Roles, RoleBindings)              │
│  • HPAs (Horizontal Pod Autoscalers)                         │
└─────────────────────────────────────────────────────────────┘
```

### Key Technologies

- **Kopf**: Pythonic framework for building Kubernetes operators
- **Pydantic**: Data validation and serialization
- **Kubernetes Python Client**: API interactions
- **Prometheus Metrics**: Operator observability

## Operational Flows

### Flow 1: OculusPlatform Creation

```
┌─────────────┐
│   User      │
│  Creates    │
│ OculusPlatform│
└──────┬──────┘
       │
       │ kubectl apply -f oculus-platform.yaml
       ▼
┌─────────────────────────────────────┐
│   Kubernetes API Server             │
│   • Validates CRD schema            │
│   • Calls webhook (if configured)   │
└──────┬──────────────────────────────┘
       │
       │ Webhook Validation
       ▼
┌─────────────────────────────────────┐
│   @kopf.on.validate                 │
│   • Deserialize spec (camelCase)    │
│   • Validate with Pydantic          │
│   • Business logic validation       │
│     - Required fields               │
│     - Namespace format              │
│     - At least one component enabled│
└──────┬──────────────────────────────┘
       │
       │ Validation Passed
       ▼
┌─────────────────────────────────────┐
│   @kopf.on.create                   │
│   • Deserialize spec                │
│   • Call OculusDeploymentManager     │
└──────┬──────────────────────────────┘
       │
       │
       ▼
┌─────────────────────────────────────┐
│   OculusDeploymentManager            │
│   1. deploy_namespace()              │
│      • Check if namespace exists     │
│      • Create if not exists          │
│   2. deploy_secrets()                 │
│      • For each component (mimir,    │
│        loki, tempo):                 │
│        - Get component-specific      │
│          S3 config (if exists)       │
│        - Determine endpoint, region,  │
│          force_path_style            │
│        - Determine bucket name        │
│        - Create secret with:          │
│          * S3_ACCESS_KEY_ID          │
│          * S3_SECRET_ACCESS_KEY      │
│          * S3_ENDPOINT               │
│          * S3_REGION                 │
│          * S3_FORCE_PATH_STYLE       │
│          * MIMIR_BUCKET_NAME /       │
│            LOKI_BUCKET_NAME /        │
│            TEMPO_BUCKET_NAME         │
│   3. deploy_all_resources()           │
│      (if useDynamicGeneration: true) │
│      • ComponentBuilder.build_all()   │
│        - MimirBuilder                │
│        - LokiBuilder                 │
│        - TempoBuilder                │
│        - GrafanaBuilder              │
│        - ConsulBuilder               │
│        - MinIOBuilder                │
│      • ResourceApplier.apply_all()    │
│        - Create/Update Deployments    │
│        - Create/Update StatefulSets   │
│        - Create/Update Services      │
│        - Create/Update ConfigMaps     │
│        - Create/Update RBAC           │
│   4. deploy_hpas() (if configured)    │
│   5. get_overall_status()             │
│      • Check component deployments    │
│      • Determine phase                │
└──────┬──────────────────────────────┘
       │
       │ Return Status
       ▼
┌─────────────────────────────────────┐
│   Serialize Status (camelCase)        │
│   • Update CRD status field           │
│   • Record metrics                    │
└──────────────────────────────────────┘
```

### Flow 2: OculusPlatform Update

```
┌─────────────┐
│   User      │
│  Updates    │
│ OculusPlatform│
└──────┬──────┘
       │
       │ kubectl apply -f updated-platform.yaml
       ▼
┌─────────────────────────────────────┐
│   Kubernetes API Server              │
│   • Validates CRD schema             │
│   • Calls webhook                    │
└──────┬──────────────────────────────┘
       │
       │ Webhook Validation
       ▼
┌─────────────────────────────────────┐
│   @kopf.on.validate                 │
│   • Same validation as create        │
└──────┬──────────────────────────────┘
       │
       │ Validation Passed
       ▼
┌─────────────────────────────────────┐
│   @kopf.on.update                   │
│   • Deserialize new spec             │
│   • Call OculusDeploymentManager     │
└──────┬──────────────────────────────┘
       │
       │
       ▼
┌─────────────────────────────────────┐
│   OculusDeploymentManager            │
│   • Update namespace (if changed)    │
│   • Update secrets (if changed)       │
│   • deploy_all_resources()            │
│     (if useDynamicGeneration: true)  │
│     - Regenerate all resources        │
│     - Apply updates via patch         │
│     - Handles resource changes        │
│   • deploy_hpas() (if changed)       │
│   • Get updated status                │
└──────┬──────────────────────────────┘
       │
       │ Return Updated Status
       ▼
┌─────────────────────────────────────┐
│   Update CRD status field            │
│   • Record metrics                    │
└──────────────────────────────────────┘
```

### Flow 3: Manifest Generation (Dynamic)

```
┌─────────────────────────────────────┐
│   OculusDeploymentManager            │
│   deploy_all_resources()             │
└──────┬──────────────────────────────┘
       │
       │
       ▼
┌─────────────────────────────────────┐
│   ComponentBuilder.build_all()        │
│   • Orchestrates all component       │
│     builders                         │
│   • Builds in dependency order:      │
│     1. Consul                        │
│     2. MinIO (if enabled)            │
│     3. Mimir, Loki, Tempo            │
│     4. Grafana                       │
└──────┬──────────────────────────────┘
       │
       │ For each component
       ▼
┌─────────────────────────────────────┐
│   Component Builder                  │
│   (e.g., MimirBuilder)              │
│   build_all()                        │
│   • _build_rbac()                    │
│     - ServiceAccount                 │
│     - Role                           │
│     - RoleBinding                    │
│   • _build_distributor()             │
│     - ConfigMap                      │
│     - Deployment                     │
│     - Service                        │
│   • _build_ingester()                │
│     - ConfigMap                      │
│     - StatefulSet                    │
│     - Service                        │
│   • ... (other microservices)       │
└──────┬──────────────────────────────┘
       │
       │ Generate resources
       ▼
┌─────────────────────────────────────┐
│   Resource Generators                │
│   • ConfigMapGenerator               │
│     - Uses configuration templates   │
│     - Generates V1ConfigMap          │
│   • DeploymentGenerator              │
│     - Creates V1Deployment            │
│     - Sets replicas, containers      │
│   • StatefulSetGenerator             │
│     - Creates V1StatefulSet           │
│     - Adds PVCs                      │
│   • ServiceGenerator                 │
│     - Creates V1Service               │
│     - Sets selectors, ports          │
│   • RBACGenerator                     │
│     - Creates V1ServiceAccount       │
│     - Creates V1Role                 │
│     - Creates V1RoleBinding          │
└──────┬──────────────────────────────┘
       │
       │ Kubernetes client objects
       ▼
┌─────────────────────────────────────┐
│   ResourceApplier.apply_all()        │
│   • For each resource:               │
│     - Determine resource type        │
│     - Use appropriate API client      │
│     - Create if not exists           │
│     - Patch if exists                │
│   • Handle errors gracefully         │
│   • Return success/failure status    │
└──────┬──────────────────────────────┘
       │
       │ Resources applied
       ▼
┌─────────────────────────────────────┐
│   Kubernetes Cluster                 │
│   • Resources created/updated        │
│   • Pods scheduled and started        │
└──────────────────────────────────────┘
```

### Flow 4: Periodic Reconciliation (Timer)

```
┌─────────────────────────────────────┐
│   @kopf.timer (every 30 seconds)     │
│   • Read current spec                │
│   • Read current status              │
└──────┬──────────────────────────────┘
       │
       │
       ▼
┌─────────────────────────────────────┐
│   OculusDeploymentManager            │
│   get_overall_status()                │
│   • Check each enabled component:    │
│     - Query Deployment/StatefulSet   │
│     - Check ready_replicas vs         │
│       spec.replicas                  │
│     - Determine component status:    │
│       * Ready                         │
│       * PartiallyReady                │
│       * NotReady                      │
│       * NotDeployed                   │
│   • Determine overall phase:         │
│     - Ready (all components ready)   │
│     - PartiallyReady (some ready)    │
│     - Deploying (some not deployed)  │
│     - Pending (none ready)            │
└──────┬──────────────────────────────┘
       │
       │
       ▼
┌─────────────────────────────────────┐
│   Compare with Current Status         │
│   • If phase changed:                 │
│     - Update CRD status               │
│     - Record metrics                  │
│   • If no change:                     │
│     - Record "no_change" metric      │
└──────────────────────────────────────┘
```

### Flow 5: Tenant Creation

```
┌─────────────┐
│   User      │
│  Creates    │
│   Tenant    │
└──────┬──────┘
       │
       │ kubectl apply -f tenant.yaml
       ▼
┌─────────────────────────────────────┐
│   Kubernetes API Server              │
│   • Validates CRD schema             │
│   • Calls webhook                    │
└──────┬──────────────────────────────┘
       │
       │ Webhook Validation
       ▼
┌─────────────────────────────────────┐
│   @kopf.on.validate                 │
│   • Deserialize spec                 │
│   • Validate tenantId:               │
│     - Required                        │
│     - Format (DNS-1123)              │
│     - Not reserved                    │
└──────┬──────────────────────────────┘
       │
       │ Validation Passed
       ▼
┌─────────────────────────────────────┐
│   @kopf.on.create                   │
│   • Deserialize spec                 │
│   • Call TenantManager               │
└──────┬──────────────────────────────┘
       │
       │
       ▼
┌─────────────────────────────────────┐
│   TenantManager                      │
│   create_tenant_configmap()           │
│   • Create ConfigMap:                 │
│     - Name: tenant-{tenantId}-config │
│     - Data:                           │
│       * tenant_id                     │
│       * description                   │
│       * limits (JSON)                 │
│     - Labels:                         │
│       * app: oculus                   │
│       * component: tenant             │
│       * tenant-id: {tenantId}        │
│     - Annotations (from spec)         │
└──────┬──────────────────────────────┘
       │
       │ Return Status
       ▼
┌─────────────────────────────────────┐
│   TenantManager                      │
│   get_tenant_status()                 │
│   • Check ConfigMap existence          │
│   • Extract timestamps                │
│   • Return TenantStatus               │
└──────┬──────────────────────────────┘
       │
       │ Serialize Status
       ▼
┌─────────────────────────────────────┐
│   Update CRD status field             │
│   • Record metrics                    │
└──────────────────────────────────────┘
```

### Flow 6: Tenant Deletion

```
┌─────────────┐
│   User      │
│  Deletes    │
│   Tenant    │
└──────┬──────┘
       │
       │ kubectl delete tenant <name>
       ▼
┌─────────────────────────────────────┐
│   @kopf.on.delete                    │
│   • Deserialize spec                 │
│   • Call TenantManager                │
└──────┬──────────────────────────────┘
       │
       │
       ▼
┌─────────────────────────────────────┐
│   TenantManager                      │
│   delete_tenant_resources()           │
│   • Delete ConfigMap:                 │
│     - tenant-{tenantId}-config       │
│   • Handle 404 (already deleted)      │
└──────────────────────────────────────┘
```

## Resource Lifecycle Management

### OculusPlatform Lifecycle States

```
┌──────────┐
│ Pending  │  Initial state when resource is created
└────┬─────┘
     │
     │ Namespace created, secrets created
     ▼
┌──────────────┐
│  Deploying   │  Components are being deployed
└────┬─────────┘
     │
     │ Some components ready
     ▼
┌─────────────────┐
│ PartiallyReady  │  Some components are ready
└────┬────────────┘
     │
     │ All components ready
     ▼
┌──────────┐
│  Ready   │  All components are ready
└──────────┘
```

### Component Status States

- **Ready**: `ready_replicas == spec.replicas`
- **PartiallyReady**: `ready_replicas > 0 && ready_replicas < spec.replicas`
- **NotReady**: `ready_replicas == 0`
- **NotDeployed**: Component deployment not found (404)

### Tenant Lifecycle States

```
┌──────────┐
│ Pending  │  Initial state, ConfigMap not created yet
└────┬─────┘
     │
     │ ConfigMap created
     ▼
┌──────────┐
│  Active  │  ConfigMap exists and is valid
└──────────┘
```

## Developer Guide

### Adding a New Component

When using dynamic manifest generation (default), adding a new component requires:

1. **Create Component Builder** (`operator/src/oculus_operator/builders/new_component_builder.py`):
   ```python
   from .base import BaseComponentBuilder
   from ..models import OculusSpec
   
   class NewComponentBuilder(BaseComponentBuilder):
       def __init__(self):
           super().__init__('new_component')
           # Initialize generators
           
       def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
           if not self.is_enabled(spec):
               return []
           # Build all resources
           return resources
   ```

2. **Register Builder** (`operator/src/oculus_operator/builders/component_builder.py`):
   ```python
   from .new_component_builder import NewComponentBuilder
   
   class ComponentBuilder:
       def __init__(self):
           self.builders = {
               # ... existing builders ...
               'new_component': NewComponentBuilder(),
           }
   ```

3. **Update Models** (`operator/src/oculus_operator/models.py`):
   ```python
   class OculusSpec(BaseModel):
       # ... existing fields ...
       new_component: ComponentConfig = Field(
           default_factory=lambda: ComponentConfig(replicas=2),
           description="New component configuration"
       )
   ```

4. **Update CRD** (`operator/k8s/crd.yaml`):
   ```yaml
   spec:
     properties:
       # ... existing properties ...
       newComponent:
         type: object
         properties:
           enabled:
             type: boolean
             default: true
           replicas:
             type: integer
             minimum: 1
             maximum: 10
             default: 2
   ```

5. **Update Handler** (`operator/src/oculus_operator/oculus_handler.py`):
   ```python
   def get_overall_status(self, namespace: str, spec: OculusSpec) -> OculusStatus:
       # ... existing code ...
       if spec.new_component.enabled:
           components_status["new_component"] = self.get_component_status(
               namespace, "new-component"
           )
   ```

6. **Update Validation** (`operator/src/oculus_operator/handlers.py`):
   ```python
   @kopf.on.validate('oculus.io', 'v1', 'oculusplatforms')
   def validate_oculus_platform(spec: Dict[str, Any], ...):
       # ... existing validation ...
       enabled_components = [
           oculus_spec.mimir.enabled,
           oculus_spec.loki.enabled,
           oculus_spec.tempo.enabled,
           oculus_spec.grafana.enabled,
           oculus_spec.new_component.enabled  # Add this
       ]
   ```

For detailed instructions, see **[MANIFEST_GENERATION.md](MANIFEST_GENERATION.md#extending-the-system)**.

### Adding Per-Component S3 Configuration

The operator already supports per-component S3 buckets. To add a new component's bucket configuration:

1. **Update Models** (`operator/src/oculus_operator/models.py`):
   - The `ComponentS3Config` and `S3StorageConfig.components` already support dynamic components
   - No changes needed if using the existing structure

2. **Update Secret Creation** (`operator/src/oculus_operator/oculus_handler.py`):
   ```python
   def deploy_secrets(self, namespace: str, spec: OculusSpec) -> bool:
       # ... existing code ...
       components = ['mimir', 'loki', 'tempo', 'new_component']  # Add here
       
       # ... rest of the code handles it automatically ...
   ```

3. **Update Bucket Environment Variable Map**:
   ```python
   bucket_env_map = {
       'mimir': 'MIMIR_BUCKET_NAME',
       'loki': 'LOKI_BUCKET_NAME',
       'tempo': 'TEMPO_BUCKET_NAME',
       'new_component': 'NEW_COMPONENT_BUCKET_NAME'  # Add here
   }
   ```

4. **Update Component Builder** (if using dynamic generation):
   - The component builder should include the bucket name in environment variables
   - This is typically handled automatically by the base generators

### Adding Custom Validation

1. **Update Validation Handler** (`operator/src/oculus_operator/handlers.py`):
   ```python
   @kopf.on.validate('oculus.io', 'v1', 'oculusplatforms')
   def validate_oculus_platform(spec: Dict[str, Any], ...):
       # ... existing validation ...
       
       # Add custom validation
       if oculus_spec.storage.s3.endpoint.startswith("http://"):
           raise kopf.AdmissionError(
               "S3 endpoint must use HTTPS",
               code=400
           )
   ```

### Adding Status Fields

1. **Update Status Model** (`operator/src/oculus_operator/models.py`):
   ```python
   class OculusStatus(BaseModel):
       # ... existing fields ...
       new_field: Optional[str] = Field(None, description="New status field")
   ```

2. **Update CRD** (`operator/k8s/crd.yaml`):
   ```yaml
   status:
     properties:
       # ... existing properties ...
       newField:
         type: string
   ```

3. **Update Status Population** (`operator/src/oculus_operator/oculus_handler.py`):
   ```python
   def get_overall_status(self, namespace: str, spec: OculusSpec) -> OculusStatus:
       # ... existing code ...
       return OculusStatus(
           phase=phase,
           components=components_status,
           message=f"Platform status: {phase}",
           new_field="some value"  # Add here
       )
   ```

### Testing Changes Locally

1. **Run Operator Locally**:
   ```bash
   cd operator
   uv sync
   uv run python -m oculus_operator.main
   ```

2. **Apply Test Resources**:
   ```bash
   kubectl apply -f examples/crd/oculus-platform.yaml
   kubectl apply -f examples/crd/tenant.yaml
   ```

3. **Check Logs**:
   ```bash
   # Operator logs will show in the terminal where you ran it
   # Or check Kubernetes logs if running in cluster:
   kubectl logs -n oculus-operator deployment/oculus-operator -f
   ```

4. **Check Resource Status**:
   ```bash
   kubectl get oculusplatform -o yaml
   kubectl get tenants -o yaml
   ```

### Debugging Tips

1. **Enable Verbose Logging**:
   ```python
   # In main.py
   logging.basicConfig(
       level=logging.DEBUG,  # Change from INFO to DEBUG
       format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
   )
   ```

2. **Add Debug Logging**:
   ```python
   logger.debug(f"Processing spec: {spec}")
   logger.debug(f"Component config: {component_config}")
   ```

3. **Check Kubernetes Events**:
   ```bash
   kubectl describe oculusplatform <name>
   kubectl get events --sort-by='.lastTimestamp'
   ```

4. **Test Webhook Validation**:
   ```bash
   # Create invalid resource
   kubectl apply -f - <<EOF
   apiVersion: oculus.io/v1
   kind: OculusPlatform
   metadata:
     name: test-invalid
   spec:
     namespace: oculus
     storage:
       s3:
         endpoint: "s3.amazonaws.com"
         # Missing bucketName - should be rejected
   EOF
   ```

## Troubleshooting

### Common Issues

1. **Operator Not Starting**:
   - Check RBAC permissions
   - Check if CRDs are installed
   - Check operator logs

2. **Resources Not Being Created**:
   - Check if webhook validation is passing
   - Check operator logs for errors
   - Verify spec is valid

3. **Status Not Updating**:
   - Check if timer is running (every 30 seconds)
   - Verify component deployments exist
   - Check operator logs for errors

4. **Webhook Validation Failing**:
   - Check webhook service is running
   - Verify certificates are valid
   - Check webhook configuration

### Debugging Commands

```bash
# Check operator status
kubectl get pods -n oculus-operator

# View operator logs
kubectl logs -n oculus-operator deployment/oculus-operator -f

# Check CRDs
kubectl get crd | grep oculus

# Check webhook configuration
kubectl get validatingwebhookconfiguration | grep oculus

# Check resource status
kubectl get oculusplatform -o yaml
kubectl get tenants -o yaml

# Check events
kubectl get events --sort-by='.lastTimestamp' | grep oculus

# Check metrics
kubectl port-forward -n oculus-operator deployment/oculus-operator 9090:9090
curl http://localhost:9090/metrics
```

## Best Practices

1. **Always validate with Pydantic**: Use Pydantic models for all validation
2. **Idempotent operations**: All operations should be safe to retry
3. **Error handling**: Use `kopf.PermanentError` for unrecoverable errors
4. **Status updates**: Always update status after operations
5. **Metrics**: Record metrics for all operations
6. **Logging**: Log all important operations and errors
7. **Testing**: Test locally before deploying to cluster

