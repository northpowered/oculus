# Russian Translation Terminology Guide

## Overview

This document defines the standard translations for common terms used throughout the Oculus Operator documentation. Consistency is critical for professional documentation.

## General Rules

1. **Keep English for:**
   - Kubernetes resource types (Pod, Deployment, Service, ConfigMap, Secret)
   - Product names (Mimir, Loki, Tempo, Grafana, Oculus, Traefik)
   - Technical protocols and formats (YAML, JSON, HTTP, gRPC, S3)
   - CLI tools and commands (kubectl, helm, pip)
   - Code identifiers (field names, class names, function names)

2. **Translate to Russian:**
   - Conceptual explanations
   - UI labels and navigation
   - Admonition titles
   - Section headings (when appropriate)

3. **Use formal "вы" (plural you)**

## Core Terminology

### Navigation and Structure

| English | Russian | Notes |
|---------|---------|-------|
| Home | Главная | Navigation label |
| User Guide | Руководство пользователя | |
| Developer Guide | Руководство разработчика | |
| API Reference | Справочник API | |
| Getting Started | Начало работы | |
| Next Steps | Следующие шаги | |
| See also | См. также | |
| Table of Contents | Содержание | |
| Overview | Обзор | |
| Introduction | Введение | |

### Installation and Setup

| English | Russian | Notes |
|---------|---------|-------|
| Installation | Установка | |
| Prerequisites | Предварительные требования | |
| Requirements | Требования | |
| Quickstart | Быстрый старт | |
| Quick Start Guide | Руководство по быстрому старту | |
| Setup | Настройка | |
| Configuration | Конфигурация | |
| Deploy | Развернуть / Развёртывание | verb / noun |
| Deployment | Развёртывание | As concept; keep "Deployment" for K8s resource |
| Upgrade | Обновление | |
| Uninstall | Удаление | |

### Technical Concepts

| English | Russian | Notes |
|---------|---------|-------|
| Cluster | Кластер | |
| Namespace | Пространство имён | |
| Node | Нода / Узел | Both acceptable |
| Replica | Реплика | |
| Scaling | Масштабирование | |
| Autoscaling | Автомасштабирование | |
| Load Balancing | Балансировка нагрузки | |
| Health Check | Проверка состояния | |
| Endpoint | Эндпоинт | Transliteration preferred |
| Backend | Бэкенд | Transliteration |
| Frontend | Фронтенд | Transliteration |
| Gateway | Шлюз | Or keep "Gateway" in context of Oculus Gateway |

### Storage

| English | Russian | Notes |
|---------|---------|-------|
| Storage | Хранилище | |
| Bucket | Бакет | Transliteration for S3 |
| Persistence | Персистентность | Or "постоянное хранение" |
| Persistent Volume | Постоянный том | Or keep "Persistent Volume" |
| Object Storage | Объектное хранилище | |

### Observability

| English | Russian | Notes |
|---------|---------|-------|
| Observability | Наблюдаемость | |
| Metrics | Метрики | |
| Logs | Логи | |
| Traces | Трейсы | Or "трассировки" |
| Tracing | Трассировка | |
| Dashboard | Дашборд | Or "панель мониторинга" |
| Alert | Алерт / Оповещение | |
| Alerting | Оповещение | |
| Monitoring | Мониторинг | |

### Multitenancy

| English | Russian | Notes |
|---------|---------|-------|
| Multitenancy | Мультитенантность | |
| Tenant | Тенант | Transliteration preferred |
| Isolation | Изоляция | |
| Quota | Квота | |
| Limits | Лимиты / Ограничения | |

### Security

| English | Russian | Notes |
|---------|---------|-------|
| Authentication | Аутентификация | |
| Authorization | Авторизация | |
| Certificate | Сертификат | |
| Secret | Secret | Keep English for K8s resource |
| Credentials | Учётные данные | |
| TLS | TLS | Keep abbreviation |
| mTLS | mTLS | Keep abbreviation |

### Development

| English | Russian | Notes |
|---------|---------|-------|
| Architecture | Архитектура | |
| Component | Компонент | |
| Module | Модуль | |
| Handler | Обработчик | |
| Builder | Билдер | Or "построитель" |
| Renderer | Рендерер | Transliteration |
| Generator | Генератор | |
| Template | Шаблон | |
| Pattern | Паттерн | Or "шаблон проектирования" |
| Interface | Интерфейс | |
| Implementation | Реализация | |

### Actions and States

| English | Russian | Notes |
|---------|---------|-------|
| Create | Создать | |
| Update | Обновить | |
| Delete | Удалить | |
| Enable | Включить | |
| Disable | Отключить | |
| Configure | Настроить | |
| Verify | Проверить | |
| Running | Работает / Запущен | |
| Pending | Ожидание | |
| Failed | Ошибка | |
| Ready | Готов | |

### Documentation Elements

| English | Russian | Notes |
|---------|---------|-------|
| Example | Пример | |
| Note | Примечание | |
| Tip | Совет | |
| Warning | Предупреждение | |
| Danger | Внимание | Or "Опасность" |
| Important | Важно | |
| Info | Информация | |
| Default | По умолчанию | |
| Required | Обязательно | |
| Optional | Опционально | |

### Common Phrases

| English | Russian |
|---------|---------|
| For more information, see... | Подробнее см. ... |
| Before you begin | Перед началом работы |
| In this guide | В этом руководстве |
| The following example shows... | Следующий пример показывает... |
| Make sure that... | Убедитесь, что... |
| If you want to... | Если вы хотите... |
| You can also... | Вы также можете... |
| For example | Например |
| As shown below | Как показано ниже |
| Expected output | Ожидаемый вывод |

## Admonition Translations

Always add Russian title to admonitions:

```markdown
# English
!!! note
    Content here

# Russian
!!! note "Примечание"
    Контент здесь

!!! tip "Совет"
    ...

!!! warning "Предупреждение"
    ...

!!! danger "Внимание"
    ...

!!! example "Пример"
    ...

!!! info "Информация"
    ...

??? note "Примечание"  # Collapsible
    ...
```

## Link Translations

Internal links should point to Russian versions:

```markdown
# English
[Installation](user-guide/installation.md)

# Russian (same path, i18n plugin handles it)
[Установка](user-guide/installation.md)
```

## Code Comments

Code comments inside examples should remain in English:

```yaml
# This comment stays in English
apiVersion: oculus.io/v1
kind: OculusPlatform
```

## Adding New Terms

When you encounter a term not in this glossary:

1. Check if there's an established translation in the Russian tech community
2. Prefer transliteration for new technical terms
3. Document your decision in this file
4. Use consistently throughout all documents

## Regional Considerations

- Use Russian technical terminology conventions
- Prefer commonly used transliterations over literal translations
- When in doubt, keep the English term


