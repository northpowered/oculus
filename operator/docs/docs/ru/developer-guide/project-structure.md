---
title: Структура проекта
---

# Структура проекта

Этот документ описывает организацию и структуру кодовой базы Oculus Operator.

## Структура репозитория

```
oculus/
├── .github/                  # GitHub workflows и CI/CD
│   └── workflows/
│       └── docs.yml         # Сборка и публикация документации
├── agents/                   # Конфигурация агентов мониторинга Alloy
├── aimd/                     # AI/ML и документация
├── config/                   # Примеры конфигураций Kubernetes
├── examples/                 # Примеры CRD и конфигураций
├── feature_planning/         # Планирование и дизайн функций
├── helm/                     # Helm чарты
│   └── oculus-operator/     # Helm чарт оператора
├── k8s/                      # Манифесты Kubernetes
├── operator/                 # Основной код оператора
└── scripts/                  # Вспомогательные скрипты
```

## Структура директории оператора

Основной код оператора находится в директории `operator/`:

```
operator/
├── Dockerfile               # Образ контейнера оператора
├── Makefile                # Задачи сборки и разработки
├── pyproject.toml          # Конфигурация проекта Python (uv)
├── uv.lock                 # Файл блокировки зависимостей
├── docs/                    # Исходники документации
├── oculus_operator/         # Основной пакет Python
├── scripts/                 # Скрипты разработки
└── tests/                   # Наборы тестов
```

---

## Структура основного пакета (`oculus_operator/`)

### Основные модули

#### `main.py`

**Назначение**: Точка входа приложения  
**Ответственность**:

- Инициализация Kopf оператора
- Запуск сервера метрик
- Настройка логирования
- Регистрация обработчиков

**Ключевые функции**:

```python
def main():
    # Запуск сервера метрик
    # Запуск Kopf оператора
    # Обработка graceful shutdown
```

#### `models.py`

**Назначение**: Pydantic модели данных для CRD  
**Содержимое**:

- `OculusSpec` — спецификация OculusPlatform
- `OculusStatus` — статус платформы
- `TenantSpec` — спецификация Tenant
- `ComponentConfig` — базовая конфигурация компонента
- `StorageConfig` — конфигурация S3 хранилища
- `IngressConfig` — конфигурация Ingress
- `GatewayConfig`, `GrafanaConfig`, `MinIOConfig` — конфигурации компонентов

**Пример**:

```python
class OculusSpec(BaseModel):
    namespace: str = "oculus"
    storage: StorageConfig
    mimir: ComponentConfig
    loki: ComponentConfig
    # ...
```

#### `handlers.py`

**Назначение**: Обработчики событий Kopf для CRD  
**Ответственность**:

- Обработка create/update/delete OculusPlatform
- Обработка create/update/delete Tenant
- Вызов соответствующих менеджеров для операций с ресурсами

**Ключевые обработчики**:

```python
@kopf.on.create('oculus.io', 'v1', 'oculusplatforms')
async def create_platform(spec, name, namespace, **kwargs):
    # Обработка создания платформы

@kopf.on.update('oculus.io', 'v1', 'oculusplatforms')
async def update_platform(spec, old, new, **kwargs):
    # Обработка обновления платформы
```

---

### Построители компонентов (`builders/`)

Построители компонентов генерируют ресурсы Kubernetes для каждого компонента наблюдаемости.

```
builders/
├── base.py                  # Абстрактный базовый построитель
├── component_builder.py     # Общий построитель компонентов
├── mimir_builder.py        # Mimir — хранилище метрик
├── loki_builder.py         # Loki — агрегация логов
├── tempo_builder.py        # Tempo — распределённая трассировка
├── grafana_builder.py      # Grafana — визуализация
├── gateway_builder.py      # Traefik API gateway
├── consul_builder.py       # Consul — обнаружение сервисов
└── minio_builder.py        # MinIO — S3 хранилище
```

#### Базовый построитель (`base.py`)

**Назначение**: Абстрактный базовый класс для всех построителей  
**Ключевые методы**:

```python
class BaseComponentBuilder(ABC):
    @abstractmethod
    def build_resources(self) -> Dict[str, Any]:
        """Генерация ресурсов Kubernetes"""
        pass
    
    def build_configmap(self) -> Dict[str, Any]:
        """Генерация ConfigMap"""
        pass
    
    def build_deployment(self) -> Dict[str, Any]:
        """Генерация Deployment"""
        pass
    
    def build_service(self) -> Dict[str, Any]:
        """Генерация Service"""
        pass
```

#### Паттерн построителя компонентов

Все построители компонентов следуют этому паттерну:

