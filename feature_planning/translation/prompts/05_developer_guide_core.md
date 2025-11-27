# Stage 5: Translate Developer Guide Core Pages

## Objective

Translate the core developer guide pages: index, architecture overview, and project structure.

## Files to Translate

| Source (English) | Target (Russian) |
|------------------|------------------|
| `docs/developer-guide/index.md` | `docs/ru/developer-guide/index.md` |
| `docs/developer-guide/architecture.md` | `docs/ru/developer-guide/architecture.md` |
| `docs/developer-guide/project-structure.md` | `docs/ru/developer-guide/project-structure.md` |

## Prerequisites

- Stages 1-4 completed
- Review `TERMINOLOGY.md` for standard translations

## Translation Guidelines

### Key Terms for This Stage

| English | Russian |
|---------|---------|
| Architecture | Архитектура |
| Component | Компонент |
| Handler | Обработчик |
| Builder | Билдер |
| Renderer | Рендерер |
| Generator | Генератор |
| Module | Модуль |
| Pattern | Паттерн |
| Event | Событие |
| Reconciliation | Согласование |
| Project structure | Структура проекта |

### Technical Terms to Keep in English

- Python class names (OculusSpec, BaseComponentBuilder)
- Function names (build_all, is_enabled)
- File names (handlers.py, models.py)
- Framework names (Kopf, Pydantic, Kubernetes)
- Design pattern names (if commonly known in English)

---

## File 1: docs/ru/developer-guide/index.md

### Translation Template

```markdown
---
title: Руководство разработчика
---

# Руководство разработчика

Добро пожаловать в руководство разработчика Oculus Operator. Этот раздел описывает внутреннюю архитектуру, организацию кода и способы внесения вклада в проект.

## Обзор

Oculus Operator построен с использованием:

- **Python 3.13+** — основной язык программирования
- **Kopf** — фреймворк для Kubernetes операторов
- **Pydantic** — валидация данных и настройки
- **kubernetes-client** — взаимодействие с Kubernetes API

## Быстрые ссылки

- [Архитектура](architecture.md) — высокоуровневый дизайн системы
- [Структура проекта](project-structure.md) — организация кода
- [Спецификация CRD](crd-specification.md) — детали Custom Resource
- [Расширение](extending/index.md) — добавление новых функций
- [Тестирование](testing.md) — запуск и написание тестов
- [Участие в разработке](contributing.md) — как внести вклад

## Ключевые концепции

### Паттерн оператора

Оператор использует паттерн Kubernetes Operator для управления пользовательскими ресурсами:

1. Отслеживание ресурсов `OculusPlatform` и `Tenant`
2. Реакция на события создания/обновления/удаления
3. Согласование желаемого состояния с фактическим
4. Обновление статуса ресурса

### Архитектура компонентов

```mermaid
graph TD
    A[Kopf Handlers] --> B[OculusDeploymentManager]
    B --> C[ComponentBuilder]
    C --> D[MimirBuilder]
    C --> E[LokiBuilder]
    C --> F[TempoBuilder]
    C --> G[GatewayBuilder]
    D --> H[Generators]
    E --> H
    F --> H
    G --> H
    H --> I[Kubernetes API]
```

## Настройка окружения разработки

```bash
# Клонирование репозитория
git clone https://github.com/oculus/oculus-operator
cd oculus-operator/operator

# Создание виртуального окружения
python -m venv .venv
source .venv/bin/activate

# Установка зависимостей
pip install -e ".[dev]"

# Запуск тестов
pytest
```

## Основные модули

| Модуль | Назначение |
|--------|------------|
| `handlers.py` | Обработчики событий Kopf |
| `models.py` | Pydantic модели CRD |
| `builders/` | Построители Kubernetes ресурсов |
| `renderers/` | Генераторы конфигурационных файлов |
| `generators/` | Генераторы K8s объектов |

## См. также

- [Архитектура](architecture.md) — начните здесь для понимания системы
- [Участие в разработке](contributing.md) — как отправить Pull Request
```

---

## File 2: docs/ru/developer-guide/architecture.md

### Translation Template

