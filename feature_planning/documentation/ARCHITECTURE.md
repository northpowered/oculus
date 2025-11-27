# Documentation Architecture

## Overview

This document describes the architectural decisions and design patterns used in the Oculus Operator documentation.

## Technology Stack

### MkDocs

MkDocs is chosen as the documentation generator because:
- Python-based (matches the operator's tech stack)
- Simple configuration
- Markdown-based content
- Excellent plugin ecosystem
- Fast build times

### Material for MkDocs

Material theme provides:
- Modern, responsive design
- Dark/light theme toggle
- Excellent search functionality
- Code syntax highlighting
- Admonitions (notes, warnings, tips)
- Navigation features (tabs, sections)
- Mobile-first design

### Internationalization

Using `mkdocs-static-i18n` plugin for:
- Language switching
- Automatic URL routing
- SEO-friendly structure
- Fallback to default language

## Directory Structure

```
operator/docs/
├── mkdocs.yml                 # Configuration file
├── docs/                      # Documentation source
│   ├── index.md              # English home page
│   ├── assets/               # Shared assets
│   │   ├── images/          # Images and diagrams
│   │   └── stylesheets/     # Custom CSS
│   ├── user-guide/          # User documentation
│   ├── developer-guide/     # Developer documentation
│   ├── api-reference/       # API/CRD reference
│   └── ru/                   # Russian translations
│       ├── index.md         # Russian home page
│       ├── user-guide/      # Russian user docs
│       ├── developer-guide/ # Russian dev docs
│       └── api-reference/   # Russian API reference
├── overrides/                # Theme customizations
├── scripts/                  # Utility scripts
└── requirements-docs.txt     # Python dependencies
```

## Content Organization

### User Guide Structure

The user guide follows a progressive disclosure pattern:

```
1. Home → Overview and quick links
2. Installation → Getting started
3. Quickstart → First deployment
4. Configuration → Detailed settings
5. Components → Deep dive into each
6. Advanced → Multitenancy, storage
7. Troubleshooting → Problem solving
```

### Developer Guide Structure

The developer guide follows a layered architecture pattern:

```
1. Architecture → High-level overview
2. Project Structure → Code organization
3. CRD Specification → Data model
4. Extending → Customization points
5. Testing → Quality assurance
6. Contributing → Collaboration
```

## Navigation Design

### Top-Level Navigation

```
Home | User Guide | Developer Guide | API Reference | Language
```

### Section Navigation

Each section uses left-sidebar navigation with:
- Collapsible groups
- Current page highlighting
- Previous/next navigation

### Page Navigation

Each page includes:
- Table of contents (right sidebar)
- Breadcrumbs
- Edit on GitHub link

## Internationalization Strategy

### Language Structure

```
/                    → English (default)
/ru/                 → Russian
```

### Translation Workflow

1. English is the source of truth
2. Russian translations mirror English structure
3. Updates to English trigger translation updates
4. Untranslated pages fall back to English

### URL Patterns

```
English: /user-guide/installation/
Russian: /ru/user-guide/installation/
```

## Diagram Strategy

### Tools

- **Mermaid**: For flowcharts, sequence diagrams
- **PlantUML**: For complex class diagrams (optional)
- **Draw.io/Diagrams.net**: For architecture diagrams (exported as SVG)

### Diagram Types

| Diagram Type | Tool | Usage |
|-------------|------|-------|
| Architecture | SVG/PNG | High-level system overview |
| Component interaction | Mermaid | How parts work together |
| Flow diagrams | Mermaid | Process and event flows |
| Class diagrams | Mermaid | Code structure |

### Example Mermaid Diagram

```mermaid
graph TD
    A[OculusPlatform CRD] --> B[Kopf Handler]
    B --> C[OculusDeploymentManager]
    C --> D[ComponentBuilder]
    D --> E[MimirBuilder]
    D --> F[LokiBuilder]
    D --> G[TempoBuilder]
    D --> H[GatewayBuilder]
```

## Code Examples Strategy

### Principles

1. All examples must be syntactically correct
2. Use consistent formatting
3. Include comments for complex parts
4. Show both minimal and full examples

### Example Formats

**Minimal Example:**
```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: my-platform
spec:
  storage:
    s3:
      endpoint: http://minio:9000
```

**Full Example:**
```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: my-platform
  namespace: observability
spec:
  namespace: observability
  storage:
    s3:
      endpoint: http://minio:9000
      bucketName: oculus-data
      region: us-east-1
      forcePathStyle: true
  mimir:
    enabled: true
    replicas: 3
    # ... more options
```

## Admonition Usage

### Types and Usage

| Type | Usage |
|------|-------|
| `!!! note` | Additional information |
| `!!! tip` | Helpful suggestions |
| `!!! warning` | Important cautions |
| `!!! danger` | Critical warnings |
| `!!! example` | Practical examples |
| `!!! info` | General information |

### Example

```markdown
!!! warning "Production Consideration"
    In production, always configure persistent storage
    to prevent data loss during restarts.
```

## Custom Styling

### CSS Customizations

```css
/* Extra styling in assets/stylesheets/extra.css */
:root {
  --md-primary-fg-color: #1a73e8;
  --md-accent-fg-color: #ff5252;
}
```

### Logo and Branding

- Logo: `assets/images/logo.svg`
- Favicon: `assets/images/favicon.ico`
- Custom colors matching project branding

## Search Configuration

### Search Features

- Full-text search
- Result previews
- Keyboard navigation
- Both languages indexed

### Search Configuration

```yaml
plugins:
  - search:
      lang:
        - en
        - ru
      separator: '[\s\-\.]+' 
```

## Performance Considerations

### Build Optimization

- Minimize image sizes
- Use lazy loading
- Cache static assets
- Compress output

### Load Time Goals

- First contentful paint: < 1.5s
- Time to interactive: < 3s
- Documentation size: < 10MB total

## Maintenance Strategy

### Regular Updates

- Update with each major feature release
- Review quarterly for accuracy
- Address user feedback promptly

### Version Management

Future enhancement: Version selector for multiple releases

```
v0.1.0 | v0.2.0 | latest
```

## Accessibility

### WCAG Compliance

- Sufficient color contrast
- Keyboard navigation
- Alt text for images
- Semantic HTML structure

### Mobile Support

- Responsive design
- Touch-friendly navigation
- Readable text sizes


