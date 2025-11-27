# Agent Prompt: Create English Developer Guide Documentation

## Objective

Create comprehensive developer documentation in English for the Oculus Operator, covering architecture, code structure, extension patterns, testing, and contribution guidelines.

## Context

You are creating technical documentation for developers who want to understand the Oculus Operator internals, contribute to the project, or extend its functionality.

## Current State

- MkDocs infrastructure is set up
- User documentation exists in `docs/user-guide/`
- Need complete content for developer guide sections

## Task

Create all developer guide documentation files with complete, accurate technical content.

## Requirements

### 1. Developer Guide Index (docs/developer-guide/index.md)

```markdown
# Developer Guide

Welcome to the Oculus Operator developer documentation. This guide covers the internal architecture, code organization, and how to contribute to the project.

## Overview

The Oculus Operator is a Kubernetes operator built with:

- **Python 3.13+** - Primary language
- **Kopf** - Kubernetes operator framework
- **Pydantic** - Data validation and settings
- **kubernetes-client** - Kubernetes API interaction

## Quick Links

- [Architecture](architecture.md) - High-level system design
- [Project Structure](project-structure.md) - Code organization
- [CRD Specification](crd-specification.md) - Custom Resource details
- [Extending](extending/index.md) - Adding new features
- [Testing](testing.md) - Running and writing tests
- [Contributing](contributing.md) - How to contribute

## Key Concepts

### Operator Pattern

The operator uses the Kubernetes operator pattern to manage custom resources:

1. Watch for `OculusPlatform` and `Tenant` resources
2. React to create/update/delete events
3. Reconcile desired state with actual state
4. Report status back to the resource

### Component Architecture

```mermaid
graph TD
    A[Kopf Handlers] --> B[OculusDeploymentManager]
    B --> C[ComponentBuilder]
    C --> D[MimirBuilder]
    C --> E[LokiBuilder]
    C --> F[TempoBuilder]
    C --> G[GatewayBuilder]
    D --> H[Generators]
    E --> H
    F --> H
    G --> H
    H --> I[Kubernetes API]
```

## Development Setup

```bash
# Clone repository
git clone https://github.com/oculus/oculus-operator
cd oculus-operator/operator

# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -e ".[dev]"

# Run tests
pytest
```
```

### 2. Architecture Documentation (docs/developer-guide/architecture.md)

Cover:
- High-level architecture diagram
- Component responsibilities
- Event flow (create, update, delete, timer)
- Data flow
- Key design decisions

Include diagrams:
```mermaid
graph TD
    subgraph "Kubernetes API"
        CRD[OculusPlatform CRD]
        K8S[Kubernetes Resources]
    end
    
    subgraph "Oculus Operator"
        H[Kopf Handlers]
        M[DeploymentManager]
        B[Builders]
        G[Generators]
        R[Renderers]
    end
    
    CRD --> H
    H --> M
    M --> B
    B --> G
    B --> R
    G --> K8S
```

### 3. Project Structure (docs/developer-guide/project-structure.md)

Document each directory and file:

```markdown
# Project Structure

## Directory Layout

```
operator/
├── oculus_operator/          # Main operator package
│   ├── __init__.py
│   ├── main.py              # Entry point
│   ├── handlers.py          # Kopf event handlers
│   ├── models.py            # Pydantic models
│   ├── oculus_handler.py    # Deployment orchestration
│   ├── builders/            # Resource builders
│   ├── configs/             # Configuration models
│   ├── generators/          # K8s resource generators
│   ├── renderers/           # Config file renderers
│   ├── templates/           # Configuration templates
│   └── k8s_models/          # K8s resource models
├── tests/                   # Test suite
├── k8s/                     # Kubernetes manifests
├── docs/                    # Documentation
├── pyproject.toml          # Project configuration
└── Dockerfile              # Container image
```

## Key Modules

### handlers.py

Kopf handlers for CRD events:
- `@kopf.on.create` - Handle new resources
- `@kopf.on.update` - Handle updates
- `@kopf.on.delete` - Handle deletion
- `@kopf.on.validate` - Webhook validation
- `@kopf.timer` - Periodic reconciliation

### models.py

Pydantic models matching the CRD schema:
- `OculusSpec` - Main platform specification
- `ComponentConfig` - Per-component configuration
- `GatewayConfig` - Gateway-specific configuration
- `TenantSpec` - Tenant specification
```

