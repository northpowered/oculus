---
title: Руководство разработчика
---

# Руководство разработчика

Добро пожаловать в руководство разработчика Oculus Operator. Этот раздел описывает внутреннюю архитектуру, организацию кода и способы внесения вклада в проект.

## Обзор

Oculus Operator построен с использованием современных технологий Python:

- **Python 3.13+** — основной язык программирования
- **Kopf** — фреймворк для Kubernetes операторов
- **Pydantic** — валидация данных и управление настройками
- **kubernetes-client** — взаимодействие с Kubernetes API
- **uv** — быстрый менеджер пакетов Python

## Быстрые ссылки

<div class="grid cards" markdown>

-   :material-sitemap:{ .lg .middle } __Архитектура__

    ---

    Высокоуровневый дизайн системы

    [:octicons-arrow-right-24: Смотреть архитектуру](architecture.md)

-   :material-folder-outline:{ .lg .middle } __Структура проекта__

    ---

    Организация кодовой базы

    [:octicons-arrow-right-24: Изучить структуру](project-structure.md)

-   :material-api:{ .lg .middle } __Спецификация CRD__

    ---

    Детали Custom Resource Definition

    [:octicons-arrow-right-24: API документация](crd-specification.md)

-   :material-puzzle:{ .lg .middle } __Расширение__

    ---

    Добавление новых функций и компонентов

    [:octicons-arrow-right-24: Узнать как](extending/index.md)

-   :material-test-tube:{ .lg .middle } __Тестирование__

    ---

    Запуск и написание тестов

    [:octicons-arrow-right-24: Руководство по тестам](testing.md)

-   :material-account-group:{ .lg .middle } __Участие в разработке__

    ---

    Присоединяйтесь к разработке

    [:octicons-arrow-right-24: Внести вклад](contributing.md)

</div>

## Ключевые концепции

### Паттерн оператора

Oculus Operator реализует паттерн Kubernetes Operator для управления пользовательскими ресурсами:

1. **Отслеживание** ресурсов `OculusPlatform` и `Tenant`
2. **Реакция** на события создания/обновления/удаления
3. **Согласование** желаемого состояния с фактическим
4. **Отчётность** о статусе обратно в ресурс

### Архитектура компонентов

```mermaid
graph TD
    subgraph "Kubernetes API"
        CRD[OculusPlatform CRD]
        K8S[Kubernetes Resources]
    end
    
    subgraph "Oculus Operator"
        H[Kopf Handlers]
        M[DeploymentManager]
        B[Component Builders]
        G[Resource Generators]
        R[Config Renderers]
    end
    
    CRD -->|Events| H
    H -->|Orchestrate| M
    M -->|Build| B
    B -->|Generate| G
    B -->|Render| R
    G -->|Create/Update| K8S
    R -->|ConfigMaps| K8S
    
    style H fill:#bbf
    style M fill:#bfb
    style B fill:#fbf
```

### Поток событий

```mermaid
sequenceDiagram
    participant K8s as Kubernetes API
    participant Kopf as Kopf Framework
    participant Handler as Event Handler
    participant Manager as DeploymentManager
    participant Builder as ComponentBuilder
    participant K8sAPI as Kubernetes API

    K8s->>Kopf: Ресурс создан/обновлён
    Kopf->>Handler: Вызов обработчика события
    Handler->>Handler: Валидация Spec
    Handler->>Manager: Развёртывание платформы
    Manager->>Manager: Создание Namespace
    Manager->>Manager: Развёртывание Secrets
    Manager->>Builder: Построение компонентов
    Builder->>Builder: Генерация ресурсов
    Builder->>K8sAPI: Применение ресурсов
    K8sAPI-->>Manager: Ресурсы созданы
    Manager-->>Handler: Развёртывание завершено
    Handler->>K8s: Обновление статуса
```

## Настройка окружения разработки

### Требования

