# Agent Prompt: Setup MkDocs Documentation Infrastructure

## Objective

Set up the MkDocs documentation infrastructure for the Oculus Operator project with Material theme, internationalization support, and local development capabilities.

## Context

You are setting up documentation for the Oculus Operator, a Kubernetes operator that manages an observability platform. The documentation needs to support both English and Russian languages using MkDocs with the Material theme.

## Current State

- Documentation location: `operator/docs/` (currently empty)
- Operator project is Python-based with existing pyproject.toml
- No existing documentation infrastructure

## Task

Create the complete MkDocs documentation structure with configuration files, dependencies, and local serving script.

## Requirements

### 1. Create Directory Structure

```bash
operator/docs/
├── mkdocs.yml
├── requirements-docs.txt
├── docs/
│   ├── index.md
│   ├── assets/
│   │   ├── images/
│   │   │   └── .gitkeep
│   │   └── stylesheets/
│   │       └── extra.css
│   ├── user-guide/
│   │   └── index.md
│   ├── developer-guide/
│   │   └── index.md
│   ├── api-reference/
│   │   └── index.md
│   └── ru/
│       ├── index.md
│       ├── user-guide/
│       │   └── index.md
│       ├── developer-guide/
│       │   └── index.md
│       └── api-reference/
│           └── index.md
├── overrides/
│   └── .gitkeep
└── scripts/
    └── serve-docs.sh
```

### 2. Create mkdocs.yml

Create comprehensive MkDocs configuration:

