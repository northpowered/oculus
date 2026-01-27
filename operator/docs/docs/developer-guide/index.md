# Developer Guide

Welcome to the Oculus Operator developer documentation. This guide covers the internal architecture, code organization, and how to contribute to the project.

## Overview

The Oculus Operator is a Kubernetes operator built with modern Python technologies:

- **Python 3.13+** - Primary language
- **Kopf** - Kubernetes operator framework  
- **Pydantic** - Data validation and settings management
- **kubernetes-client** - Kubernetes API interaction
- **uv** - Fast Python package management

## Quick Links

<div class="grid cards" markdown>

-   :material-sitemap:{ .lg .middle } __Architecture__

    ---

    Understand the high-level system design

    [:octicons-arrow-right-24: View Architecture](architecture.md)

-   :material-folder-outline:{ .lg .middle } __Project Structure__

    ---

    Navigate the codebase organization

    [:octicons-arrow-right-24: Explore Structure](project-structure.md)

-   :material-api:{ .lg .middle } __CRD Specification__

    ---

    Detailed Custom Resource definitions

    [:octicons-arrow-right-24: API Docs](crd-specification.md)

-   :material-puzzle:{ .lg .middle } __Extending__

    ---

    Add new features and components

    [:octicons-arrow-right-24: Learn How](extending/index.md)

-   :material-test-tube:{ .lg .middle } __Testing__

    ---

    Run and write tests

    [:octicons-arrow-right-24: Test Guide](testing.md)

-   :material-account-group:{ .lg .middle } __Contributing__

    ---

    Join the development effort

    [:octicons-arrow-right-24: Contribute](contributing.md)

</div>

## Key Concepts

### Operator Pattern

The Oculus Operator implements the Kubernetes operator pattern to manage custom resources:

1. **Watch** for `OculusPlatform` and `Tenant` resources
2. **React** to create/update/delete events
3. **Reconcile** desired state with actual state
4. **Report** status back to the resource

### Component Architecture

```mermaid
graph TD
    subgraph "Kubernetes API"
        CRD[OculusPlatform CRD]
        K8S[Kubernetes Resources]
    end
    
    subgraph "Oculus Operator"
        H[Kopf Handlers]
        M[DeploymentManager]
        B[Component Builders]
        G[Resource Generators]
        R[Config Renderers]
    end
    
    CRD -->|Events| H
    H -->|Orchestrate| M
    M -->|Build| B
    B -->|Generate| G
    B -->|Render| R
    G -->|Create/Update| K8S
    R -->|ConfigMaps| K8S
    
    style H fill:#bbf
    style M fill:#bfb
    style B fill:#fbf
```

### Event Flow

```mermaid
sequenceDiagram
    participant K8s as Kubernetes API
    participant Kopf as Kopf Framework
    participant Handler as Event Handler
    participant Manager as DeploymentManager
    participant Builder as ComponentBuilder
    participant K8sAPI as Kubernetes API

    K8s->>Kopf: Resource Created/Updated
    Kopf->>Handler: Trigger Event Handler
    Handler->>Handler: Validate Spec
    Handler->>Manager: Deploy Platform
    Manager->>Manager: Create Namespace
    Manager->>Manager: Deploy Secrets
    Manager->>Builder: Build Components
    Builder->>Builder: Generate Resources
    Builder->>K8sAPI: Apply Resources
    K8sAPI-->>Manager: Resources Created
    Manager-->>Handler: Deployment Complete
    Handler->>K8s: Update Status
```

## Development Setup

### Prerequisites

