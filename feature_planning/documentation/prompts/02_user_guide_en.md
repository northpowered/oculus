# Agent Prompt: Create English User Guide Documentation

## Objective

Create comprehensive user documentation in English for the Oculus Operator, covering installation, configuration, component usage, and troubleshooting.

## Context

You are creating user-facing documentation for the Oculus Operator. The documentation should be accessible to users with basic Kubernetes knowledge who want to deploy and manage an observability platform.

## Current State

- MkDocs infrastructure is set up in `operator/docs/`
- Placeholder files exist in `docs/user-guide/`
- Need complete content for all user guide sections

## Task

Create all user guide documentation files with complete, accurate content.

## Requirements

### 1. Installation Guide (docs/user-guide/installation.md)

```markdown
# Installation

This guide covers installing the Oculus Operator in your Kubernetes cluster.

## Prerequisites

Before installing Oculus, ensure you have:

- Kubernetes cluster version 1.25 or later
- `kubectl` configured to communicate with your cluster
- Helm v3.x (for Helm installation)
- Cluster admin permissions
- S3-compatible object storage (AWS S3, MinIO, etc.)

!!! info "Storage Requirements"
    Oculus requires S3-compatible storage for metrics, logs, and traces.
    For testing, you can enable the built-in MinIO component.

## Installation Methods

=== "Helm (Recommended)"

    ### Add Helm Repository

    ```bash
    helm repo add oculus https://oculus.github.io/charts
    helm repo update
    ```

    ### Install the Operator

    ```bash
    helm install oculus-operator oculus/oculus-operator \
      --namespace oculus-system \
      --create-namespace
    ```

    ### Verify Installation

    ```bash
    kubectl get pods -n oculus-system
    ```

    Expected output:
    ```
    NAME                               READY   STATUS    RESTARTS   AGE
    oculus-operator-7d4b5c8f9-xyz12   1/1     Running   0          1m
    ```

=== "kubectl"

    ### Apply CRDs

    ```bash
    kubectl apply -f https://raw.githubusercontent.com/oculus/oculus-operator/main/operator/k8s/crd.yaml
    ```

    ### Deploy Operator

    ```bash
    kubectl apply -f https://raw.githubusercontent.com/oculus/oculus-operator/main/operator/k8s/deployment.yaml
    ```

## Upgrade

To upgrade the operator:

=== "Helm"

    ```bash
    helm upgrade oculus-operator oculus/oculus-operator \
      --namespace oculus-system
    ```

=== "kubectl"

    ```bash
    kubectl apply -f https://raw.githubusercontent.com/oculus/oculus-operator/main/operator/k8s/deployment.yaml
    ```

## Uninstall

To completely remove Oculus:

!!! warning "Data Loss"
    Uninstalling will remove all Oculus resources. Ensure you have backed up
    any important data before proceeding.

```bash
# Delete all OculusPlatform resources first
kubectl delete oculusplatforms --all -A

# Then uninstall the operator
helm uninstall oculus-operator -n oculus-system
```

## Next Steps

- [Quickstart Guide](quickstart.md) - Deploy your first platform
- [Configuration](configuration.md) - Configure Oculus components
```

### 2. Quickstart Guide (docs/user-guide/quickstart.md)

Cover:
- Minimal deployment example
- Verify all components are running
- Access Grafana dashboard
- Send test metrics/logs

### 3. Configuration Guide (docs/user-guide/configuration.md)

Cover:
- OculusPlatform CRD overview
- Storage configuration (S3, MinIO)
- Resource configuration (CPU, memory)
- HPA configuration
- Complete annotated example

### 4. Component Documentation

For each component create detailed documentation:

#### docs/user-guide/components/index.md
- Overview of all components
- Component interaction diagram
- When to use each component

#### docs/user-guide/components/mimir.md
- What is Mimir
- Configuration options
- Scaling recommendations
- Querying metrics

#### docs/user-guide/components/loki.md
- What is Loki
- Configuration options
- Scaling recommendations
- Querying logs

#### docs/user-guide/components/tempo.md
- What is Tempo
- Configuration options
- Scaling recommendations
- Viewing traces

#### docs/user-guide/components/grafana.md
- What is Grafana
- Configuration options
- Pre-configured datasources
- Accessing the UI

#### docs/user-guide/components/gateway.md
- What is the Gateway
- mTLS configuration
- Ingress configuration
- Routing rules

#### docs/user-guide/components/minio.md
- When to use MinIO
- Configuration options
- Persistence settings
- Production considerations

### 5. Multitenancy Guide (docs/user-guide/multitenancy.md)

Cover:
- Multitenancy overview
- Creating tenants
- Tenant isolation
- Per-tenant resource limits
- Tenant CRD reference

### 6. Storage Guide (docs/user-guide/storage.md)

Cover:
- S3 configuration
- Per-component buckets
- Credential management
- MinIO deployment
- Persistence options

### 7. Troubleshooting Guide (docs/user-guide/troubleshooting.md)

Cover:
- Common issues and solutions
- Checking operator logs
- Debugging component issues
- Network issues
- Storage issues
- Getting help

## Content Guidelines

### Writing Style
- Use active voice
- Address the reader as "you"
- Be concise but complete
- Include examples for every configuration option

### Code Examples
- All YAML examples must be syntactically correct
- Include comments explaining key fields
- Show both minimal and complete examples

### Admonitions
Use appropriate admonitions:
- `!!! note` - Additional information
- `!!! tip` - Best practices
- `!!! warning` - Important cautions
- `!!! danger` - Critical warnings
- `??? example` - Collapsible examples

### Diagrams
Include Mermaid diagrams where helpful:
```markdown
```mermaid
graph LR
    A[Alloy Agent] --> B[Gateway]
    B --> C[Mimir]
    B --> D[Loki]
    B --> E[Tempo]
```
```

## File Template

Use this template structure for each page:

```markdown
# Page Title

Brief introduction explaining what this page covers.

## Overview

More detailed explanation.

## Prerequisites

- Prerequisite 1
- Prerequisite 2

## Section 1

Content with explanation.

### Subsection

More detailed content.

```yaml
# Example configuration
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: example
spec:
  ...
```

!!! tip
    Helpful tip here.

## Section 2

More content.

## Next Steps

- [Link to next topic](next-topic.md)
- [Related topic](related.md)
```

## Implementation Steps

1. Create `installation.md` with complete content
2. Create `quickstart.md` with step-by-step guide
3. Create `configuration.md` with all options documented
4. Create all component documentation files
5. Create `multitenancy.md`
6. Create `storage.md`
7. Create `troubleshooting.md`
8. Create `components/index.md` as overview
9. Update `user-guide/index.md` with proper overview

## Validation

After creating documentation:

1. Run `mkdocs build` - should complete without errors
2. Run `mkdocs serve` - verify all pages render
3. Check all internal links work
4. Verify code examples are syntactically correct

## Source Material

Refer to these files for accurate information:
- `operator/oculus_operator/models.py` - CRD field definitions
- `README.md` - Project overview
- `aimd/` - Existing documentation fragments
- `examples/crd/` - Example CRD files

## Next Steps

After completing user documentation:
1. Review all pages for completeness
2. Proceed to `03_developer_guide_en.md`

