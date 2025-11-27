# Project Structure

This document describes the organization and structure of the Oculus Operator codebase.

## Repository Structure

```
oculus/
├── .github/                  # GitHub workflows and CI/CD
│   └── workflows/
│       └── docs.yml         # Documentation build and deployment
├── agents/                   # Alloy monitoring agents configuration
├── aimd/                     # AI/ML and documentation
├── config/                   # Kubernetes configuration examples
├── examples/                 # Example CRDs and configurations
├── feature_planning/         # Feature planning and design docs
├── helm/                     # Helm charts
│   └── oculus-operator/     # Operator Helm chart
├── k8s/                      # Kubernetes manifests
├── operator/                 # Main operator code
└── scripts/                  # Utility scripts
```

## Operator Directory Structure

The main operator code is in the `operator/` directory:

```
operator/
├── Dockerfile               # Operator container image
├── Makefile                # Build and development tasks
├── pyproject.toml          # Python project configuration (uv)
├── uv.lock                 # Dependency lock file
├── docs/                    # Documentation source
├── oculus_operator/         # Main Python package
├── scripts/                 # Development scripts
└── tests/                   # Test suites
```

---

## Main Package Structure (`oculus_operator/`)

### Core Modules

#### `main.py`
**Purpose**: Application entry point  
**Responsibilities**:
- Initialize Kopf operator
- Start metrics server
- Configure logging
- Register handlers

**Key Functions**:
```python
def main():
    # Start metrics server
    # Start Kopf operator
    # Handle graceful shutdown
```

#### `models.py`
**Purpose**: Pydantic data models for CRDs  
**Contents**:
- `OculusSpec` - OculusPlatform specification
- `OculusStatus` - Platform status
- `TenantSpec` - Tenant specification
- `ComponentConfig` - Base component configuration
- `StorageConfig` - S3 storage configuration
- `IngressConfig` - Ingress configuration
- `GatewayConfig`, `GrafanaConfig`, `MinIOConfig` - Component-specific configs

**Example**:
```python
class OculusSpec(BaseModel):
    namespace: str = "oculus"
    storage: StorageConfig
    mimir: ComponentConfig
    loki: ComponentConfig
    # ...
```

#### `handlers.py`
**Purpose**: Kopf event handlers for CRDs  
**Responsibilities**:
- Handle OculusPlatform create/update/delete
- Handle Tenant create/update/delete
- Call appropriate managers for resource operations

**Key Handlers**:
```python
@kopf.on.create('oculus.io', 'v1', 'oculusplatforms')
async def create_platform(spec, name, namespace, **kwargs):
    # Handle platform creation

@kopf.on.update('oculus.io', 'v1', 'oculusplatforms')
async def update_platform(spec, old, new, **kwargs):
    # Handle platform updates
```

---

### Component Builders (`builders/`)

Component builders generate Kubernetes resources for each observability component.

```
builders/
├── base.py                  # Abstract base builder
├── component_builder.py     # Generic component builder
├── mimir_builder.py        # Mimir metrics storage
├── loki_builder.py         # Loki log aggregation
├── tempo_builder.py        # Tempo distributed tracing
├── grafana_builder.py      # Grafana visualization
├── gateway_builder.py      # Traefik API gateway
├── consul_builder.py       # Consul service discovery
└── minio_builder.py        # MinIO S3 storage
```

#### Base Builder (`base.py`)

**Purpose**: Abstract base class for all builders  
**Key Methods**:
```python
class BaseComponentBuilder(ABC):
    @abstractmethod
    def build_resources(self) -> Dict[str, Any]:
        """Generate Kubernetes resources"""
        pass
    
    def build_configmap(self) -> Dict[str, Any]:
        """Generate ConfigMap"""
        pass
    
    def build_deployment(self) -> Dict[str, Any]:
        """Generate Deployment"""
        pass
    
    def build_service(self) -> Dict[str, Any]:
        """Generate Service"""
        pass
```

#### Component Builder Pattern

All component builders follow this pattern:

1. **Initialization**: Accept component config
2. **Configuration**: Generate component-specific config
3. **Resources**: Create K8s resources (ConfigMap, Deployment, Service, etc.)
4. **Ingress**: Optionally create Ingress (Gateway, Grafana)
5. **HPA**: Optionally create HorizontalPodAutoscaler

**Example** (`mimir_builder.py`):
```python
class MimirBuilder(BaseComponentBuilder):
    def __init__(self, config: ComponentConfig, storage: S3StorageConfig):
        self.config = config
        self.storage = storage
    
    def build_resources(self) -> Dict[str, Any]:
        return {
            'configmap': self.build_configmap(),
            'deployment': self.build_deployment(),
            'service': self.build_service(),
            'hpa': self.build_hpa() if self.config.hpa else None
        }
```

---

### Configuration Generators (`configs/`)

Configuration generators create component-specific configuration files (YAML content for ConfigMaps).

```
configs/
├── base.py                  # Base configuration generator
├── mimir/                   # Mimir configuration
│   ├── common.py
│   ├── storage.py
│   ├── limits.py
│   ├── ingester.py
│   ├── distributor.py
│   └── ...
├── loki/                    # Loki configuration
├── tempo/                   # Tempo configuration
├── grafana/                 # Grafana configuration
│   ├── datasources.py       # Data source provisioning
│   └── server.py            # Server configuration
├── consul/                  # Consul configuration
└── traefik/                 # Traefik configuration
    ├── static.py            # Static configuration
    └── dynamic.py           # Dynamic configuration
```

**Purpose**: Generate valid YAML configuration for each component

**Example** (`mimir/storage.py`):
```python
def generate_storage_config(storage: S3StorageConfig) -> Dict:
    return {
        'backend': 's3',
        's3': {
            'endpoint': storage.endpoint,
            'bucket_name': storage.bucket_name,
            'region': storage.region,
            # ...
        }
    }
```

---

### Resource Generators (`generators/`)

Resource generators create Kubernetes resource specifications.

```
generators/
├── base.py                  # Base generator
├── configmap_generator.py   # ConfigMap generator
├── deployment_generator.py  # Deployment generator
├── service_generator.py     # Service generator
├── statefulset_generator.py # StatefulSet generator
├── job_generator.py         # Job generator
└── rbac_generator.py        # RBAC generator
```

**Purpose**: Abstract Kubernetes resource creation

**Example** (`deployment_generator.py`):
```python
class DeploymentGenerator:
    @staticmethod
    def generate(name, namespace, image, replicas, env_vars, volumes):
        return {
            'apiVersion': 'apps/v1',
            'kind': 'Deployment',
            'metadata': {...},
            'spec': {
                'replicas': replicas,
                'template': {
                    'spec': {
                        'containers': [{
                            'name': name,
                            'image': image,
                            'env': env_vars,
                            'volumeMounts': volumes
                        }]
                    }
                }
            }
        }
```

---

### Renderers (`renderers/`)

Renderers apply templates and perform final resource transformations.

```
renderers/
├── base.py                  # Base renderer
├── mimir_renderer.py       # Mimir-specific rendering
├── loki_renderer.py        # Loki-specific rendering
├── tempo_renderer.py       # Tempo-specific rendering
├── grafana_renderer.py     # Grafana-specific rendering
└── traefik_renderer.py     # Traefik-specific rendering
```

**Purpose**: Apply component-specific transformations and templating

---

### K8s Models (`k8s_models/`)

Python classes representing Kubernetes resources.

```
k8s_models/
├── base.py                  # Base K8s model
├── configmap.py            # ConfigMap model
├── deployment.py           # Deployment model
├── service.py              # Service model
├── statefulset.py          # StatefulSet model
├── job.py                  # Job model
└── rbac.py                 # RBAC models
```

**Purpose**: Type-safe Kubernetes resource definitions

---

### Deployment Managers

#### `oculus_handler.py`
**Purpose**: Orchestrate platform deployment  
**Responsibilities**:
- Deploy namespace
- Create secrets
- Deploy components in order
- Manage component lifecycle