- **Python 3.13+**
- **uv** - [Install uv](https://docs.astral.sh/uv/)
- **kubectl** - Kubernetes CLI
- **Docker** - For building images
- **Kubernetes cluster** - For testing (kind, minikube, or real cluster)

### Quick Start

```bash
# Clone repository
git clone https://github.com/oculus/oculus-operator.git
cd oculus-operator/operator

# Install dependencies with uv
uv sync --all-groups

# Apply CRDs to cluster
kubectl apply -f k8s/crd.yaml

# Run operator locally
uv run kopf run oculus_operator/main.py --verbose
```

### Development with uv

```bash
# Install dependencies
uv sync

# Install with dev dependencies
uv sync --group dev

# Install with docs dependencies  
uv sync --group docs

# Run operator
uv run kopf run oculus_operator/main.py

# Run tests
uv run pytest

# Run specific test
uv run pytest tests/test_handlers.py::test_create_platform

# Format code
uv run black oculus_operator/
uv run isort oculus_operator/

# Type checking
uv run mypy oculus_operator/

# Linting
uv run flake8 oculus_operator/
```

## Core Components

### Handlers

Kopf event handlers in `handlers.py`:

| Handler | Decorator | Purpose |
|---------|-----------|---------|
| `validate_oculus_platform` | `@kopf.on.validate` | Webhook validation |
| `create_platform_handler` | `@kopf.on.create` | Handle new platforms |
| `update_platform_handler` | `@kopf.on.update` | Handle platform updates |
| `delete_platform_handler` | `@kopf.on.delete` | Handle platform deletion |
| `reconcile_platform` | `@kopf.timer` | Periodic reconciliation |

### Deployment Manager

`OculusDeploymentManager` orchestrates the deployment:

```python
class OculusDeploymentManager:
    def deploy_namespace(self, namespace: str) -> bool
    def deploy_secrets(self, namespace: str, spec: OculusSpec) -> bool
    def deploy_all_resources(self, namespace: str, spec: OculusSpec) -> bool
    def update_resources(self, namespace: str, spec: OculusSpec) -> bool
    def cleanup_resources(self, namespace: str, name: str) -> bool
```

### Component Builders

Each component has a builder class:

- `MimirBuilder` - Grafana Mimir resources
- `LokiBuilder` - Grafana Loki resources  
- `TempoBuilder` - Grafana Tempo resources
- `GrafanaBuilder` - Grafana resources
- `GatewayBuilder` - Traefik Gateway resources
- `ConsulBuilder` - Consul resources
- `MinIOBuilder` - MinIO resources

### Resource Generators

Generic resource generators:

- `DeploymentGenerator` - Kubernetes Deployments
- `StatefulSetGenerator` - Kubernetes StatefulSets
- `ServiceGenerator` - Kubernetes Services
- `ConfigMapGenerator` - Kubernetes ConfigMaps
- `RBACGenerator` - RBAC resources
- `JobGenerator` - Kubernetes Jobs

### Config Renderers

Render component configurations:

- `MimirRenderer` - Mimir configuration
- `LokiRenderer` - Loki configuration
- `TempoRenderer` - Tempo configuration
- `GrafanaRenderer` - Grafana datasources
- `TraefikRenderer` - Traefik dynamic configuration

## Technology Stack

| Category | Technology | Purpose |
|----------|-----------|---------|
| **Language** | Python 3.13 | Core implementation |
| **Framework** | Kopf | Operator framework |
| **Validation** | Pydantic v2 | Data models and validation |
| **K8s Client** | kubernetes-client | Kubernetes API |
| **Package Manager** | uv | Dependency management |
| **Testing** | pytest | Test framework |
| **Code Quality** | black, isort, flake8, mypy | Linting and formatting |
| **Metrics** | prometheus-client | Operator metrics |

## Project Statistics

```bash
# Lines of code
find oculus_operator -name "*.py" | xargs wc -l
# ~8,000+ lines

# Number of components
ls oculus_operator/builders/*.py | wc -l
# 8 builders

# Test coverage
pytest --cov=oculus_operator
# Target: >80%
```

## Documentation Structure

This developer guide is organized into:

1. **[Architecture](architecture.md)** - High-level system design
2. **[Project Structure](project-structure.md)** - Code organization
3. **[CRD Specification](crd-specification.md)** - API reference
4. **[Extending](extending/index.md)** - Extension guides
5. **[Testing](testing.md)** - Testing practices
6. **[Contributing](contributing.md)** - Contribution guidelines

## Getting Help

- :material-github: [GitHub Issues](https://github.com/oculus/oculus-operator/issues) - Bug reports and features
- :material-chat: [Discussions](https://github.com/oculus/oculus-operator/discussions) - Questions and ideas
- :material-book: [User Guide](../user-guide/index.md) - User documentation

## Next Steps

<div class="grid cards" markdown>

-   :material-school:{ .lg .middle } __Learn the Architecture__

    ---

    Understand how the operator works internally

    [:octicons-arrow-right-24: Read Architecture](architecture.md)

-   :material-code-braces:{ .lg .middle } __Explore the Code__

    ---

    Navigate the project structure

    [:octicons-arrow-right-24: Project Structure](project-structure.md)

-   :material-puzzle-plus:{ .lg .middle } __Add a Component__

    ---

    Learn how to extend the operator

    [:octicons-arrow-right-24: Extension Guide](extending/index.md)

</div>