1. **Инициализация**: Принимают конфигурацию компонента
2. **Конфигурация**: Генерируют конфигурацию для компонента
3. **Ресурсы**: Создают K8s ресурсы (ConfigMap, Deployment, Service и т.д.)
4. **Ingress**: Опционально создают Ingress (Gateway, Grafana)
5. **HPA**: Опционально создают HorizontalPodAutoscaler

**Пример** (`mimir_builder.py`):

```python
class MimirBuilder(BaseComponentBuilder):
    def __init__(self, config: ComponentConfig, storage: S3StorageConfig):
        self.config = config
        self.storage = storage
    
    def build_resources(self) -> Dict[str, Any]:
        return {
            'configmap': self.build_configmap(),
            'deployment': self.build_deployment(),
            'service': self.build_service(),
            'hpa': self.build_hpa() if self.config.hpa else None
        }
```

---

### Генераторы конфигураций (`configs/`)

Генераторы конфигураций создают конфигурационные файлы для каждого компонента (YAML содержимое для ConfigMaps).

```
configs/
├── base.py                  # Базовый генератор конфигурации
├── mimir/                   # Конфигурация Mimir
│   ├── common.py
│   ├── storage.py
│   ├── limits.py
│   ├── ingester.py
│   ├── distributor.py
│   └── ...
├── loki/                    # Конфигурация Loki
├── tempo/                   # Конфигурация Tempo
├── grafana/                 # Конфигурация Grafana
│   ├── datasources.py       # Провижининг источников данных
│   └── server.py            # Конфигурация сервера
├── consul/                  # Конфигурация Consul
└── traefik/                 # Конфигурация Traefik
    ├── static.py            # Статическая конфигурация
    └── dynamic.py           # Динамическая конфигурация
```

**Назначение**: Генерация валидной YAML конфигурации для каждого компонента

**Пример** (`mimir/storage.py`):

```python
def generate_storage_config(storage: S3StorageConfig) -> Dict:
    return {
        'backend': 's3',
        's3': {
            'endpoint': storage.endpoint,
            'bucket_name': storage.bucket_name,
            'region': storage.region,
            # ...
        }
    }
```

---

### Генераторы ресурсов (`generators/`)

Генераторы ресурсов создают спецификации ресурсов Kubernetes.

```
generators/
├── base.py                  # Базовый генератор
├── configmap_generator.py   # Генератор ConfigMap
├── deployment_generator.py  # Генератор Deployment
├── service_generator.py     # Генератор Service
├── statefulset_generator.py # Генератор StatefulSet
├── job_generator.py         # Генератор Job
└── rbac_generator.py        # Генератор RBAC
```

**Назначение**: Абстракция создания ресурсов Kubernetes

**Пример** (`deployment_generator.py`):

```python
class DeploymentGenerator:
    @staticmethod
    def generate(name, namespace, image, replicas, env_vars, volumes):
        return {
            'apiVersion': 'apps/v1',
            'kind': 'Deployment',
            'metadata': {...},
            'spec': {
                'replicas': replicas,
                'template': {
                    'spec': {
                        'containers': [{
                            'name': name,
                            'image': image,
                            'env': env_vars,
                            'volumeMounts': volumes
                        }]
                    }
                }
            }
        }
```

---

### Рендереры (`renderers/`)

Рендереры применяют шаблоны и выполняют финальные трансформации ресурсов.

```
renderers/
├── base.py                  # Базовый рендерер
├── mimir_renderer.py       # Рендеринг Mimir
├── loki_renderer.py        # Рендеринг Loki
├── tempo_renderer.py       # Рендеринг Tempo
├── grafana_renderer.py     # Рендеринг Grafana
└── traefik_renderer.py     # Рендеринг Traefik
```

**Назначение**: Применение специфичных для компонента трансформаций и шаблонизации

---

### K8s модели (`k8s_models/`)

Python классы, представляющие ресурсы Kubernetes.

```
k8s_models/
├── base.py                  # Базовая K8s модель
├── configmap.py            # Модель ConfigMap
├── deployment.py           # Модель Deployment
├── service.py              # Модель Service
├── statefulset.py          # Модель StatefulSet
├── job.py                  # Модель Job
└── rbac.py                 # Модели RBAC
```

**Назначение**: Типобезопасные определения ресурсов Kubernetes

---

### Менеджеры развёртывания

#### `oculus_handler.py`

**Назначение**: Оркестрация развёртывания платформы  
**Ответственность**:

- Развёртывание namespace
- Создание secrets
- Развёртывание компонентов в порядке
- Управление жизненным циклом компонентов

**Ключевой класс**:

