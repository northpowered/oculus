# Agent Prompt: Create Russian Translation of Documentation

## Objective

Create Russian translations of all documentation while maintaining technical accuracy and natural language flow.

## Context

You are translating the Oculus Operator documentation from English to Russian. The translation should be professional, technically accurate, and read naturally in Russian.

## Current State

- Complete English documentation exists in `docs/`
- Placeholder Russian files exist in `docs/ru/`
- Need complete Russian translations of all sections

## Task

Translate all documentation sections to Russian.

## Translation Guidelines

### General Principles

1. **Keep technical terms in English:**
   - Kubernetes, Pod, Deployment, Service, ConfigMap
   - API, CRD, YAML, JSON, S3
   - Component names: Mimir, Loki, Tempo, Grafana, Traefik
   - Oculus (product name)

2. **Translate conceptual terms:**
   - Installation → Установка
   - Configuration → Конфигурация
   - Getting started → Начало работы
   - Troubleshooting → Устранение неполадок

3. **Keep all code examples unchanged**

4. **Maintain the same structure as English**

5. **Use formal "вы" form (plural you)**

### Terminology Reference

| English | Russian |
|---------|---------|
| Overview | Обзор |
| Prerequisites | Предварительные требования |
| Installation | Установка |
| Quickstart | Быстрый старт |
| Configuration | Конфигурация |
| User Guide | Руководство пользователя |
| Developer Guide | Руководство разработчика |
| API Reference | Справочник API |
| Architecture | Архитектура |
| Component | Компонент |
| Components | Компоненты |
| Storage | Хранилище |
| Multitenancy | Мультитенантность |
| Tenant | Тенант |
| Troubleshooting | Устранение неполадок |
| Next Steps | Следующие шаги |
| Example | Пример |
| Note | Примечание |
| Warning | Предупреждение |
| Tip | Совет |
| Important | Важно |
| Required | Обязательно |
| Optional | Опционально |
| Default | По умолчанию |
| Cluster | Кластер |
| Namespace | Пространство имён |
| Secret | Secret (Kubernetes) |
| Deployment | Deployment (Kubernetes) |
| Scaling | Масштабирование |
| Replica | Реплика |
| Gateway | Шлюз / Gateway |
| Metrics | Метрики |
| Logs | Логи |
| Traces | Трейсы / Трассировки |
| Dashboard | Дашборд / Панель мониторинга |

### Admonition Translations

| English | Russian |
|---------|---------|
| `!!! note` | `!!! note "Примечание"` |
| `!!! tip` | `!!! tip "Совет"` |
| `!!! warning` | `!!! warning "Предупреждение"` |
| `!!! danger` | `!!! danger "Внимание"` |
| `!!! example` | `!!! example "Пример"` |
| `!!! info` | `!!! info "Информация"` |

## Files to Translate

### User Guide

1. `docs/ru/index.md` - Home page
2. `docs/ru/user-guide/index.md` - User guide overview
3. `docs/ru/user-guide/installation.md` - Installation guide
4. `docs/ru/user-guide/quickstart.md` - Quickstart guide
5. `docs/ru/user-guide/configuration.md` - Configuration guide
6. `docs/ru/user-guide/components/index.md` - Components overview
7. `docs/ru/user-guide/components/mimir.md`
8. `docs/ru/user-guide/components/loki.md`
9. `docs/ru/user-guide/components/tempo.md`
10. `docs/ru/user-guide/components/grafana.md`
11. `docs/ru/user-guide/components/gateway.md`
12. `docs/ru/user-guide/components/minio.md`
13. `docs/ru/user-guide/multitenancy.md`
14. `docs/ru/user-guide/storage.md`
15. `docs/ru/user-guide/troubleshooting.md`

### Developer Guide

1. `docs/ru/developer-guide/index.md`
2. `docs/ru/developer-guide/architecture.md`
3. `docs/ru/developer-guide/project-structure.md`
4. `docs/ru/developer-guide/crd-specification.md`
5. `docs/ru/developer-guide/extending/index.md`
6. `docs/ru/developer-guide/extending/adding-components.md`
7. `docs/ru/developer-guide/extending/custom-builders.md`
8. `docs/ru/developer-guide/extending/custom-renderers.md`
9. `docs/ru/developer-guide/testing.md`
10. `docs/ru/developer-guide/contributing.md`

### API Reference

1. `docs/ru/api-reference/index.md`
2. `docs/ru/api-reference/oculusplatform.md`
3. `docs/ru/api-reference/tenant.md`

## Translation Example

### English (docs/user-guide/installation.md)

```markdown
# Installation

This guide covers installing the Oculus Operator in your Kubernetes cluster.

## Prerequisites

Before installing Oculus, ensure you have:

- Kubernetes cluster version 1.25 or later
- `kubectl` configured to communicate with your cluster

!!! warning
    Oculus requires S3-compatible storage for production use.
```

### Russian (docs/ru/user-guide/installation.md)

```markdown
# Установка

Это руководство описывает установку Oculus Operator в вашем Kubernetes кластере.

## Предварительные требования

Перед установкой Oculus убедитесь, что у вас есть:

- Kubernetes кластер версии 1.25 или выше
- `kubectl`, настроенный для работы с вашим кластером

!!! warning "Предупреждение"
    Oculus требует S3-совместимое хранилище для production использования.
```

## Implementation Steps

1. Create directory structure in `docs/ru/`
2. Translate `index.md` (home page)
3. Translate all user guide pages
4. Translate all developer guide pages
5. Translate API reference pages
6. Review translations for consistency

## Quality Checklist

For each translated page, verify:

- [ ] All headings are translated appropriately
- [ ] Technical terms are kept in English where appropriate
- [ ] Code examples are unchanged
- [ ] Links point to Russian versions (`/ru/...`)
- [ ] Admonitions have Russian titles
- [ ] Navigation works correctly
- [ ] No machine translation artifacts
- [ ] Natural Russian language flow

## Common Mistakes to Avoid

1. **Don't translate Kubernetes resource kinds:**
   - ❌ "Создайте Развёртывание"
   - ✅ "Создайте Deployment"

2. **Don't translate field names in YAML:**
   - ❌ `реплики: 3`
   - ✅ `replicas: 3`

3. **Don't translate command-line tools:**
   - ❌ "Запустите кубектл"
   - ✅ "Запустите `kubectl`"

4. **Keep consistent terminology:**
   - Choose one translation and use it throughout
   - Document terminology choices

## Testing

After translation:

1. Run `mkdocs build` to verify no errors
2. Run `mkdocs serve` and test Russian pages
3. Verify language switcher works
4. Check all internal links

## Next Steps

After completing translations:
1. Review with native Russian speaker
2. Proceed to `06_scripts_and_ci.md`

