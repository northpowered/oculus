---
title: Архитектура
---

# Архитектура Oculus Operator

Высокоуровневая архитектура и дизайн Oculus Operator.

## Обзор системы

Oculus Operator следует паттерну Kubernetes Operator, отслеживая пользовательские ресурсы и согласовывая желаемое состояние с фактическим.

```mermaid
graph TD
    subgraph "User Input"
        User[User/CI] -->|kubectl apply| CRD[OculusPlatform CRD]
    end
    
    subgraph "Kubernetes Cluster"
        API[Kubernetes API Server]
        CRD -->|Stored in| API
    end
    
    subgraph "Oculus Operator Pod"
        Kopf[Kopf Framework]
        Handlers[Event Handlers]
        Manager[DeploymentManager]
        Builders[Component Builders]
        Generators[Resource Generators]
        Renderers[Config Renderers]
        
        API -->|Watch Events| Kopf
        Kopf -->|Trigger| Handlers
        Handlers -->|Validate| Models[Pydantic Models]
        Handlers -->|Orchestrate| Manager
        Manager -->|Build Components| Builders
        Builders -->|Generate Resources| Generators
        Builders -->|Render Configs| Renderers
    end
    
    subgraph "Deployed Resources"
        NS[Namespaces]
        Secrets[Secrets]
        Configs[ConfigMaps]
        Deploys[Deployments/StatefulSets]
        Services[Services]
        Ingress[Ingresses]
        HPA[HPAs]
    end
    
    Generators -->|Create/Update| NS
    Generators -->|Create/Update| Secrets
    Renderers -->|Create/Update| Configs
    Generators -->|Create/Update| Deploys
    Generators -->|Create/Update| Services
    Generators -->|Create/Update| Ingress
    Manager -->|Create/Update| HPA
    
    style Kopf fill:#bbf
    style Handlers fill:#bfb
    style Manager fill:#fbf
    style Builders fill:#fbb
```

## Основные компоненты

### 1. Kopf Framework

