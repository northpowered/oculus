# Architecture

High-level architecture and design of the Oculus Operator.

## System Overview

The Oculus Operator follows the Kubernetes operator pattern, watching custom resources and reconciling the desired state with the actual state.

```mermaid
graph TD
    subgraph "User Input"
        User[User/CI] -->|kubectl apply| CRD[OculusPlatform CRD]
    end
    
    subgraph "Kubernetes Cluster"
        API[Kubernetes API Server]
        CRD -->|Stored in| API
    end
    
    subgraph "Oculus Operator Pod"
        Kopf[Kopf Framework]
        Handlers[Event Handlers]
        Manager[DeploymentManager]
        Builders[Component Builders]
        Generators[Resource Generators]
        Renderers[Config Renderers]
        
        API -->|Watch Events| Kopf
        Kopf -->|Trigger| Handlers
        Handlers -->|Validate| Models[Pydantic Models]
        Handlers -->|Orchestrate| Manager
        Manager -->|Build Components| Builders
        Builders -->|Generate Resources| Generators
        Builders -->|Render Configs| Renderers
    end
    
    subgraph "Deployed Resources"
        NS[Namespaces]
        Secrets[Secrets]
        Configs[ConfigMaps]
        Deploys[Deployments/StatefulSets]
        Services[Services]
        Ingress[Ingresses]
        HPA[HPAs]
    end
    
    Generators -->|Create/Update| NS
    Generators -->|Create/Update| Secrets
    Renderers -->|Create/Update| Configs
    Generators -->|Create/Update| Deploys
    Generators -->|Create/Update| Services
    Generators -->|Create/Update| Ingress
    Manager -->|Create/Update| HPA
    
    style Kopf fill:#bbf
    style Handlers fill:#bfb
    style Manager fill:#fbf
    style Builders fill:#fbb
```

## Core Components

### 1. Kopf Framework