```python
class OculusDeploymentManager:
    def deploy_platform(self, spec: OculusSpec):
        # Развёртывание namespace
        # Создание S3 secrets
        # Развёртывание Consul
        # Развёртывание MinIO (если включён)
        # Развёртывание Mimir, Loki, Tempo
        # Развёртывание Grafana
        # Развёртывание Gateway
```

#### `tenant_handler.py`

**Назначение**: Управление ресурсами тенантов  
**Ответственность**:

- Создание namespaces тенантов
- Настройка лимитов тенантов
- Применение labels тенантов

#### `resource_applier.py`

**Назначение**: Применение ресурсов к Kubernetes  
**Ответственность**:

- Create/update/delete K8s ресурсов
- Обработка ошибок и повторные попытки
- Отчётность о статусе

#### `resource_deployer.py`

**Назначение**: Высокоуровневая оркестрация развёртывания

#### `resource_updater.py`

**Назначение**: Обновление существующих ресурсов

---

### Вспомогательные модули

#### `hpa_manager.py`

**Назначение**: Управление HorizontalPodAutoscalers  
**Функции**:

```python
def create_hpa(name, namespace, target, min_replicas, max_replicas, metrics):
    # Создание HPA ресурса
```

#### `image_manager.py`

**Назначение**: Управление тегами и реестрами образов контейнеров  
**Функции**:

```python
def get_image_name(component: str, version: str) -> str:
    # Возврат полного имени образа с реестром и тегом
```

#### `metrics_server.py`

**Назначение**: Экспорт Prometheus метрик оператора  
**Метрики**:

- Развёртывания платформ
- Статус компонентов
- Счётчики ошибок
- Длительность развёртывания

#### `serialization.py`

**Назначение**: Сериализация/десериализация ресурсов Kubernetes

---

## Структура тестов (`tests/`)

```
tests/
├── unit/                    # Модульные тесты
│   ├── test_models.py
│   ├── test_builders.py
│   ├── test_generators.py
│   └── test_configs.py
├── integration/             # Интеграционные тесты
│   ├── test_platform_deployment.py
│   ├── test_tenant_management.py
│   └── test_component_lifecycle.py
├── e2e/                     # End-to-end тесты
│   └── test_full_deployment.py
├── fixtures/                # Фикстуры тестов
│   └── sample_crds.py
└── conftest.py             # Конфигурация Pytest
```

---

## Структура документации (`docs/`)

```
docs/
├── mkdocs.yml              # Конфигурация MkDocs
├── Makefile                # Задачи документации
├── scripts/                # Скрипты сборки и сервера
└── docs/                   # Исходники документации
    ├── index.md            # Главная страница
    ├── user-guide/         # Пользовательская документация
    ├── developer-guide/    # Документация разработчика
    ├── api-reference/      # Справочник API
    └── ru/                 # Русские переводы
```

---

## Конфигурационные файлы

### `pyproject.toml`

**Назначение**: Конфигурация проекта и зависимости  
**Содержимое**:

- Метаданные проекта
- Зависимости
- Dev-зависимости (`docs`, `test` группы)
- Конфигурация инструментов (ruff, mypy, pytest)

### `uv.lock`

**Назначение**: Зафиксированные версии зависимостей  
**Генерируется**: `uv lock`

### `Dockerfile`

**Назначение**: Сборка образа контейнера оператора  
**Многоэтапная сборка**:

1. Build stage: Установка зависимостей
2. Runtime stage: Копирование кода и запуск оператора

---

## Ключевые паттерны проектирования

### Паттерн Builder

Каждый компонент имеет построитель, генерирующий его ресурсы Kubernetes:

```
Component Config → Builder → K8s Resources
```

### Паттерн Factory

Генераторы выступают фабриками для ресурсов Kubernetes:

```
Specification → Generator → K8s Resource Dict
```

### Паттерн Template

Базовые классы определяют структуру, подклассы реализуют детали:

```
BaseComponentBuilder → MimirBuilder, LokiBuilder, etc.
```

### Внедрение зависимостей (Dependency Injection)

Компоненты получают зависимости в конструкторах:

```python
class MimirBuilder:
    def __init__(self, config: ComponentConfig, storage: S3StorageConfig):
        self.config = config
        self.storage = storage
```

---

## Поток данных

### Поток развёртывания платформы

```mermaid
graph TD
    A[Пользователь применяет OculusPlatform CRD] --> B[Kopf handler получает событие]
    B --> C[handlers.py: create_platform]
    C --> D[OculusDeploymentManager]
    D --> E[Развёртывание namespace & secrets]
    E --> F[Развёртывание компонентов]
    F --> G[Component Builders]
    G --> H[Генерация конфигов]
    H --> I[Генерация K8s ресурсов]
    I --> J[ResourceApplier]
    J --> K[kubectl apply resources]
    K --> L[Обновление статуса]
```