### 4. CRD Specification (docs/developer-guide/crd-specification.md)

Cover:
- Full CRD schema documentation
- Field types and constraints
- Validation rules
- Default values
- Status subresource
- Examples

### 5. Extension Guides

#### docs/developer-guide/extending/index.md

Overview of extension points:
- Adding new components
- Custom configuration
- Custom builders
- Custom renderers

#### docs/developer-guide/extending/adding-components.md

Step-by-step guide:
1. Update CRD schema
2. Add Pydantic models
3. Create builder class
4. Create renderer class
5. Register with ComponentBuilder
6. Add tests

#### docs/developer-guide/extending/custom-builders.md

```markdown
# Custom Builders

Builders are responsible for creating Kubernetes resources for a component.

## BaseComponentBuilder

All builders extend `BaseComponentBuilder`:

```python
from oculus_operator.builders.base import BaseComponentBuilder

class MyComponentBuilder(BaseComponentBuilder):
    def __init__(self):
        super().__init__("mycomponent")
    
    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        """Build all resources for this component."""
        resources = []
        
        if not self.is_enabled(spec):
            return resources
        
        # Build ConfigMaps
        resources.extend(self._build_configmaps(namespace, spec))
        
        # Build Deployments
        resources.extend(self._build_deployments(namespace, spec))
        
        # Build Services
        resources.extend(self._build_services(namespace, spec))
        
        return resources
```

## Key Methods

| Method | Purpose |
|--------|---------|
| `build_all()` | Entry point, returns all resources |
| `is_enabled()` | Check if component is enabled |
| `get_image()` | Get container image |
| `get_replicas()` | Get replica count |
| `get_base_labels()` | Get resource labels |
```

#### docs/developer-guide/extending/custom-renderers.md

Document ConfigRenderer pattern:
- Purpose of renderers
- Base class methods
- Creating custom renderers
- Template interpolation

### 6. Testing Guide (docs/developer-guide/testing.md)

Cover:
- Running tests
- Test structure
- Unit tests
- Integration tests
- Writing new tests
- Mocking Kubernetes API
- Coverage requirements

```markdown
# Testing

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=oculus_operator --cov-report=html

# Run specific test file
pytest tests/test_handlers.py

# Run specific test
pytest tests/test_handlers.py::test_create_platform
```

## Test Categories

Tests are organized by marker:

```bash
# Unit tests only
pytest -m unit

# Integration tests only
pytest -m integration

# Webhook tests only
pytest -m webhook
```

## Writing Tests

### Unit Test Example

```python
import pytest
from oculus_operator.models import OculusSpec

def test_oculusspec_defaults():
    spec = OculusSpec(
        storage={"s3": {"endpoint": "http://minio:9000"}}
    )
    assert spec.namespace == "oculus"
    assert spec.mimir.replicas == 3
```

### Integration Test Example

```python
@pytest.mark.integration
def test_full_deployment(k8s_client, sample_spec):
    manager = OculusDeploymentManager()
    manager.deploy_all_resources("test-ns", sample_spec)
    
    # Verify resources created
    deployments = k8s_client.list_deployments("test-ns")
    assert len(deployments) > 0
```
```

### 7. Contributing Guide (docs/developer-guide/contributing.md)

Cover:
- Development setup
- Code style (black, isort, flake8)
- Commit message format
- Pull request process
- Review checklist
- Release process

## Implementation Steps

1. Create `developer-guide/index.md` with overview
2. Create `architecture.md` with diagrams
3. Create `project-structure.md` with file descriptions
4. Create `crd-specification.md` with schema details
5. Create all extending guides
6. Create `testing.md` with examples
7. Create `contributing.md` with guidelines

## Source Material

Refer to these files for accurate information:
- `operator/oculus_operator/` - All source code
- `operator/tests/` - Test examples
- `operator/pyproject.toml` - Project configuration
- `aimd/operator/` - Existing documentation

## Code Examples

Ensure all code examples are:
- Syntactically correct Python/YAML
- Actually from or based on the codebase
- Include necessary imports
- Have helpful comments

## Diagrams

Include Mermaid diagrams for:
- Overall architecture
- Component interactions
- Event flow
- Class hierarchy (simplified)

## Next Steps

After completing developer documentation:
1. Verify all code examples are accurate
2. Proceed to `04_api_reference.md`