- **Python 3.13+**
- **uv** — [Установка uv](https://docs.astral.sh/uv/)
- **kubectl** — Kubernetes CLI
- **Docker** — для сборки образов
- **Kubernetes кластер** — для тестирования (kind, minikube или реальный кластер)

### Быстрый старт

```bash
# Клонирование репозитория
git clone https://github.com/oculus/oculus-operator.git
cd oculus-operator/operator

# Установка зависимостей с uv
uv sync --all-groups

# Применение CRD к кластеру
kubectl apply -f k8s/crd.yaml

# Локальный запуск оператора
uv run kopf run oculus_operator/main.py --verbose
```

### Разработка с uv

```bash
# Установка зависимостей
uv sync

# Установка с dev-зависимостями
uv sync --group dev

# Установка с зависимостями для документации
uv sync --group docs

# Запуск оператора
uv run kopf run oculus_operator/main.py

# Запуск тестов
uv run pytest

# Запуск конкретного теста
uv run pytest tests/test_handlers.py::test_create_platform

# Форматирование кода
uv run black oculus_operator/
uv run isort oculus_operator/

# Проверка типов
uv run mypy oculus_operator/

# Линтинг
uv run flake8 oculus_operator/
```

## Основные компоненты

### Обработчики (Handlers)

Обработчики событий Kopf в `handlers.py`:

| Обработчик | Декоратор | Назначение |
|------------|-----------|------------|
| `validate_oculus_platform` | `@kopf.on.validate` | Webhook валидация |
| `create_platform_handler` | `@kopf.on.create` | Обработка новых платформ |
| `update_platform_handler` | `@kopf.on.update` | Обработка обновлений платформы |
| `delete_platform_handler` | `@kopf.on.delete` | Обработка удаления платформы |
| `reconcile_platform` | `@kopf.timer` | Периодическое согласование |

### Менеджер развёртывания

`OculusDeploymentManager` оркестрирует развёртывание:

```python
class OculusDeploymentManager:
    def deploy_namespace(self, namespace: str) -> bool
    def deploy_secrets(self, namespace: str, spec: OculusSpec) -> bool
    def deploy_all_resources(self, namespace: str, spec: OculusSpec) -> bool
    def update_resources(self, namespace: str, spec: OculusSpec) -> bool
    def cleanup_resources(self, namespace: str, name: str) -> bool
```

### Построители компонентов (Component Builders)

Каждый компонент имеет свой класс построителя:

- `MimirBuilder` — ресурсы Grafana Mimir
- `LokiBuilder` — ресурсы Grafana Loki
- `TempoBuilder` — ресурсы Grafana Tempo
- `GrafanaBuilder` — ресурсы Grafana
- `GatewayBuilder` — ресурсы Traefik Gateway
- `ConsulBuilder` — ресурсы Consul
- `MinIOBuilder` — ресурсы MinIO

### Генераторы ресурсов (Resource Generators)

Универсальные генераторы ресурсов:

- `DeploymentGenerator` — Kubernetes Deployments
- `StatefulSetGenerator` — Kubernetes StatefulSets
- `ServiceGenerator` — Kubernetes Services
- `ConfigMapGenerator` — Kubernetes ConfigMaps
- `RBACGenerator` — RBAC ресурсы
- `JobGenerator` — Kubernetes Jobs

### Рендереры конфигураций (Config Renderers)

Рендеринг конфигураций компонентов:

- `MimirRenderer` — конфигурация Mimir
- `LokiRenderer` — конфигурация Loki
- `TempoRenderer` — конфигурация Tempo
- `GrafanaRenderer` — источники данных Grafana
- `TraefikRenderer` — динамическая конфигурация Traefik

## Технологический стек

| Категория | Технология | Назначение |
|-----------|-----------|------------|
| **Язык** | Python 3.13 | Основная реализация |
| **Фреймворк** | Kopf | Фреймворк оператора |
| **Валидация** | Pydantic v2 | Модели данных и валидация |
| **K8s клиент** | kubernetes-client | Kubernetes API |
| **Менеджер пакетов** | uv | Управление зависимостями |
| **Тестирование** | pytest | Фреймворк тестирования |
| **Качество кода** | black, isort, flake8, mypy | Линтинг и форматирование |
| **Метрики** | prometheus-client | Метрики оператора |

## Структура документации

Это руководство разработчика организовано следующим образом:

1. **[Архитектура](architecture.md)** — высокоуровневый дизайн системы
2. **[Структура проекта](project-structure.md)** — организация кода
3. **[Спецификация CRD](crd-specification.md)** — справочник API
4. **[Расширение](extending/index.md)** — руководства по расширению
5. **[Тестирование](testing.md)** — практики тестирования
6. **[Участие в разработке](contributing.md)** — рекомендации по внесению вклада

## Получение помощи

- :material-github: [GitHub Issues](https://github.com/oculus/oculus-operator/issues) — баг-репорты и запросы функций
- :material-chat: [Discussions](https://github.com/oculus/oculus-operator/discussions) — вопросы и идеи
- :material-book: [Руководство пользователя](../user-guide/index.md) — пользовательская документация

## Следующие шаги

<div class="grid cards" markdown>

-   :material-school:{ .lg .middle } __Изучите архитектуру__

    ---

    Поймите, как работает оператор изнутри

    [:octicons-arrow-right-24: Читать архитектуру](architecture.md)

-   :material-code-braces:{ .lg .middle } __Исследуйте код__

    ---

    Изучите структуру проекта

    [:octicons-arrow-right-24: Структура проекта](project-structure.md)

-   :material-puzzle-plus:{ .lg .middle } __Добавьте компонент__

    ---

    Узнайте, как расширить оператор

    [:octicons-arrow-right-24: Руководство по расширению](extending/index.md)

</div>