```markdown
---
title: Архитектура
---

# Архитектура Oculus Operator

Этот документ описывает высокоуровневую архитектуру и ключевые решения в дизайне оператора.

## Обзор

Oculus Operator — это Kubernetes оператор, построенный на фреймворке Kopf. Он следует паттерну Controller, реагируя на изменения пользовательских ресурсов и согласовывая фактическое состояние кластера с желаемым.

## Диаграмма архитектуры

```mermaid
graph TD
    subgraph "Kubernetes API"
        CRD[OculusPlatform CRD]
        K8S[Kubernetes Resources]
    end
    
    subgraph "Oculus Operator"
        H[Kopf Handlers]
        M[DeploymentManager]
        B[Builders]
        G[Generators]
        R[Renderers]
    end
    
    CRD --> H
    H --> M
    M --> B
    B --> G
    B --> R
    G --> K8S
```

## Компоненты системы

### Kopf Handlers

Обработчики Kopf являются точкой входа для всех событий:

```python
@kopf.on.create('oculus.io', 'v1', 'oculusplatforms')
@kopf.on.update('oculus.io', 'v1', 'oculusplatforms')
def oculus_platform_handler(spec, name, namespace, **kwargs):
    # Обработка создания/обновления ресурса
    pass
```

**Типы обработчиков:**

| Декоратор | Событие | Описание |
|-----------|---------|----------|
| `@kopf.on.create` | Создание | Новый ресурс создан |
| `@kopf.on.update` | Обновление | Ресурс изменён |
| `@kopf.on.delete` | Удаление | Ресурс удаляется |
| `@kopf.on.validate` | Валидация | Webhook валидация |
| `@kopf.timer` | Таймер | Периодическая проверка |

### OculusDeploymentManager

Центральный класс, оркестрирующий развёртывание:

```python
class OculusDeploymentManager:
    def deploy_all_resources(self, namespace: str, spec: OculusSpec) -> bool:
        # 1. Развернуть namespace
        # 2. Развернуть secrets
        # 3. Вызвать ComponentBuilder
        # 4. Применить HPA
        pass
```

**Ответственность:**
- Координация развёртывания
- Управление порядком создания ресурсов
- Обработка ошибок и повторные попытки

### ComponentBuilder

Оркестратор построителей компонентов:

```python
class ComponentBuilder:
    def __init__(self):
        self.builders = [
            MimirBuilder(),
            LokiBuilder(),
            TempoBuilder(),
            GrafanaBuilder(),
            GatewayBuilder(),
        ]
    
    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        resources = []
        for builder in self.builders:
            if builder.is_enabled(spec):
                resources.extend(builder.build_all(namespace, spec))
        return resources
```

### Builders (Построители)

Каждый компонент имеет свой Builder:

```
builders/
├── base.py              # BaseComponentBuilder
├── component_builder.py # ComponentBuilder (оркестратор)
├── mimir_builder.py     # MimirBuilder
├── loki_builder.py      # LokiBuilder
├── tempo_builder.py     # TempoBuilder
├── grafana_builder.py   # GrafanaBuilder
└── gateway_builder.py   # GatewayBuilder
```

**Паттерн Builder:**

```python
class MimirBuilder(BaseComponentBuilder):
    def __init__(self):
        super().__init__("mimir")
    
    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        resources = []
        resources.extend(self._build_configmaps(namespace, spec))
        resources.extend(self._build_deployments(namespace, spec))
        resources.extend(self._build_services(namespace, spec))
        return resources
```

### Renderers (Рендереры)

Генерируют конфигурационные файлы компонентов:

```python
class MimirRenderer(ConfigRenderer):
    def render(self, component: str) -> str:
        # Генерация YAML конфигурации для Mimir
        config = {
            "target": component,
            "memberlist": {...},
            "server": {...},
        }
        return yaml.dump(config)
```

### Generators (Генераторы)

Создают объекты Kubernetes API:

```python
class DeploymentGenerator(BaseGenerator):
    def generate(self, spec: DeploymentSpec) -> V1Deployment:
        # Создание V1Deployment из спецификации
        pass
```

## Поток данных

### Поток создания ресурса

```mermaid
sequenceDiagram
    participant U as User
    participant K as Kubernetes API
    participant O as Operator
    participant B as Builders
    participant G as Generators
    
    U->>K: kubectl apply OculusPlatform
    K->>O: CREATE event
    O->>O: Validate spec (Pydantic)
    O->>B: Build resources
    B->>G: Generate K8s objects
    G-->>B: V1Deployment, V1Service, etc.
    B-->>O: List of resources
    O->>K: Apply resources
    O->>K: Update status
