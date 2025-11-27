# Documentation Quick Reference

## Writing Style Guide

### General Principles

- **Be concise**: Use simple, clear language
- **Be consistent**: Use the same terms throughout
- **Be accurate**: Verify all technical details
- **Be helpful**: Include examples and tips

### Terminology

| Term | Usage |
|------|-------|
| Oculus | The platform name (capitalize) |
| operator | The Kubernetes operator (lowercase) |
| CRD | Custom Resource Definition |
| OculusPlatform | The main CRD kind |
| Tenant | The tenant CRD kind |

### Headings

- Use sentence case: "Getting started" not "Getting Started"
- Be descriptive: "Configure storage settings" not "Storage"
- Use action verbs for tasks: "Install the operator"

## MkDocs Syntax

### Admonitions

```markdown
!!! note
    This is a note.

!!! tip "Custom Title"
    This is a tip with a custom title.

!!! warning
    This is a warning.

!!! danger "Critical"
    This is a critical warning.

!!! example
    This is an example.

??? info "Collapsible"
    This is collapsible content.
```

### Code Blocks

```markdown
```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: example
```
```

With line highlighting:
```markdown
```yaml hl_lines="2 3"
apiVersion: oculus.io/v1
kind: OculusPlatform  # highlighted
metadata:             # highlighted
  name: example
```
```

With title:
```markdown
```yaml title="example-platform.yaml"
apiVersion: oculus.io/v1
kind: OculusPlatform
```
```

### Tabs

```markdown
=== "Helm"

    ```bash
    helm install oculus-operator ./helm/oculus-operator
    ```

=== "kubectl"

    ```bash
    kubectl apply -f https://...
    ```
```

### Tables

```markdown
| Field | Type | Default | Description |
|-------|------|---------|-------------|
| enabled | boolean | true | Enable component |
| replicas | integer | 3 | Number of replicas |
```

### Links

Internal link:
```markdown
See [Installation Guide](user-guide/installation.md)
```

Section link:
```markdown
See [Storage Configuration](configuration.md#storage)
```

External link:
```markdown
[Kubernetes Documentation](https://kubernetes.io/docs/)
```

### Icons

Material icons:
```markdown
:material-check: Success
:material-close: Failure
:material-alert: Warning
```

### Keyboard Keys

```markdown
Press ++ctrl+c++ to copy.
```

## File Templates

### User Guide Page Template

```markdown
# Page Title

Brief description of what this page covers.

## Prerequisites

- Prerequisite 1
- Prerequisite 2

## Section 1

Content with explanation.

!!! tip
    Helpful tip here.

### Subsection

More detailed content.

```yaml
# Example code
```

## Section 2

More content.

## Next Steps

- [Link to next page](next-page.md)
- [Related topic](related.md)
```

### Developer Guide Page Template

```markdown
# Technical Topic

## Overview

Brief technical overview.

## Architecture

Description of how it works.

```mermaid
graph TD
    A --> B
    B --> C
```

## Implementation Details

### Component 1

Technical details.

```python
# Code example
def example():
    pass
```

### Component 2

More technical details.

## Usage Examples

```python
# Usage example
```

## Related

- [Related Topic 1](related1.md)
- [Related Topic 2](related2.md)
```

### API Reference Page Template

```markdown
# ResourceName

## Overview

Brief description of the resource.

## Specification

### spec.field1

| Property | Value |
|----------|-------|
| Type | string |
| Required | Yes |
| Default | - |

Description of the field.

**Example:**
```yaml
field1: value
```

### spec.field2

| Property | Value |
|----------|-------|
| Type | integer |
| Required | No |
| Default | 3 |
| Minimum | 1 |
| Maximum | 10 |

Description of the field.

## Status

### status.phase

Possible values: `Pending`, `Running`, `Ready`, `Error`

## Examples

### Minimal Example

```yaml
apiVersion: oculus.io/v1
kind: ResourceName
metadata:
  name: minimal
spec:
  requiredField: value
```

### Full Example

```yaml
apiVersion: oculus.io/v1
kind: ResourceName
metadata:
  name: full
spec:
  requiredField: value
  optionalField: value
```
```

## Common Snippets

### Prerequisites Section

```markdown
## Prerequisites

Before you begin, ensure you have:

- Kubernetes cluster v1.25 or later
- `kubectl` configured to communicate with your cluster
- Helm v3.x (if using Helm installation)
- S3-compatible object storage (AWS S3, MinIO, etc.)
```

### Next Steps Section

```markdown
## Next Steps

Now that you have completed this step:

1. [Configure your platform](configuration.md)
2. [Set up multitenancy](multitenancy.md)
3. [Explore component settings](components/index.md)
```

### Verification Section

```markdown
## Verify Installation

Check that the operator is running:

```bash
kubectl get pods -n oculus-system
```

Expected output:
```
NAME                               READY   STATUS    RESTARTS   AGE
oculus-operator-7d4b5c8f9-xyz12   1/1     Running   0          1m
```
```

## Translation Guidelines (Russian)

### General Rules

1. Keep technical terms in English:
   - Kubernetes, Pod, Deployment, Service
   - CRD, API, YAML, JSON
   - Component names (Mimir, Loki, Tempo)

2. Translate conceptual terms:
   - Installation → Установка
   - Configuration → Конфигурация
   - Quickstart → Быстрый старт

3. Keep code examples unchanged

4. Translate admonition titles:
   - Note → Примечание
   - Tip → Совет
   - Warning → Предупреждение
   - Danger → Внимание

### Common Translations

| English | Russian |
|---------|---------|
| Overview | Обзор |
| Prerequisites | Предварительные требования |
| Installation | Установка |
| Configuration | Конфигурация |
| Architecture | Архитектура |
| Components | Компоненты |
| Storage | Хранилище |
| Multitenancy | Мультитенантность |
| Troubleshooting | Устранение неполадок |
| Developer Guide | Руководство разработчика |
| User Guide | Руководство пользователя |
| API Reference | Справочник API |
| Getting Started | Начало работы |
| Next Steps | Следующие шаги |