**Key Class**:
```python
class OculusDeploymentManager:
    def deploy_platform(self, spec: OculusSpec):
        # Deploy namespace
        # Create S3 secrets
        # Deploy Consul
        # Deploy MinIO (if enabled)
        # Deploy Mimir, Loki, Tempo
        # Deploy Grafana
        # Deploy Gateway
```

#### `tenant_handler.py`
**Purpose**: Manage tenant resources  
**Responsibilities**:
- Create tenant namespaces
- Configure tenant limits
- Apply tenant labels

#### `resource_applier.py`
**Purpose**: Apply resources to Kubernetes  
**Responsibilities**:
- Create/update/delete K8s resources
- Handle errors and retries
- Report status

#### `resource_deployer.py`
**Purpose**: High-level deployment orchestration

#### `resource_updater.py`
**Purpose**: Update existing resources

---

### Supporting Modules

#### `hpa_manager.py`
**Purpose**: Manage HorizontalPodAutoscalers  
**Functions**:
```python
def create_hpa(name, namespace, target, min_replicas, max_replicas, metrics):
    # Create HPA resource
```

#### `image_manager.py`
**Purpose**: Manage container image tags and registries  
**Functions**:
```python
def get_image_name(component: str, version: str) -> str:
    # Return full image name with registry and tag
```

#### `metrics_server.py`
**Purpose**: Expose Prometheus metrics for the operator  
**Metrics**:
- Platform deployments
- Component status
- Error counts
- Deployment duration

#### `serialization.py`
**Purpose**: Serialize/deserialize Kubernetes resources

---

## Test Structure (`tests/`)

```
tests/
├── unit/                    # Unit tests
│   ├── test_models.py
│   ├── test_builders.py
│   ├── test_generators.py
│   └── test_configs.py
├── integration/             # Integration tests
│   ├── test_platform_deployment.py
│   ├── test_tenant_management.py
│   └── test_component_lifecycle.py
├── e2e/                     # End-to-end tests
│   └── test_full_deployment.py
├── fixtures/                # Test fixtures
│   └── sample_crds.py
└── conftest.py             # Pytest configuration
```

---

## Documentation Structure (`docs/`)

```
docs/
├── mkdocs.yml              # MkDocs configuration
├── Makefile                # Documentation tasks
├── scripts/                # Build and serve scripts
└── docs/                   # Documentation source
    ├── index.md            # Home page
    ├── user-guide/         # User documentation
    ├── developer-guide/    # Developer documentation
    ├── api-reference/      # API reference
    └── ru/                 # Russian translations
```

---

## Configuration Files

### `pyproject.toml`
**Purpose**: Project configuration and dependencies  
**Contents**:
- Project metadata
- Dependencies
- Development dependencies (`docs`, `test` groups)
- Tool configuration (ruff, mypy, pytest)

### `uv.lock`
**Purpose**: Locked dependency versions  
**Generated by**: `uv lock`

### `Dockerfile`
**Purpose**: Build operator container image  
**Multi-stage build**:
1. Build stage: Install dependencies
2. Runtime stage: Copy code and run operator

---

## Key Design Patterns

### Builder Pattern
Each component has a builder that generates its Kubernetes resources:
```
Component Config → Builder → K8s Resources
```

### Factory Pattern
Generators act as factories for Kubernetes resources:
```
Specification → Generator → K8s Resource Dict
```

### Template Pattern
Base classes define the structure, subclasses implement details:
```
BaseComponentBuilder → MimirBuilder, LokiBuilder, etc.
```

### Dependency Injection
Components receive their dependencies in constructors:
```python
class MimirBuilder:
    def __init__(self, config: ComponentConfig, storage: S3StorageConfig):
        self.config = config
        self.storage = storage
```

---

## Data Flow

### Platform Deployment Flow

```mermaid
graph TD
    A[User applies OculusPlatform CRD] --> B[Kopf handler receives event]
    B --> C[handlers.py: create_platform]
    C --> D[OculusDeploymentManager]
    D --> E[Deploy namespace & secrets]
    E --> F[Deploy components]
    F --> G[Component Builders]
    G --> H[Generate configs]
    H --> I[Generate K8s resources]
    I --> J[ResourceApplier]
    J --> K[kubectl apply resources]
    K --> L[Update status]
```