[Kopf](https://kopf.readthedocs.io/) provides the operator foundation:

- **Event Loop**: Watches Kubernetes resources
- **Handler Registration**: Decorators for event handlers
- **Status Management**: Updates resource status
- **Error Handling**: Retry logic and error reporting
- **Authentication**: Uses in-cluster or kubeconfig

### 2. Event Handlers

Located in `handlers.py`, these respond to CRD events:

```python
@kopf.on.validate('oculus.io', 'v1', 'oculusplatforms')
def validate_oculus_platform(spec, name, namespace, **kwargs):
    """Webhook validation before create/update"""

@kopf.on.create('oculus.io', 'v1', 'oculusplatforms')
def create_platform_handler(spec, name, namespace, **kwargs):
    """Handle platform creation"""

@kopf.on.update('oculus.io', 'v1', 'oculusplatforms')  
def update_platform_handler(spec, name, namespace, old, new, **kwargs):
    """Handle platform updates"""

@kopf.on.delete('oculus.io', 'v1', 'oculusplatforms')
def delete_platform_handler(spec, name, namespace, **kwargs):
    """Handle platform deletion"""

@kopf.timer('oculus.io', 'v1', 'oculusplatforms', interval=300)
def reconcile_platform(spec, name, namespace, **kwargs):
    """Periodic reconciliation"""
```

### 3. Deployment Manager

`OculusDeploymentManager` orchestrates the deployment flow:

```mermaid
graph LR
    A[Deploy] -->|1| B[Create Namespace]
    B -->|2| C[Deploy Secrets]
    C -->|3| D[Build Components]
    D -->|4| E[Apply Resources]
    E -->|5| F[Update HPAs]
    F -->|6| G[Report Status]
```

**Responsibilities:**
- Namespace management
- Secret creation (S3 credentials)
- Component orchestration
- Resource lifecycle management
- Status reporting

### 4. Component Builders

Each component has a dedicated builder:

```mermaid
classDiagram
    class BaseComponentBuilder {
        <<abstract>>
        +component_name: str
        +build_all(namespace, spec)*
        +is_enabled(spec)
        +get_image(spec)
        +get_replicas(spec)
        #_get_component_config(spec)
    }
    
    class MimirBuilder {
        +build_all(namespace, spec)
        -_build_statefulset()
        -_build_configmaps()
        -_build_services()
    }
    
    class LokiBuilder {
        +build_all(namespace, spec)
        -_build_statefulset()
        -_build_configmaps()
        -_build_services()
    }
    
    class GrafanaBuilder {
        +build_all(namespace, spec)
        -_build_deployment()
        -_build_datasources()
        -_build_service()
        -_build_ingress()
    }
    
    BaseComponentBuilder <|-- MimirBuilder
    BaseComponentBuilder <|-- LokiBuilder
    BaseComponentBuilder <|-- GrafanaBuilder
```

**Builder Pattern:**

1. Check if component is enabled
2. Get component configuration
3. Generate Kubernetes resources
4. Render configuration files
5. Return resource list

### 5. Resource Generators

Generic generators for Kubernetes resources:

| Generator | Purpose | Output |
|-----------|---------|--------|
| `DeploymentGenerator` | Creates Deployments | `V1Deployment` |
| `StatefulSetGenerator` | Creates StatefulSets | `V1StatefulSet` |
| `ServiceGenerator` | Creates Services | `V1Service` |
| `ConfigMapGenerator` | Creates ConfigMaps | `V1ConfigMap` |
| `RBACGenerator` | Creates RBAC resources | `V1Role`, `V1RoleBinding` |
| `JobGenerator` | Creates Jobs | `V1Job` |

**Design Benefits:**
- Reusable across components
- Consistent resource structure
- Centralized label/annotation management
- Easier testing

### 6. Config Renderers

Render component-specific configuration files:

```mermaid
graph LR
    A[Config Models] -->|Input| B[Renderer]
    B -->|Render| C[YAML String]
    C -->|Store in| D[ConfigMap]
    D -->|Mount to| E[Pod]
```

**Renderer Classes:**
- `MimirRenderer` - Mimir YAML config
- `LokiRenderer` - Loki YAML config
- `TempoRenderer` - Tempo YAML config
- `GrafanaRenderer` - Grafana datasources
- `TraefikRenderer` - Traefik dynamic config

## Event Flow

### Create Event

```mermaid
sequenceDiagram
    participant User
    participant K8s as Kubernetes API
    participant Kopf
    participant Handler as Create Handler
    participant Manager as DeploymentManager
    participant Builder as ComponentBuilder
    participant K8sAPI as Kubernetes API

    User->>K8s: kubectl apply platform.yaml
    K8s->>Kopf: CREATE event
    Kopf->>Handler: create_platform_handler()
    Handler->>Handler: from_crd_dict(spec)
    Handler->>Handler: Validate spec
    Handler->>Manager: deploy_all_resources()
    Manager->>Manager: create_namespace()
    Manager->>Manager: deploy_secrets()
    Manager->>Builder: build_all()
    Builder->>Builder: Generate resources
    Builder->>K8sAPI: Apply resources
    K8sAPI-->>Builder: Resources created
    Builder-->>Manager: Success
    Manager->>Manager: Create HPAs
    Manager-->>Handler: Deployment complete
    Handler->>Handler: record_metrics()
    Handler->>K8s: Update status
    K8s-->>User: Platform ready
```

### Update Event

```mermaid
sequenceDiagram
    participant User
    participant K8s
    participant Handler as Update Handler
    participant Manager
    participant Updater as ResourceUpdater

    User->>K8s: kubectl apply (modified)
    K8s->>Handler: UPDATE event (old, new)
    Handler->>Handler: Detect changes
    alt Configuration change
        Handler->>Manager: update_resources()
        Manager->>Updater: update_configmaps()
        Manager->>Updater: update_deployments()
    else Replica count change
        Handler->>Manager: scale_components()
    else HPA change
        Handler->>Manager: update_hpas()
    end
    Manager-->>Handler: Update complete
    Handler->>K8s: Update status
```

### Delete Event

```mermaid
sequenceDiagram
    participant User
    participant K8s
    participant Handler as Delete Handler
    participant Manager

    User->>K8s: kubectl delete platform
    K8s->>Handler: DELETE event
    Handler->>Manager: cleanup_resources()
    Manager->>Manager: Delete HPAs
    Manager->>Manager: Delete Ingresses
    Manager->>Manager: Delete Services
    Manager->>Manager: Delete Deployments
    Manager->>Manager: Delete ConfigMaps
    Manager->>Manager: Delete Secrets
    Note over Manager: Namespace left intact<br/>(may contain data)
    Manager-->>Handler: Cleanup complete
    Handler->>K8s: Finalizer removed
```

### Timer Event (Reconciliation)

```mermaid
sequenceDiagram
    participant Timer
    participant Handler as Reconcile Handler
    participant K8s

    Timer->>Handler: Every 5 minutes
    Handler->>K8s: List all resources
    Handler->>Handler: Compare desired vs actual
    alt Drift detected
        Handler->>Handler: Reconcile state
        Handler->>K8s: Update resources
    else No drift
        Handler->>Handler: No action needed
    end
    Handler->>K8s: Update last reconcile time
```

## Data Flow

### Configuration Data

```mermaid
graph TD
    A[OculusPlatform YAML] -->|kubectl apply| B[Kubernetes API]
    B -->|Webhook| C[Validation Handler]
    C -->|Pydantic| D[OculusSpec Model]
    D -->|Passed to| E[DeploymentManager]
    E -->|Extract config| F[Component Builder]
    F -->|Render| G[Config Renderer]
    G -->|Generate| H[YAML String]
    H -->|Store in| I[ConfigMap]
    I -->|Mount to| J[Component Pod]
    J -->|Read| K[Component Process]
```

### S3 Credentials Flow

```mermaid
graph TD
    A[OculusSpec.storage.s3] -->|Extract| B[S3Config]
    B -->|Per-component| C{Component-specific<br/>override?}
    C -->|Yes| D[Component S3Config]
    C -->|No| E[Global S3Config]
    D --> F[Secret Data]
    E --> F
    F -->|Create| G[Kubernetes Secret]
    G -->|Mount| H[Component Pod]
    H -->|Environment| I[Component Process]
```

## Design Decisions

### 1. Why Kopf?

**Chosen:** Kopf framework  
**Alternatives:** kubebuilder, operator-sdk, client-go

**Rationale:**
- Python-based (team expertise)
- Simple decorator syntax
- Built-in status management
- Excellent error handling
- Active development

### 2. Why Pydantic?

**Chosen:** Pydantic v2  
**Alternatives:** dataclasses, attrs, marshmallow

**Rationale:**
- Runtime validation
- Type hints support
- JSON Schema generation
- CamelCase/snake_case conversion
- Excellent error messages

### 3. Component Separation

**Design:** Separate builder per component  
**Alternative:** Monolithic builder

**Rationale:**
- Better code organization
- Independent testing
- Easier to extend
- Clear responsibilities
- Parallel development

### 4. Generator Pattern

**Design:** Reusable resource generators  
**Alternative:** Component-specific generation

**Rationale:**
- DRY principle
- Consistent resources
- Centralized logic
- Easier maintenance
- Better testability

### 5. Configuration Rendering

**Design:** Template-based rendering  
**Alternative:** Programmatic generation

**Rationale:**
- Flexibility for complex configs
- Easier to understand
- Component expertise preserved
- Version control friendly
- Debugging easier

## Scalability Considerations

### Operator Performance

- **Single operator pod**: Handles all platforms
- **Event-driven**: Only acts on changes
- **Efficient watching**: Kopf handles API efficiently
- **Concurrent handlers**: Async support
- **Resource limits**: Set appropriate limits

### Platform Limits

- **Namespaces**: No hard limit (Kubernetes limit)
- **Components**: ~50-100 resources per platform
- **Reconciliation**: Every 5 minutes (configurable)
- **Validation**: Webhook adds ~10-50ms latency

## Security Architecture

### Authentication

```mermaid
graph LR
    A[Operator Pod] -->|ServiceAccount| B[Kubernetes API]
    B -->|RBAC Check| C{Authorized?}
    C -->|Yes| D[Action Allowed]
    C -->|No| E[Action Denied]
```

### Secrets Management

- S3 credentials stored in Kubernetes Secrets
- Secrets scoped to platform namespace
- Mounted as environment variables
- Rotation requires platform update

### RBAC

Operator requires:
- CRD read/write access
- Namespace create
- Resource create/update/delete in managed namespaces
- Webhook configuration

## Observability

### Metrics

Operator exposes Prometheus metrics:

```python
# Resource operations
oculus_platform_operations_total{operation="create|update|delete",status="success|error"}

# Reconciliation
oculus_reconcile_duration_seconds{platform="name"}

# Component status
oculus_component_status{platform="name",component="mimir|loki|..."}
```

### Logging

Structured logging at multiple levels:

- **INFO**: Normal operations
- **WARNING**: Recoverable issues
- **ERROR**: Failures requiring attention
- **DEBUG**: Detailed troubleshooting

## Next Steps

- :material-folder: [Project Structure](project-structure.md) - Code organization
- :material-api: [CRD Specification](crd-specification.md) - API details
- :material-puzzle: [Extending](extending/index.md) - Add components