```yaml
site_name: Oculus Operator Documentation
site_url: https://oculus.io/docs/
site_author: Oculus Team
site_description: Documentation for the Oculus Kubernetes Operator

repo_name: oculus/oculus-operator
repo_url: https://github.com/oculus/oculus-operator
edit_uri: edit/main/operator/docs/docs/

copyright: Copyright &copy; 2024 Oculus Team

theme:
  name: material
  custom_dir: overrides
  language: en
  features:
    - navigation.tabs
    - navigation.tabs.sticky
    - navigation.sections
    - navigation.expand
    - navigation.path
    - navigation.top
    - navigation.footer
    - navigation.indexes
    - toc.follow
    - toc.integrate
    - search.suggest
    - search.highlight
    - search.share
    - content.code.copy
    - content.code.annotate
    - content.tabs.link
  palette:
    - media: "(prefers-color-scheme: light)"
      scheme: default
      primary: blue
      accent: blue
      toggle:
        icon: material/brightness-7
        name: Switch to dark mode
    - media: "(prefers-color-scheme: dark)"
      scheme: slate
      primary: blue
      accent: blue
      toggle:
        icon: material/brightness-4
        name: Switch to light mode
  font:
    text: Roboto
    code: Roboto Mono
  icon:
    repo: fontawesome/brands/github
    logo: material/eye

plugins:
  - search:
      lang:
        - en
        - ru
  - i18n:
      docs_structure: folder
      fallback_to_default: true
      reconfigure_material: true
      reconfigure_search: true
      languages:
        - locale: en
          default: true
          name: English
          build: true
        - locale: ru
          name: Русский
          build: true
          nav_translations:
            Home: Главная
            User Guide: Руководство пользователя
            Developer Guide: Руководство разработчика
            API Reference: Справочник API
            Installation: Установка
            Quickstart: Быстрый старт
            Configuration: Конфигурация
            Components: Компоненты
            Multitenancy: Мультитенантность
            Storage: Хранилище
            Troubleshooting: Устранение неполадок
            Architecture: Архитектура
            Project Structure: Структура проекта
            CRD Specification: Спецификация CRD
            Extending: Расширение
            Testing: Тестирование
            Contributing: Участие в разработке

markdown_extensions:
  - abbr
  - admonition
  - attr_list
  - def_list
  - footnotes
  - md_in_html
  - toc:
      permalink: true
      toc_depth: 3
  - pymdownx.arithmatex:
      generic: true
  - pymdownx.betterem:
      smart_enable: all
  - pymdownx.caret
  - pymdownx.details
  - pymdownx.emoji:
      emoji_index: !!python/name:material.extensions.emoji.twemoji
      emoji_generator: !!python/name:material.extensions.emoji.to_svg
  - pymdownx.highlight:
      anchor_linenums: true
      line_spans: __span
      pygments_lang_class: true
  - pymdownx.inlinehilite
  - pymdownx.keys
  - pymdownx.mark
  - pymdownx.smartsymbols
  - pymdownx.snippets
  - pymdownx.superfences:
      custom_fences:
        - name: mermaid
          class: mermaid
          format: !!python/name:pymdownx.superfences.fence_code_format
  - pymdownx.tabbed:
      alternate_style: true
  - pymdownx.tasklist:
      custom_checkbox: true
  - pymdownx.tilde

extra:
  social:
    - icon: fontawesome/brands/github
      link: https://github.com/oculus/oculus-operator
  version:
    provider: mike
  alternate:
    - name: English
      link: /
      lang: en
    - name: Русский
      link: /ru/
      lang: ru

extra_css:
  - assets/stylesheets/extra.css

nav:
  - Home: index.md
  - User Guide:
    - user-guide/index.md
    - Installation: user-guide/installation.md
    - Quickstart: user-guide/quickstart.md
    - Configuration: user-guide/configuration.md
    - Components:
      - user-guide/components/index.md
      - Mimir: user-guide/components/mimir.md
      - Loki: user-guide/components/loki.md
      - Tempo: user-guide/components/tempo.md
      - Grafana: user-guide/components/grafana.md
      - Gateway: user-guide/components/gateway.md
      - MinIO: user-guide/components/minio.md
    - Multitenancy: user-guide/multitenancy.md
    - Storage: user-guide/storage.md
    - Troubleshooting: user-guide/troubleshooting.md
  - Developer Guide:
    - developer-guide/index.md
    - Architecture: developer-guide/architecture.md
    - Project Structure: developer-guide/project-structure.md
    - CRD Specification: developer-guide/crd-specification.md
    - Extending:
      - developer-guide/extending/index.md
      - Adding Components: developer-guide/extending/adding-components.md
      - Custom Builders: developer-guide/extending/custom-builders.md
      - Custom Renderers: developer-guide/extending/custom-renderers.md
    - Testing: developer-guide/testing.md
    - Contributing: developer-guide/contributing.md
  - API Reference:
    - api-reference/index.md
    - OculusPlatform: api-reference/oculusplatform.md
    - Tenant: api-reference/tenant.md
```

### 3. Create requirements-docs.txt

```text
mkdocs>=1.5.0
mkdocs-material>=9.5.0
mkdocs-static-i18n>=1.2.0
pymdown-extensions>=10.0
mkdocs-mermaid2-plugin>=1.1.0
```

### 4. Create Custom CSS

File: `docs/assets/stylesheets/extra.css`

```css
/* Oculus Documentation Custom Styles */

:root {
  --md-primary-fg-color: #1a73e8;
  --md-primary-fg-color--light: #4285f4;
  --md-primary-fg-color--dark: #1557b0;
  --md-accent-fg-color: #ff5252;
}

[data-md-color-scheme="slate"] {
  --md-primary-fg-color: #4285f4;
  --md-primary-fg-color--light: #5c9aff;
  --md-primary-fg-color--dark: #2962ff;
}

/* Custom code block styling */
.md-typeset pre > code {
  font-size: 0.85em;
}

/* Custom admonition for Oculus-specific notes */
.md-typeset .admonition.oculus,
.md-typeset details.oculus {
  border-color: #1a73e8;
}

.md-typeset .oculus > .admonition-title,
.md-typeset .oculus > summary {
  background-color: rgba(26, 115, 232, 0.1);
}

.md-typeset .oculus > .admonition-title::before,
.md-typeset .oculus > summary::before {
  background-color: #1a73e8;
  -webkit-mask-image: var(--md-admonition-icon--info);
  mask-image: var(--md-admonition-icon--info);
}

/* Table improvements */
.md-typeset table:not([class]) {
  font-size: 0.85em;
}

.md-typeset table:not([class]) th {
  background-color: var(--md-primary-fg-color--light);
  color: white;
}

[data-md-color-scheme="slate"] .md-typeset table:not([class]) th {
  background-color: var(--md-primary-fg-color--dark);
}

/* Navigation improvements */
.md-nav__title {
  font-weight: 600;
}

/* Footer styling */
.md-footer {
  margin-top: 2rem;
}
```

