# Stage 1: Setup Russian Structure and Translate Home Page

## Objective

Set up the Russian documentation directory structure and translate the main home page.

## Files to Create/Translate

| Source (English) | Target (Russian) |
|------------------|------------------|
| `docs/index.md` | `docs/ru/index.md` |

## Prerequisites

- English documentation exists in `operator/docs/docs/`
- MkDocs is configured with i18n plugin
- Review `TERMINOLOGY.md` before starting

## Task 1: Create Directory Structure

Create the Russian documentation directories:

```bash
cd operator/docs/docs

mkdir -p ru/user-guide/components
mkdir -p ru/developer-guide/extending
mkdir -p ru/api-reference
```

## Task 2: Translate Home Page

### Source File

`docs/index.md` - English home page

### Target File

`docs/ru/index.md` - Russian home page

### Translation Instructions

1. **Page title and metadata:**
```markdown
---
title: Главная
---

# Документация Oculus Operator
```

2. **Introduction paragraph:**
   - Translate the welcome message
   - Keep product name "Oculus Operator" in English
   - Keep component names (Mimir, Loki, Tempo, Grafana) in English

3. **Feature list:**
   - Translate feature descriptions
   - Keep technical terms in English

4. **Quick links cards:**
   - Translate card titles and descriptions
   - Keep link paths unchanged (i18n plugin handles routing)

### Example Translation

**English:**
```markdown
# Oculus Operator Documentation

Welcome to the Oculus Operator documentation. Oculus is a Kubernetes operator for deploying and managing a complete observability platform based on the Grafana stack.

## What is Oculus?

Oculus simplifies the deployment of an enterprise-grade observability stack including:

- **Grafana Mimir** - Scalable, long-term metrics storage
- **Grafana Loki** - Log aggregation system
```

**Russian:**
```markdown
# Документация Oculus Operator

Добро пожаловать в документацию Oculus Operator. Oculus — это Kubernetes оператор для развёртывания и управления полноценной платформой наблюдаемости на основе стека Grafana.

## Что такое Oculus?

Oculus упрощает развёртывание корпоративного стека наблюдаемости, включающего:

- **Grafana Mimir** — масштабируемое долгосрочное хранилище метрик
- **Grafana Loki** — система агрегации логов
```

### Navigation Cards Translation

**English:**
```markdown
-   :material-download:{ .lg .middle } __Installation__

    ---

    Get started with Oculus in your Kubernetes cluster

    [:octicons-arrow-right-24: Install](user-guide/installation.md)
```

**Russian:**
```markdown
-   :material-download:{ .lg .middle } __Установка__

    ---

    Начните работу с Oculus в вашем Kubernetes кластере

    [:octicons-arrow-right-24: Установить](user-guide/installation.md)
```

### Features List Translation

**English:**
```markdown
## Features

- :white_check_mark: **Single CRD deployment** - Deploy entire stack with one manifest
- :white_check_mark: **Multitenancy** - Built-in tenant isolation
```

**Russian:**
```markdown
## Возможности

- :white_check_mark: **Развёртывание одним CRD** — весь стек одним манифестом
- :white_check_mark: **Мультитенантность** — встроенная изоляция тенантов
```

### Getting Help Section

**English:**
```markdown
## Getting Help

- [Troubleshooting Guide](user-guide/troubleshooting.md)
- [GitHub Issues](https://github.com/oculus/oculus-operator/issues)
```

**Russian:**
```markdown
## Получение помощи

- [Устранение неполадок](user-guide/troubleshooting.md)
- [GitHub Issues](https://github.com/oculus/oculus-operator/issues)
```

## Task 3: Create Placeholder Index Files

Create minimal placeholder files for each section (will be translated in later stages):

### docs/ru/user-guide/index.md
```markdown
---
title: Руководство пользователя
---

# Руководство пользователя

Этот раздел содержит руководства по установке, настройке и использованию Oculus.

!!! note "В процессе перевода"
    Перевод этого раздела ещё не завершён.
```

### docs/ru/developer-guide/index.md
```markdown
---
title: Руководство разработчика
---

# Руководство разработчика

Этот раздел содержит техническую документацию для разработчиков.

!!! note "В процессе перевода"
    Перевод этого раздела ещё не завершён.
```

### docs/ru/api-reference/index.md
```markdown
---
title: Справочник API
---

# Справочник API

Этот раздел содержит полный справочник API для Oculus CRD.

!!! note "В процессе перевода"
    Перевод этого раздела ещё не завершён.
```

## Validation

After completing this stage:

1. **Build test:**
```bash
cd operator/docs
mkdocs build --strict
```

2. **Visual verification:**
```bash
mkdocs serve
# Open http://127.0.0.1:8000
# Switch to Russian language
# Verify home page displays correctly
```

3. **Checklist:**
- [ ] Russian home page accessible
- [ ] Language switcher works
- [ ] Navigation shows Russian labels
- [ ] All links work
- [ ] No build warnings

## Common Issues

### Issue: Russian text not displaying
**Solution:** Ensure file is saved with UTF-8 encoding

### Issue: Language switcher missing
**Solution:** Verify i18n plugin configuration in mkdocs.yml

### Issue: Navigation labels not translated
**Solution:** Check `nav_translations` in mkdocs.yml i18n settings

## Next Stage

After completing this stage, proceed to `02_user_guide_core.md` for translating core user guide pages.


