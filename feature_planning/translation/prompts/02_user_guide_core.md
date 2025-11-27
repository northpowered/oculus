# Stage 2: Translate User Guide Core Pages

## Objective

Translate the core user guide pages: index, installation, quickstart, and configuration.

## Files to Translate

| Source (English) | Target (Russian) |
|------------------|------------------|
| `docs/user-guide/index.md` | `docs/ru/user-guide/index.md` |
| `docs/user-guide/installation.md` | `docs/ru/user-guide/installation.md` |
| `docs/user-guide/quickstart.md` | `docs/ru/user-guide/quickstart.md` |
| `docs/user-guide/configuration.md` | `docs/ru/user-guide/configuration.md` |

## Prerequisites

- Stage 1 completed
- Review `TERMINOLOGY.md` for standard translations

## Translation Guidelines for This Stage

### Key Terms

| English | Russian |
|---------|---------|
| Installation | Установка |
| Prerequisites | Предварительные требования |
| Quickstart | Быстрый старт |
| Configuration | Конфигурация |
| Deploy | Развернуть |
| Verify | Проверить |

### Code Blocks

**Keep ALL code blocks unchanged:**

```yaml
# This stays exactly as is
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: my-platform
```

### Admonitions

Always add Russian titles:

```markdown
!!! note "Примечание"
    Содержимое примечания

!!! warning "Предупреждение"
    Содержимое предупреждения

!!! tip "Совет"
    Содержимое совета
```

---

## File 1: docs/ru/user-guide/index.md

### Translation Template

```markdown
---
title: Руководство пользователя
---

# Руководство пользователя

Этот раздел содержит руководства по установке, настройке и использованию Oculus Operator.

## Содержание

- [Установка](installation.md) — установка оператора в Kubernetes кластер
- [Быстрый старт](quickstart.md) — развёртывание первой платформы
- [Конфигурация](configuration.md) — настройка компонентов
- [Компоненты](components/index.md) — документация по компонентам
- [Мультитенантность](multitenancy.md) — настройка многопользовательского режима
- [Хранилище](storage.md) — настройка S3 хранилища
- [Устранение неполадок](troubleshooting.md) — решение проблем
```

---

## File 2: docs/ru/user-guide/installation.md

### Section-by-Section Translation

#### Title and Introduction

**English:**
```markdown
# Installation

This guide covers installing the Oculus Operator in your Kubernetes cluster.
```

**Russian:**
```markdown
# Установка

Это руководство описывает установку Oculus Operator в вашем Kubernetes кластере.
```

#### Prerequisites Section

**English:**
```markdown
## Prerequisites

Before installing Oculus, ensure you have:

- Kubernetes cluster version 1.25 or later
- `kubectl` configured to communicate with your cluster
- Helm v3.x (for Helm installation)
- Cluster admin permissions
- S3-compatible object storage (AWS S3, MinIO, etc.)
```

**Russian:**
```markdown
## Предварительные требования

Перед установкой Oculus убедитесь, что у вас есть:

- Kubernetes кластер версии 1.25 или выше
- `kubectl`, настроенный для работы с вашим кластером
- Helm v3.x (для установки через Helm)
- Права администратора кластера
- S3-совместимое объектное хранилище (AWS S3, MinIO и др.)
```

#### Admonitions

**English:**
```markdown
!!! info "Storage Requirements"
    Oculus requires S3-compatible storage for metrics, logs, and traces.
```

**Russian:**
```markdown
!!! info "Требования к хранилищу"
    Oculus требует S3-совместимое хранилище для метрик, логов и трейсов.
```

#### Tabs (Installation Methods)

**English:**
```markdown
=== "Helm (Recommended)"

    ### Add Helm Repository

    ```bash
    helm repo add oculus https://oculus.github.io/charts
    ```
```

**Russian:**
```markdown
=== "Helm (Рекомендуется)"

    ### Добавление Helm репозитория

    ```bash
    helm repo add oculus https://oculus.github.io/charts
    ```
```

#### Expected Output Sections

**English:**
```markdown
Expected output:
```

**Russian:**
```markdown
Ожидаемый вывод:
```

#### Upgrade/Uninstall Sections

**English:**
```markdown
## Upgrade

To upgrade the operator:
```

**Russian:**
```markdown
## Обновление

Для обновления оператора:
```

**English:**
```markdown
## Uninstall

To completely remove Oculus:
```

**Russian:**
```markdown
## Удаление

Для полного удаления Oculus:
```

---

## File 3: docs/ru/user-guide/quickstart.md

### Section-by-Section Translation

#### Title

**English:**
```markdown
# Quickstart

Get your first Oculus platform running in minutes.
```

**Russian:**
```markdown
# Быстрый старт

Запустите вашу первую платформу Oculus за несколько минут.
```

#### Steps

**English:**
```markdown
## Step 1: Create OculusPlatform Resource
```

**Russian:**
```markdown
## Шаг 1: Создание ресурса OculusPlatform
```

**Note:** Keep "OculusPlatform" in English as it's a CRD name.

#### Verification Steps

**English:**
```markdown
## Verify Deployment

Check that all pods are running:
```

**Russian:**
```markdown
## Проверка развёртывания

Убедитесь, что все Pod'ы запущены:
```

---

## File 4: docs/ru/user-guide/configuration.md

### Section-by-Section Translation

#### Title and Overview

**English:**
```markdown
# Configuration

This guide explains how to configure your Oculus platform using the OculusPlatform CRD.
```

**Russian:**
```markdown
# Конфигурация

Это руководство описывает настройку платформы Oculus с помощью OculusPlatform CRD.
```

#### Configuration Sections

**English:**
```markdown
## Storage Configuration

Configure S3-compatible object storage for persistent data.
```

**Russian:**
```markdown
## Конфигурация хранилища

Настройте S3-совместимое объектное хранилище для постоянных данных.
```

#### Field Descriptions Table

**English:**
```markdown
| Field | Type | Default | Description |
|-------|------|---------|-------------|
| enabled | boolean | true | Enable the component |
```

**Russian:**
```markdown
| Поле | Тип | По умолчанию | Описание |
|------|-----|--------------|----------|
| enabled | boolean | true | Включить компонент |
```

**Note:** Keep field names (enabled, boolean) in English!

#### Complete Example Section

**English:**
```markdown
## Complete Example

Here's a fully configured OculusPlatform:
```

**Russian:**
```markdown
## Полный пример

Ниже приведён полностью настроенный OculusPlatform:
```

---

## Quality Checklist

After translating all files:

- [ ] All YAML/code blocks unchanged
- [ ] All field names in English
- [ ] All admonitions have Russian titles
- [ ] Tabs have Russian labels
- [ ] Internal links work
- [ ] Terminology matches TERMINOLOGY.md
- [ ] No machine translation artifacts

## Validation

```bash
cd operator/docs
mkdocs build --strict
mkdocs serve
```

Navigate to:
- http://127.0.0.1:8000/ru/user-guide/
- http://127.0.0.1:8000/ru/user-guide/installation/
- http://127.0.0.1:8000/ru/user-guide/quickstart/
- http://127.0.0.1:8000/ru/user-guide/configuration/

## Next Stage

After completing this stage, proceed to `03_user_guide_components.md` for component documentation.