```

### Поток согласования (Reconciliation)

1. **Событие** — Kopf получает событие от Kubernetes
2. **Десериализация** — CRD spec преобразуется в Pydantic модель
3. **Построение** — Builders генерируют желаемые ресурсы
4. **Применение** — Ресурсы применяются к кластеру
5. **Статус** — Обновляется статус CRD

## Модель данных

### Pydantic модели

```python
class OculusSpec(BaseModel):
    namespace: str = "oculus"
    multitenancy: MultitenancyConfig
    storage: StorageConfig
    mimir: ComponentConfig
    loki: ComponentConfig
    tempo: ComponentConfig
    grafana: GrafanaConfig
    gateway: GatewayConfig
```

**Валидация:**
- Типы полей проверяются автоматически
- Кастомные валидаторы для сложных правил
- Сериализация в/из camelCase для CRD

## Принципы проектирования

### 1. Декларативность

Пользователь описывает желаемое состояние, оператор обеспечивает его.

### 2. Идемпотентность

Повторное применение одной и той же конфигурации не меняет состояние.

### 3. Расширяемость

Новые компоненты добавляются через:
- Новый Builder
- Новый Renderer
- Регистрация в ComponentBuilder

### 4. Отказоустойчивость

- Периодическая проверка состояния (@kopf.timer)
- Graceful handling ошибок
- Подробное логирование

## Метрики и мониторинг

Оператор экспортирует Prometheus метрики:

```python
# Пример метрик
oculus_operator_reconcile_total
oculus_operator_reconcile_duration_seconds
oculus_operator_errors_total
oculus_platform_status
```

## См. также

- [Структура проекта](project-structure.md) — детальное описание файлов
- [Расширение оператора](extending/index.md) — добавление компонентов
```

---

## File 3: docs/ru/developer-guide/project-structure.md

### Translation Template

```markdown
---
title: Структура проекта
---

# Структура проекта

Подробное описание организации кода Oculus Operator.

## Корневая структура

```
operator/
├── oculus_operator/      # Основной пакет оператора
├── tests/                # Тесты
├── k8s/                  # Kubernetes манифесты
├── docs/                 # Документация
├── scripts/              # Утилиты
├── pyproject.toml        # Конфигурация проекта
├── Dockerfile            # Docker образ
└── Makefile              # Команды сборки
```

## Пакет oculus_operator

### Точка входа

```
oculus_operator/
├── __init__.py          # Инициализация пакета
├── main.py              # Точка входа оператора
└── handlers.py          # Kopf обработчики событий
```

**main.py** — запуск оператора:
```python
def main():
    asyncio.run(kopf.run(
        standalone=True,
        clusterwide=True,
    ))
```

**handlers.py** — обработчики событий:
```python
@kopf.on.create('oculus.io', 'v1', 'oculusplatforms')
def oculus_platform_handler(spec, name, namespace, **kwargs):
    ...
