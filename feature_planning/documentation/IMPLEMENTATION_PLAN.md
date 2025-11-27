# Documentation Implementation Plan

## Overview

This document provides a detailed step-by-step plan for implementing documentation for the Oculus Operator project.

## Phase 1: Setup and Infrastructure

### 1.1 Create Directory Structure

Create the documentation directory structure within `operator/docs/`:

```bash
operator/docs/
├── mkdocs.yml
├── docs/
│   ├── index.md
│   ├── assets/
│   ├── user-guide/
│   ├── developer-guide/
│   ├── api-reference/
│   └── ru/
├── scripts/
└── requirements-docs.txt
```

### 1.2 Configure MkDocs

Create `mkdocs.yml` with:
- Material theme configuration
- Navigation structure
- i18n plugin configuration
- Extensions (admonitions, code highlighting, etc.)
- Custom CSS support

### 1.3 Create Dependencies File

Create `requirements-docs.txt` with all necessary packages:
- mkdocs
- mkdocs-material
- mkdocs-static-i18n
- pymdown-extensions
- mkdocs-mermaid2-plugin (for diagrams)

### 1.4 Create Local Serving Script

Create `scripts/serve-docs.sh`:
- Install dependencies if needed
- Serve documentation locally
- Auto-reload on changes

## Phase 2: User Documentation (English)

### 2.1 Home Page (`index.md`)

Content:
- Project overview
- Key features
- Quick navigation links
- Badges (version, license, build status)

### 2.2 Installation Guide (`user-guide/installation.md`)

Content:
- Prerequisites
- Helm installation
- Manual installation
- Verify installation

### 2.3 Quickstart Guide (`user-guide/quickstart.md`)

Content:
- Deploy first OculusPlatform
- Verify deployment
- Access Grafana
- Send test data

### 2.4 Configuration Guide (`user-guide/configuration.md`)

Content:
- CRD overview
- Storage configuration
- Resource configuration
- HPA configuration
- Multitenancy configuration

### 2.5 Component Documentation

For each component (Mimir, Loki, Tempo, Grafana, Gateway, MinIO):
- Overview and purpose
- Configuration options
- Scaling recommendations
- Common use cases

### 2.6 Multitenancy Guide (`user-guide/multitenancy.md`)

Content:
- Multitenancy overview
- Creating tenants
- Tenant isolation
- Per-tenant limits

### 2.7 Storage Guide (`user-guide/storage.md`)

Content:
- S3 configuration
- Per-component buckets
- MinIO setup
- Persistence options

### 2.8 Troubleshooting Guide (`user-guide/troubleshooting.md`)

Content:
- Common issues and solutions
- Debugging steps
- Checking logs
- Getting help

## Phase 3: Developer Documentation (English)

### 3.1 Architecture Overview (`developer-guide/architecture.md`)

Content:
- High-level architecture diagram
- Operator design principles
- Component interactions
- Event flow

### 3.2 Project Structure (`developer-guide/project-structure.md`)

Content:
- Directory layout
- Key modules explanation
- Dependency overview
- Configuration files

### 3.3 CRD Specification (`developer-guide/crd-specification.md`)

Content:
- Full CRD schema
- Validation rules
- Default values
- Status fields

### 3.4 Extension Guides

#### Adding Components (`developer-guide/extending/adding-components.md`)
- Builder pattern overview
- Creating new builders
- Integration with ComponentBuilder

#### Custom Builders (`developer-guide/extending/custom-builders.md`)
- BaseComponentBuilder class
- Implementing build_all method
- Resource generation patterns

#### Custom Renderers (`developer-guide/extending/custom-renderers.md`)
- ConfigRenderer class
- Implementing render method
- Configuration templating

### 3.5 Testing Guide (`developer-guide/testing.md`)

Content:
- Running tests
- Test structure
- Writing new tests
- Coverage requirements

### 3.6 Contributing Guide (`developer-guide/contributing.md`)

Content:
- Development setup
- Code style
- Pull request process
- Release process

## Phase 4: API Reference

### 4.1 OculusPlatform Reference (`api-reference/oculusplatform.md`)

Content:
- Full spec documentation
- All fields with types and defaults
- Status fields
- Examples

### 4.2 Tenant Reference (`api-reference/tenant.md`)

Content:
- Full spec documentation
- All fields with types
- Status fields
- Examples

## Phase 5: Russian Translation

Translate all sections maintaining:
- Technical accuracy
- Consistent terminology
- Same structure as English
- Localized examples where appropriate

## Phase 6: Scripts and CI

### 6.1 Local Serving Script

`scripts/serve-docs.sh`:
```bash
#!/bin/bash
# Install dependencies and serve docs
```

### 6.2 Build Script

`scripts/build-docs.sh`:
```bash
#!/bin/bash
# Build static documentation
```

## Timeline

| Day | Phase | Tasks |
|-----|-------|-------|
| 1 | Setup | Directory structure, mkdocs.yml, dependencies |
| 2 | User Docs | Home, installation, quickstart |
| 3 | User Docs | Configuration, multitenancy |
| 4 | User Docs | Components, storage, troubleshooting |
| 5 | Dev Docs | Architecture, project structure |
| 6 | Dev Docs | CRD specification |
| 7 | Dev Docs | Extension guides, testing, contributing |
| 8 | API Ref | OculusPlatform, Tenant references |
| 9 | Russian | User guide translation |
| 10 | Russian | Developer guide translation |
| 11 | Russian | API reference translation, review |
| 12 | Scripts | Serving scripts, build scripts |
| 13 | Polish | Review, fixes, optimization |

## Deliverables

1. Complete documentation in `operator/docs/`
2. Working local serving script
3. Dependencies file
4. Both EN and RU versions
5. Navigation and search working
6. All code examples verified