### 5. Create Local Serving Script

File: `scripts/serve-docs.sh`

```bash
#!/bin/bash

# Oculus Operator Documentation - Local Development Server
# This script sets up and runs the documentation locally

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DOCS_DIR="$(dirname "$SCRIPT_DIR")"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}╔════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║   Oculus Operator Documentation Server     ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════╝${NC}"
echo ""

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is required but not installed.${NC}"
    exit 1
fi

# Check if we're in a virtual environment, if not suggest creating one
if [[ -z "${VIRTUAL_ENV}" ]]; then
    echo -e "${YELLOW}Warning: Not running in a virtual environment.${NC}"
    echo -e "${YELLOW}Consider creating one with: python3 -m venv .venv && source .venv/bin/activate${NC}"
    echo ""
fi

# Navigate to docs directory
cd "$DOCS_DIR"

# Install dependencies if needed
if ! python3 -c "import mkdocs_material" &> /dev/null; then
    echo -e "${BLUE}Installing documentation dependencies...${NC}"
    pip install -r requirements-docs.txt
    echo ""
fi

# Parse command line arguments
PORT=${1:-8000}
HOST=${2:-127.0.0.1}

echo -e "${GREEN}Starting documentation server...${NC}"
echo -e "${GREEN}URL: http://${HOST}:${PORT}${NC}"
echo -e "${YELLOW}Press Ctrl+C to stop${NC}"
echo ""

# Start MkDocs development server
mkdocs serve --dev-addr "${HOST}:${PORT}"
```

### 6. Create Placeholder Index Files

#### docs/index.md (English Home)

```markdown
---
title: Home
---

# Oculus Operator Documentation

Welcome to the Oculus Operator documentation. Oculus is a Kubernetes operator for deploying and managing a complete observability platform based on the Grafana stack.

## What is Oculus?

Oculus simplifies the deployment of an enterprise-grade observability stack including:

- **Grafana Mimir** - Scalable, long-term metrics storage
- **Grafana Loki** - Log aggregation system
- **Grafana Tempo** - Distributed tracing backend
- **Grafana** - Visualization and dashboards
- **Oculus Gateway** - Traefik-based API gateway

## Quick Links

<div class="grid cards" markdown>

-   :material-download:{ .lg .middle } __Installation__

    ---

    Get started with Oculus in your Kubernetes cluster

    [:octicons-arrow-right-24: Install](user-guide/installation.md)

-   :material-rocket-launch:{ .lg .middle } __Quickstart__

    ---

    Deploy your first observability platform in minutes

    [:octicons-arrow-right-24: Get started](user-guide/quickstart.md)

-   :material-cog:{ .lg .middle } __Configuration__

    ---

    Learn how to configure Oculus components

    [:octicons-arrow-right-24: Configure](user-guide/configuration.md)

-   :material-code-braces:{ .lg .middle } __Developer Guide__

    ---

    Understand the architecture and contribute

    [:octicons-arrow-right-24: Develop](developer-guide/index.md)

</div>

## Features

- :white_check_mark: **Single CRD deployment** - Deploy entire stack with one manifest
- :white_check_mark: **Multitenancy** - Built-in tenant isolation
- :white_check_mark: **Auto-scaling** - HPA support for all components
- :white_check_mark: **S3 storage** - Use any S3-compatible storage
- :white_check_mark: **mTLS Gateway** - Secure external access

## Getting Help

- [Troubleshooting Guide](user-guide/troubleshooting.md)
- [GitHub Issues](https://github.com/oculus/oculus-operator/issues)
```