```

### Модели данных

```
oculus_operator/
├── models.py            # Pydantic модели CRD
└── serialization.py     # Сериализация camelCase ↔ snake_case
```

**models.py** содержит:
- `OculusSpec` — спецификация платформы
- `ComponentConfig` — конфигурация компонента
- `GatewayConfig` — конфигурация шлюза
- `TenantSpec` — спецификация тенанта

### Построители (Builders)

```
oculus_operator/builders/
├── __init__.py
├── base.py              # BaseComponentBuilder
├── component_builder.py # Оркестратор построителей
├── mimir_builder.py     # Построитель Mimir
├── loki_builder.py      # Построитель Loki
├── tempo_builder.py     # Построитель Tempo
├── grafana_builder.py   # Построитель Grafana
├── gateway_builder.py   # Построитель Gateway
└── minio_builder.py     # Построитель MinIO
```

**Иерархия классов:**
```
BaseComponentBuilder (абстрактный)
├── MimirBuilder
├── LokiBuilder
├── TempoBuilder
├── GrafanaBuilder
├── GatewayBuilder
└── MinIOBuilder
```

### Рендереры конфигураций (Renderers)

```
oculus_operator/renderers/
├── __init__.py
├── base.py              # ConfigRenderer (абстрактный)
├── mimir_renderer.py    # Рендерер конфигурации Mimir
├── loki_renderer.py     # Рендерер конфигурации Loki
├── tempo_renderer.py    # Рендерер конфигурации Tempo
├── grafana_renderer.py  # Рендерер конфигурации Grafana
└── traefik_renderer.py  # Рендерер конфигурации Traefik
```

**Назначение:** Генерация YAML/INI конфигурационных файлов для каждого компонента.

### Генераторы Kubernetes объектов (Generators)

```
oculus_operator/generators/
├── __init__.py
├── base.py                  # BaseGenerator
├── deployment_generator.py  # Генератор Deployment
├── statefulset_generator.py # Генератор StatefulSet
├── service_generator.py     # Генератор Service
├── configmap_generator.py   # Генератор ConfigMap
├── job_generator.py         # Генератор Job
└── rbac_generator.py        # Генератор RBAC
```

**Назначение:** Создание объектов Kubernetes Python API из Pydantic спецификаций.

### Конфигурационные модели (Configs)

```
oculus_operator/configs/
├── __init__.py
├── base.py              # Базовые классы
├── validators.py        # Валидаторы
├── mimir/               # Конфигурации Mimir
│   ├── common.py
│   ├── distributor.py
│   ├── ingester.py
│   └── ...
├── loki/                # Конфигурации Loki
├── tempo/               # Конфигурации Tempo
├── grafana/             # Конфигурации Grafana
└── traefik/             # Конфигурации Traefik
```

**Назначение:** Типизированные модели для конфигурационных файлов компонентов.

### Kubernetes модели (K8s Models)

```
oculus_operator/k8s_models/
├── __init__.py
├── base.py              # Базовые модели
├── deployment.py        # Модель Deployment
├── statefulset.py       # Модель StatefulSet
├── service.py           # Модель Service
├── configmap.py         # Модель ConfigMap
├── job.py               # Модель Job
└── rbac.py              # Модели RBAC
```

**Назначение:** Pydantic модели для Kubernetes ресурсов.

### Вспомогательные модули

```
oculus_operator/
├── oculus_handler.py    # OculusDeploymentManager
├── tenant_handler.py    # TenantManager
├── resource_applier.py  # Применение ресурсов к кластеру
├── resource_deployer.py # Развёртывание ресурсов
├── resource_updater.py  # Обновление ресурсов
├── image_manager.py     # Управление образами контейнеров
├── hpa_manager.py       # Управление HPA
├── metrics.py           # Prometheus метрики
└── metrics_server.py    # HTTP сервер метрик
```

## Тесты

```
tests/
├── __init__.py
├── conftest.py          # Pytest фикстуры
├── test_handlers.py     # Тесты обработчиков
├── test_models.py       # Тесты моделей
├── test_configs/        # Тесты конфигураций
├── test_renderers/      # Тесты рендереров
└── test_integration/    # Интеграционные тесты
```

## Kubernetes манифесты

```
k8s/
├── crd.yaml             # Custom Resource Definition
├── namespace.yaml       # Namespace оператора
└── deployment.yaml      # Deployment оператора
```

## Конфигурация проекта

### pyproject.toml

```toml
[project]
name = "oculus-operator"
version = "0.1.0"
requires-python = ">=3.13"
dependencies = [
    "kopf>=1.38.0",
    "kubernetes>=28.0.0",
    "pydantic>=2.0.0",
    "pyyaml>=6.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-cov>=4.1.0",
    "black>=24.0.0",
]
```

### Makefile

```makefile
.PHONY: test lint build

test:
    pytest

lint:
    black --check oculus_operator tests
    flake8 oculus_operator tests

build:
    docker build -t oculus-operator .
```

## См. также

- [Архитектура](architecture.md) — обзор системы
- [Расширение](extending/index.md) — добавление компонентов
```

---

## Quality Checklist

- [ ] All class/function names in English
- [ ] All file paths unchanged
- [ ] Code examples unchanged
- [ ] Mermaid diagrams render correctly
- [ ] Internal links work
- [ ] Terminology consistent with TERMINOLOGY.md

## Validation

```bash
cd operator/docs
mkdocs build --strict
mkdocs serve
```

## Next Stage

Proceed to `06_developer_guide_extending.md` for extension guides.