[Kopf](https://kopf.readthedocs.io/) обеспечивает основу оператора:

- **Цикл событий**: Отслеживание ресурсов Kubernetes
- **Регистрация обработчиков**: Декораторы для обработчиков событий
- **Управление статусом**: Обновление статуса ресурса
- **Обработка ошибок**: Логика повторных попыток и отчётность об ошибках
- **Аутентификация**: Использование in-cluster или kubeconfig

### 2. Обработчики событий

Расположены в `handlers.py`, реагируют на события CRD:

```python
@kopf.on.validate('oculus.io', 'v1', 'oculusplatforms')
def validate_oculus_platform(spec, name, namespace, **kwargs):
    """Webhook валидация перед созданием/обновлением"""

@kopf.on.create('oculus.io', 'v1', 'oculusplatforms')
def create_platform_handler(spec, name, namespace, **kwargs):
    """Обработка создания платформы"""

@kopf.on.update('oculus.io', 'v1', 'oculusplatforms')  
def update_platform_handler(spec, name, namespace, old, new, **kwargs):
    """Обработка обновления платформы"""

@kopf.on.delete('oculus.io', 'v1', 'oculusplatforms')
def delete_platform_handler(spec, name, namespace, **kwargs):
    """Обработка удаления платформы"""

@kopf.timer('oculus.io', 'v1', 'oculusplatforms', interval=300)
def reconcile_platform(spec, name, namespace, **kwargs):
    """Периодическое согласование"""
```

### 3. Менеджер развёртывания

`OculusDeploymentManager` оркестрирует поток развёртывания:

```mermaid
graph LR
    A[Deploy] -->|1| B[Создание Namespace]
    B -->|2| C[Развёртывание Secrets]
    C -->|3| D[Построение компонентов]
    D -->|4| E[Применение ресурсов]
    E -->|5| F[Обновление HPA]
    F -->|6| G[Отчёт о статусе]
```

**Ответственность:**

- Управление namespace
- Создание секретов (S3 credentials)
- Оркестрация компонентов
- Управление жизненным циклом ресурсов
- Отчётность о статусе

### 4. Построители компонентов

Каждый компонент имеет выделенный построитель:

```mermaid
classDiagram
    class BaseComponentBuilder {
        <<abstract>>
        +component_name: str
        +build_all(namespace, spec)*
        +is_enabled(spec)
        +get_image(spec)
        +get_replicas(spec)
        #_get_component_config(spec)
    }
    
    class MimirBuilder {
        +build_all(namespace, spec)
        -_build_statefulset()
        -_build_configmaps()
        -_build_services()
    }
    
    class LokiBuilder {
        +build_all(namespace, spec)
        -_build_statefulset()
        -_build_configmaps()
        -_build_services()
    }
    
    class GrafanaBuilder {
        +build_all(namespace, spec)
        -_build_deployment()
        -_build_datasources()
        -_build_service()
        -_build_ingress()
    }
    
    BaseComponentBuilder <|-- MimirBuilder
    BaseComponentBuilder <|-- LokiBuilder
    BaseComponentBuilder <|-- GrafanaBuilder
```

**Паттерн Builder:**

1. Проверка, включён ли компонент
2. Получение конфигурации компонента
3. Генерация ресурсов Kubernetes
4. Рендеринг конфигурационных файлов
5. Возврат списка ресурсов

### 5. Генераторы ресурсов

Универсальные генераторы для ресурсов Kubernetes:

| Генератор | Назначение | Вывод |
|-----------|------------|-------|
| `DeploymentGenerator` | Создание Deployments | `V1Deployment` |
| `StatefulSetGenerator` | Создание StatefulSets | `V1StatefulSet` |
| `ServiceGenerator` | Создание Services | `V1Service` |
| `ConfigMapGenerator` | Создание ConfigMaps | `V1ConfigMap` |
| `RBACGenerator` | Создание RBAC ресурсов | `V1Role`, `V1RoleBinding` |
| `JobGenerator` | Создание Jobs | `V1Job` |

**Преимущества дизайна:**

- Переиспользование между компонентами
- Единообразная структура ресурсов
- Централизованное управление labels/annotations
- Простота тестирования

### 6. Рендереры конфигураций

Рендеринг конфигурационных файлов для конкретных компонентов:

```mermaid
graph LR
    A[Config Models] -->|Input| B[Renderer]
    B -->|Render| C[YAML String]
    C -->|Store in| D[ConfigMap]
    D -->|Mount to| E[Pod]
```

**Классы рендереров:**

- `MimirRenderer` — YAML конфигурация Mimir
- `LokiRenderer` — YAML конфигурация Loki
- `TempoRenderer` — YAML конфигурация Tempo
- `GrafanaRenderer` — источники данных Grafana
- `TraefikRenderer` — динамическая конфигурация Traefik

## Поток событий

### Событие создания

```mermaid
sequenceDiagram
    participant User
    participant K8s as Kubernetes API
    participant Kopf
    participant Handler as Create Handler
    participant Manager as DeploymentManager
    participant Builder as ComponentBuilder
    participant K8sAPI as Kubernetes API

    User->>K8s: kubectl apply platform.yaml
    K8s->>Kopf: CREATE event
    Kopf->>Handler: create_platform_handler()
    Handler->>Handler: from_crd_dict(spec)
    Handler->>Handler: Валидация spec
    Handler->>Manager: deploy_all_resources()
    Manager->>Manager: create_namespace()
    Manager->>Manager: deploy_secrets()
    Manager->>Builder: build_all()
    Builder->>Builder: Генерация ресурсов
    Builder->>K8sAPI: Применение ресурсов
    K8sAPI-->>Builder: Ресурсы созданы
    Builder-->>Manager: Успех
    Manager->>Manager: Создание HPA
    Manager-->>Handler: Развёртывание завершено
    Handler->>Handler: record_metrics()
    Handler->>K8s: Обновление статуса
    K8s-->>User: Платформа готова
```

### Событие обновления

```mermaid
sequenceDiagram
    participant User
    participant K8s
    participant Handler as Update Handler
    participant Manager
    participant Updater as ResourceUpdater

    User->>K8s: kubectl apply (изменённый)
    K8s->>Handler: UPDATE event (old, new)
    Handler->>Handler: Определение изменений
    alt Изменение конфигурации
        Handler->>Manager: update_resources()
        Manager->>Updater: update_configmaps()
        Manager->>Updater: update_deployments()
    else Изменение количества реплик
        Handler->>Manager: scale_components()
    else Изменение HPA
        Handler->>Manager: update_hpas()
    end
    Manager-->>Handler: Обновление завершено
    Handler->>K8s: Обновление статуса
```

### Событие удаления

```mermaid
sequenceDiagram
    participant User
    participant K8s
    participant Handler as Delete Handler
    participant Manager

    User->>K8s: kubectl delete platform
    K8s->>Handler: DELETE event
    Handler->>Manager: cleanup_resources()
    Manager->>Manager: Удаление HPA
    Manager->>Manager: Удаление Ingresses
    Manager->>Manager: Удаление Services
    Manager->>Manager: Удаление Deployments
    Manager->>Manager: Удаление ConfigMaps
    Manager->>Manager: Удаление Secrets
    Note over Manager: Namespace не удаляется<br/>(может содержать данные)
    Manager-->>Handler: Очистка завершена
    Handler->>K8s: Finalizer удалён
```

### Событие таймера (согласование)

```mermaid
sequenceDiagram
    participant Timer
    participant Handler as Reconcile Handler
    participant K8s

    Timer->>Handler: Каждые 5 минут
    Handler->>K8s: Получение всех ресурсов
    Handler->>Handler: Сравнение желаемого с фактическим
    alt Обнаружено расхождение
        Handler->>Handler: Согласование состояния
        Handler->>K8s: Обновление ресурсов
    else Расхождений нет
        Handler->>Handler: Действие не требуется
    end
    Handler->>K8s: Обновление времени последнего согласования
```

## Поток данных

### Данные конфигурации

```mermaid
graph TD
    A[OculusPlatform YAML] -->|kubectl apply| B[Kubernetes API]
    B -->|Webhook| C[Validation Handler]
    C -->|Pydantic| D[OculusSpec Model]
    D -->|Passed to| E[DeploymentManager]
    E -->|Extract config| F[Component Builder]
    F -->|Render| G[Config Renderer]
    G -->|Generate| H[YAML String]
    H -->|Store in| I[ConfigMap]
    I -->|Mount to| J[Component Pod]
    J -->|Read| K[Component Process]
```

### Поток S3 Credentials

```mermaid
graph TD
    A[OculusSpec.storage.s3] -->|Extract| B[S3Config]
    B -->|Per-component| C{Переопределение<br/>для компонента?}
    C -->|Да| D[Component S3Config]
    C -->|Нет| E[Global S3Config]
    D --> F[Secret Data]
    E --> F
    F -->|Create| G[Kubernetes Secret]
    G -->|Mount| H[Component Pod]
    H -->|Environment| I[Component Process]
```

## Проектные решения

### 1. Почему Kopf?

**Выбрано:** Kopf framework  
**Альтернативы:** kubebuilder, operator-sdk, client-go

**Обоснование:**

- Основан на Python (экспертиза команды)
- Простой синтаксис декораторов
- Встроенное управление статусом
- Отличная обработка ошибок
- Активная разработка

### 2. Почему Pydantic?

**Выбрано:** Pydantic v2  
**Альтернативы:** dataclasses, attrs, marshmallow

**Обоснование:**

- Runtime валидация
- Поддержка type hints
- Генерация JSON Schema
- Преобразование CamelCase/snake_case
- Отличные сообщения об ошибках

### 3. Разделение компонентов

**Дизайн:** Отдельный builder для каждого компонента  
**Альтернатива:** Монолитный builder

**Обоснование:**

- Лучшая организация кода
- Независимое тестирование
- Простота расширения
- Чёткие ответственности
- Параллельная разработка

### 4. Паттерн Generator

**Дизайн:** Переиспользуемые генераторы ресурсов  
**Альтернатива:** Генерация для каждого компонента отдельно

**Обоснование:**

- Принцип DRY
- Единообразные ресурсы
- Централизованная логика
- Простота поддержки
- Лучшая тестируемость

### 5. Рендеринг конфигураций

**Дизайн:** Рендеринг на основе шаблонов  
**Альтернатива:** Программная генерация

**Обоснование:**

- Гибкость для сложных конфигов
- Проще понять
- Сохранение экспертизы по компонентам
- Дружелюбность к контролю версий
- Проще отладка

## Соображения масштабируемости

### Производительность оператора

- **Один pod оператора**: Обрабатывает все платформы
- **Event-driven**: Действует только при изменениях
- **Эффективное отслеживание**: Kopf эффективно работает с API
- **Конкурентные обработчики**: Поддержка async
- **Лимиты ресурсов**: Установите соответствующие limits

### Лимиты платформы

- **Namespaces**: Без жёсткого ограничения (лимит Kubernetes)
- **Компоненты**: ~50-100 ресурсов на платформу
- **Согласование**: Каждые 5 минут (настраивается)
- **Валидация**: Webhook добавляет ~10-50мс latency

## Архитектура безопасности

### Аутентификация

```mermaid
graph LR
    A[Operator Pod] -->|ServiceAccount| B[Kubernetes API]
    B -->|RBAC Check| C{Авторизован?}
    C -->|Да| D[Действие разрешено]
    C -->|Нет| E[Действие запрещено]
```

### Управление секретами

- S3 credentials хранятся в Kubernetes Secrets
- Secrets ограничены namespace платформы
- Монтируются как environment variables
- Ротация требует обновления платформы

### RBAC

Оператору требуется:

- CRD read/write доступ
- Создание Namespace
- Create/update/delete ресурсов в управляемых namespaces
- Webhook configuration

## Наблюдаемость

### Метрики

Оператор экспортирует Prometheus метрики:

```python
# Операции с ресурсами
oculus_platform_operations_total{operation="create|update|delete",status="success|error"}

# Согласование
oculus_reconcile_duration_seconds{platform="name"}

# Статус компонентов
oculus_component_status{platform="name",component="mimir|loki|..."}
```

### Логирование

Структурированное логирование на нескольких уровнях:

- **INFO**: Нормальные операции
- **WARNING**: Восстановимые проблемы
- **ERROR**: Ошибки, требующие внимания
- **DEBUG**: Детальная отладка

## Следующие шаги

- :material-folder: [Структура проекта](project-structure.md) — организация кода
- :material-api: [Спецификация CRD](crd-specification.md) — детали API
- :material-puzzle: [Расширение](extending/index.md) — добавление компонентов