#### docs/ru/index.md (Russian Home)

```markdown
---
title: Главная
---

# Документация Oculus Operator

Добро пожаловать в документацию Oculus Operator. Oculus — это Kubernetes оператор для развёртывания и управления полноценной платформой наблюдаемости на основе стека Grafana.

## Что такое Oculus?

Oculus упрощает развёртывание корпоративного стека наблюдаемости, включающего:

- **Grafana Mimir** — масштабируемое долгосрочное хранилище метрик
- **Grafana Loki** — система агрегации логов
- **Grafana Tempo** — бэкенд распределённой трассировки
- **Grafana** — визуализация и дашборды
- **Oculus Gateway** — API-шлюз на базе Traefik

## Быстрые ссылки

<div class="grid cards" markdown>

-   :material-download:{ .lg .middle } __Установка__

    ---

    Начните работу с Oculus в вашем Kubernetes кластере

    [:octicons-arrow-right-24: Установить](user-guide/installation.md)

-   :material-rocket-launch:{ .lg .middle } __Быстрый старт__

    ---

    Разверните платформу наблюдаемости за несколько минут

    [:octicons-arrow-right-24: Начать](user-guide/quickstart.md)

-   :material-cog:{ .lg .middle } __Конфигурация__

    ---

    Узнайте, как настроить компоненты Oculus

    [:octicons-arrow-right-24: Настроить](user-guide/configuration.md)

-   :material-code-braces:{ .lg .middle } __Руководство разработчика__

    ---

    Изучите архитектуру и внесите свой вклад

    [:octicons-arrow-right-24: Разработка](developer-guide/index.md)

</div>

## Возможности

- :white_check_mark: **Развёртывание одним CRD** — весь стек одним манифестом
- :white_check_mark: **Мультитенантность** — встроенная изоляция тенантов
- :white_check_mark: **Автомасштабирование** — поддержка HPA для всех компонентов
- :white_check_mark: **S3 хранилище** — любое S3-совместимое хранилище
- :white_check_mark: **mTLS Gateway** — безопасный внешний доступ

## Получение помощи

- [Устранение неполадок](user-guide/troubleshooting.md)
- [GitHub Issues](https://github.com/oculus/oculus-operator/issues)
```

### 7. Create Section Index Placeholders

Create minimal index.md files for each section:

**docs/user-guide/index.md:**
```markdown
# User Guide

This section contains guides for installing, configuring, and using Oculus.
```

**docs/developer-guide/index.md:**
```markdown
# Developer Guide

This section contains technical documentation for developers.
```

**docs/api-reference/index.md:**
```markdown
# API Reference

This section contains the complete API reference for Oculus CRDs.
```

Create Russian equivalents in `docs/ru/` directories.

## Implementation Steps

1. **Create all directories** as listed above
2. **Create mkdocs.yml** with complete configuration
3. **Create requirements-docs.txt**
4. **Create custom CSS file**
5. **Create serve-docs.sh script** and make it executable
6. **Create all index.md placeholder files**
7. **Test the setup**

## Validation

After completing setup:

```bash
# Navigate to docs directory
cd operator/docs

# Install dependencies
pip install -r requirements-docs.txt

# Test build
mkdocs build

# Start local server
./scripts/serve-docs.sh
```

Expected:
- Build completes without errors
- Server starts on http://127.0.0.1:8000
- Both English and Russian versions accessible
- Language switcher works
- Dark/light theme toggle works

## Common Issues

### Issue: i18n plugin not found
**Solution:** Ensure `mkdocs-static-i18n` is installed

### Issue: Mermaid diagrams not rendering
**Solution:** Ensure `mkdocs-mermaid2-plugin` is installed and configured

### Issue: Build fails with navigation errors
**Solution:** Ensure all referenced files in nav exist

## Next Steps

After completing this setup:
1. Verify local documentation works
2. Proceed to `02_user_guide_en.md` to create user documentation