### Поток сборки компонента

```mermaid
graph LR
    A[ComponentConfig] --> B[Builder]
    B --> C[Config Generator]
    C --> D[ConfigMap]
    B --> E[Resource Generators]
    E --> F[Deployment]
    E --> G[Service]
    E --> H[HPA]
    D --> I[Final Resources]
    F --> I
    G --> I
    H --> I
```

---

## Зависимости модулей

```mermaid
graph TD
    A[main.py] --> B[handlers.py]
    B --> C[oculus_handler.py]
    B --> D[tenant_handler.py]
    C --> E[builders/]
    E --> F[configs/]
    E --> G[generators/]
    E --> H[renderers/]
    G --> I[k8s_models/]
    C --> J[resource_applier.py]
    J --> K[models.py]
```

---

## Добавление новых компонентов

Для добавления нового компонента:

1. **Создайте модель** в `models.py`:

   ```python
   class NewComponentConfig(ComponentConfig):
       # Поля специфичные для компонента
   ```

2. **Создайте построитель** в `builders/new_component_builder.py`:

   ```python
   class NewComponentBuilder(BaseComponentBuilder):
       def build_resources(self):
           # Генерация ресурсов
   ```

3. **Создайте генератор конфигурации** в `configs/new_component/`:

   ```python
   def generate_config(config: NewComponentConfig):
       # Генерация YAML конфигурации
   ```

4. **Обновите обработчики** в `handlers.py`:
   - Добавьте компонент в поток развёртывания
   - Обработайте жизненный цикл компонента

5. **Добавьте тесты**:
   - Модульные тесты для построителя
   - Интеграционные тесты для развёртывания

6. **Обновите документацию**:
   - Страница компонента в руководстве пользователя
   - Справочник API

---

## Рабочий процесс разработки

### 1. Локальная разработка

```bash
# Установка зависимостей
cd operator
uv sync

# Запуск тестов
uv run pytest

# Локальный запуск оператора
uv run python -m oculus_operator.main
```

### 2. Сборка контейнера

```bash
# Сборка образа
docker build -t oculus-operator:dev .

# Запуск контейнера
docker run oculus-operator:dev
```

### 3. Развёртывание в кластер

```bash
# Применение CRD
kubectl apply -f helm/oculus-operator/templates/crd.yaml

# Развёртывание оператора
kubectl apply -f k8s/

# Применение платформы
kubectl apply -f examples/crd/oculus-platform.yaml
```

---

## Стиль кода и стандарты

### Стандарты Python

- **Форматтер**: ruff
- **Линтер**: ruff
- **Проверка типов**: mypy (опционально)
- **Длина строки**: 100 символов
- **Порядок импортов**: stdlib, third-party, local

### Соглашения об именовании

- **Файлы**: `snake_case.py`
- **Классы**: `PascalCase`
- **Функции**: `snake_case`
- **Константы**: `UPPER_SNAKE_CASE`
- **Приватные**: `_leading_underscore`

### Документация

- **Docstrings**: Все публичные функции и классы
- **Type Hints**: Все сигнатуры функций
- **Комментарии**: Объясняйте "почему", а не "что"

---

## Соображения производительности

### Генерация ресурсов

- Построители stateless и могут переиспользоваться
- Конфигурации кэшируются где возможно
- Ресурсы генерируются по требованию

### Вызовы Kubernetes API

- Batch операции где возможно
- Использование watches для обнаружения изменений
- Rate limiting встроен в Kopf

---

## Соображения безопасности

### Управление секретами

- S3 credentials хранятся в Kubernetes Secrets
- Никогда не логируйте чувствительную информацию
- Используйте RBAC для ограничения прав оператора

### Безопасность контейнера

- Non-root user в Dockerfile
- Минимальный базовый образ
- Регулярные security сканы

---

## Устранение неполадок

### Частые проблемы

**Ошибки импорта**:

- Убедитесь, что `PYTHONPATH` включает директорию оператора
- Проверьте успешность `uv sync`

**Ресурс не создан**:

- Проверьте логи оператора: `kubectl logs -n oculus-system deployment/oculus-operator`
- Убедитесь, что CRD установлен
- Проверьте RBAC разрешения

**Тесты падают**:

- Запустите `uv sync` для обновления зависимостей
- Проверьте валидность тестовых фикстур
- Проверьте тестовое окружение Kubernetes

---

## Следующие шаги

- [Спецификация CRD](crd-specification.md) — детальные схемы CRD
- [Расширение оператора](extending/index.md) — добавление пользовательской функциональности
- [Руководство по тестированию](testing.md) — написание и запуск тестов
- [Участие в разработке](contributing.md) — рекомендации по внесению вклада