### Component Build Flow

```mermaid
graph LR
    A[ComponentConfig] --> B[Builder]
    B --> C[Config Generator]
    C --> D[ConfigMap]
    B --> E[Resource Generators]
    E --> F[Deployment]
    E --> G[Service]
    E --> H[HPA]
    D --> I[Final Resources]
    F --> I
    G --> I
    H --> I
```

---

## Module Dependencies

```mermaid
graph TD
    A[main.py] --> B[handlers.py]
    B --> C[oculus_handler.py]
    B --> D[tenant_handler.py]
    C --> E[builders/]
    E --> F[configs/]
    E --> G[generators/]
    E --> H[renderers/]
    G --> I[k8s_models/]
    C --> J[resource_applier.py]
    J --> K[models.py]
```

---

## Adding New Components

To add a new component:

1. **Create Model** in `models.py`:
   ```python
   class NewComponentConfig(ComponentConfig):
       # Component-specific fields
   ```

2. **Create Builder** in `builders/new_component_builder.py`:
   ```python
   class NewComponentBuilder(BaseComponentBuilder):
       def build_resources(self):
           # Generate resources
   ```

3. **Create Config Generator** in `configs/new_component/`:
   ```python
   def generate_config(config: NewComponentConfig):
       # Generate YAML config
   ```

4. **Update Handlers** in `handlers.py`:
   - Add component to deployment flow
   - Handle component lifecycle

5. **Add Tests**:
   - Unit tests for builder
   - Integration tests for deployment

6. **Update Documentation**:
   - User guide component page
   - API reference

---

## Development Workflow

### 1. Local Development

```bash
# Install dependencies
cd operator
uv sync

# Run tests
uv run pytest

# Run operator locally
uv run python -m oculus_operator.main
```

### 2. Building Container

```bash
# Build image
docker build -t oculus-operator:dev .

# Run container
docker run oculus-operator:dev
```

### 3. Deploying to Cluster

```bash
# Apply CRD
kubectl apply -f helm/oculus-operator/templates/crd.yaml

# Deploy operator
kubectl apply -f k8s/

# Apply platform
kubectl apply -f examples/crd/oculus-platform.yaml
```

---

## Code Style and Standards

### Python Standards
- **Formatter**: ruff
- **Linter**: ruff
- **Type Checker**: mypy (optional)
- **Line Length**: 100 characters
- **Import Order**: stdlib, third-party, local

### Naming Conventions
- **Files**: `snake_case.py`
- **Classes**: `PascalCase`
- **Functions**: `snake_case`
- **Constants**: `UPPER_SNAKE_CASE`
- **Private**: `_leading_underscore`

### Documentation
- **Docstrings**: All public functions and classes
- **Type Hints**: All function signatures
- **Comments**: Explain "why", not "what"

---

## Performance Considerations

### Resource Generation
- Builders are stateless and can be reused
- Configs are cached when possible
- Resources are generated on-demand

### Kubernetes API Calls
- Batch operations where possible
- Use watches for change detection
- Rate limiting built into Kopf

---

## Security Considerations

### Secrets Management
- S3 credentials stored in Kubernetes Secrets
- Never log sensitive information
- Use RBAC to limit operator permissions

### Container Security
- Non-root user in Dockerfile
- Minimal base image
- Regular security scans

---

## Troubleshooting

### Common Issues

**Import Errors**:
- Ensure `PYTHONPATH` includes operator directory
- Check `uv sync` completed successfully

**Resource Not Created**:
- Check operator logs: `kubectl logs -n oculus-system deployment/oculus-operator`
- Verify CRD is installed
- Check RBAC permissions

**Tests Failing**:
- Run `uv sync` to update dependencies
- Check test fixtures are valid
- Verify Kubernetes test environment

---

## Next Steps

- [CRD Specification](crd-specification.md) - Detailed CRD schemas
- [Extending the Operator](extending/index.md) - Add custom functionality
- [Testing Guide](testing.md) - Write and run tests
- [Contributing](contributing.md) - Contribution guidelines

