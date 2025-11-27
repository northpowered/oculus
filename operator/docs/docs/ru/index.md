---
title: Главная
---

# Документация Oculus Operator

Добро пожаловать в документацию Oculus Operator. Oculus — это Kubernetes оператор для развёртывания и управления полной платформой наблюдаемости на базе стека Grafana.

## Что такое Oculus?

Oculus упрощает развёртывание корпоративного стека наблюдаемости, включающего:

- **Grafana Mimir** - Масштабируемое долгосрочное хранилище метрик
- **Grafana Loki** - Система агрегации логов
- **Grafana Tempo** - Бэкенд распределённой трассировки
- **Grafana** - Визуализация и дашборды
- **Oculus Gateway** - API шлюз на базе Traefik

## Быстрые ссылки

<div class="grid cards" markdown>

-   :material-download:{ .lg .middle } __Установка__

    ---

    Начните работу с Oculus в вашем Kubernetes кластере

    [:octicons-arrow-right-24: Установить](user-guide/installation.md)

-   :material-rocket-launch:{ .lg .middle } __Быстрый старт__

    ---

    Разверните вашу первую платформу наблюдаемости за несколько минут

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

- :white_check_mark: **Развёртывание одним CRD** - Разверните весь стек одним манифестом
- :white_check_mark: **Мультитенантность** - Встроенная изоляция тенантов
- :white_check_mark: **Автомасштабирование** - Поддержка HPA для всех компонентов
- :white_check_mark: **S3 хранилище** - Используйте любое S3-совместимое хранилище
- :white_check_mark: **mTLS Gateway** - Безопасный внешний доступ

## Получение помощи

- [Руководство по устранению неполадок](user-guide/troubleshooting.md)
- [GitHub Issues](https://github.com/oculus/oculus-operator/issues)
