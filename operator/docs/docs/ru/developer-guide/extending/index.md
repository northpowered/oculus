# Расширение оператора

Это руководство объясняет, как расширить Oculus Operator пользовательской функциональностью.

## Обзор

Oculus Operator спроектирован для расширения. Вы можете:

- **Добавить новые компоненты** — интегрировать дополнительные инструменты наблюдаемости
- **Пользовательские билдеры** — создать логику генерации ресурсов
- **Пользовательские рендереры** — реализовать пользовательские шаблоны и преобразования
- **Пользовательские валидаторы** — добавить правила валидации
- **Пользовательские контроллеры** — создать дополнительные контроллеры

---

## Когда расширять, а когда настраивать

### Используйте конфигурацию, когда

- ✅ Изменяете настройки существующих компонентов
- ✅ Меняете лимиты ресурсов
- ✅ Включаете/отключаете функции
- ✅ Настраиваете бэкенды хранилища
- ✅ Добавляете аннотации/метки

**Пример**: Изменение количества реплик Mimir
```yaml
spec:
  mimir:
    replicas: 5
    resources:
      requests:
        cpu: "2"
```

### Расширяйте оператор, когда

- ✅ Добавляете совершенно новые компоненты (например, Alertmanager, Thanos)
- ✅ Реализуете пользовательские паттерны развёртывания
- ✅ Интегрируете с внешними системами
- ✅ Добавляете пользовательскую логику валидации
- ✅ Реализуете пользовательские преобразования ресурсов

**Пример**: Добавление компонента Alertmanager
```python
class AlertmanagerBuilder(BaseComponentBuilder):
    def build_resources(self):
        # Логика пользовательского билдера
```

---

## Точки расширения

Оператор предоставляет несколько точек расширения:

### 1. Билдеры компонентов

**Назначение**: Генерация Kubernetes ресурсов для компонентов  
**Расположение**: `oculus_operator/builders/`  
**Базовый класс**: `BaseComponentBuilder`

**Используйте, когда**:
- Добавляете новые компоненты наблюдаемости
- Настраиваете генерацию ресурсов
- Реализуете сложные паттерны развёртывания

**Руководство**: [Добавление компонентов](adding-components.md)

### 2. Генераторы конфигурации

**Назначение**: Генерация конфигурационных файлов для компонентов  
**Расположение**: `oculus_operator/configs/`  
**Базовый класс**: Специфичен для каждого компонента

**Используйте, когда**:
- Добавляете конфигурацию для новых компонентов
- Реализуете пользовательскую логику генерации конфигурации
- Шаблонизируете конфигурационные файлы

**Руководство**: [Пользовательские билдеры](custom-builders.md)

### 3. Рендереры

**Назначение**: Применение шаблонов и преобразований к ресурсам  
**Расположение**: `oculus_operator/renderers/`  
**Базовый класс**: `BaseRenderer`

**Используйте, когда**:
- Реализуете пользовательскую шаблонизацию
- Применяете преобразования к ресурсам
- Добавляете динамическую конфигурацию

**Руководство**: [Пользовательские рендереры](custom-renderers.md)

### 4. Валидаторы

**Назначение**: Валидация спецификаций CRD  
**Расположение**: `oculus_operator/models.py`  
**Фреймворк**: Валидаторы Pydantic

**Используйте, когда**:
- Добавляете правила валидации полей
- Реализуете кросс-валидацию полей
- Применяете бизнес-логику

**Пример**:
```python
@field_validator("replicas")
@classmethod
def validate_replicas(cls, v: int) -> int:
    if v < 1 or v > 10:
        raise ValueError("replicas must be 1-10")
    return v
```

### 5. Обработчики

**Назначение**: Обработка событий жизненного цикла CRD  
**Расположение**: `oculus_operator/handlers.py`  
**Фреймворк**: Обработчики Kopf

**Используйте, когда**:
- Добавляете пользовательскую логику create/update/delete
- Реализуете пользовательскую реконсиляцию
- Обрабатываете специальные события

**Пример**:
```python
@kopf.on.create('oculus.io', 'v1', 'alertmanagers')
async def create_alertmanager(spec, **kwargs):
    # Обработка создания alertmanager
```

---

## Архитектура расширений

### Паттерн расширения компонента

```mermaid
graph TD
    A[New Component Config] --> B[Component Builder]
    B --> C[Config Generator]
    B --> D[Resource Generators]
    C --> E[ConfigMap]
    D --> F[Deployment]
    D --> G[Service]
    D --> H[Other Resources]
    E --> I[Apply to Cluster]
    F --> I
    G --> I
    H --> I
```

### Рабочий процесс расширения

1. **Определить модель** — добавить Pydantic модель для конфигурации
2. **Создать билдер** — реализовать билдер для генерации ресурсов
3. **Создать генератор конфигурации** — генерировать конфигурацию компонента
4. **Обновить CRD** — добавить поля в схему CRD
5. **Обновить обработчики** — добавить компонент в процесс развёртывания
6. **Добавить тесты** — модульные и интеграционные тесты
7. **Обновить документацию** — пользовательская и разработческая документация

---

## Быстрый старт: Добавление компонента

Вот минимальный пример добавления нового компонента:

### 1. Определение модели

```python
# oculus_operator/models.py

class AlertmanagerConfig(ComponentConfig):
    """Alertmanager configuration."""
    
    replicas: int = Field(default=3, ge=1, le=5)
    version: str = Field(default="0.26.0")
```

### 2. Создание билдера

```python
# oculus_operator/builders/alertmanager_builder.py

from .base import BaseComponentBuilder

class AlertmanagerBuilder(BaseComponentBuilder):
    def __init__(self, config: AlertmanagerConfig, namespace: str):
        self.config = config
        self.namespace = namespace
    
    def build_resources(self) -> Dict[str, Any]:
        return {
            'configmap': self.build_configmap(),
            'deployment': self.build_deployment(),
            'service': self.build_service(),
        }
```

### 3. Обновление CRD

```yaml
# helm/oculus-operator/templates/crd.yaml

alertmanager:
  type: object
  properties:
    enabled:
      type: boolean
      default: false
    replicas:
      type: integer
      minimum: 1
      maximum: 5
      default: 3
```

### 4. Обновление обработчика

```python
# oculus_operator/oculus_handler.py

def deploy_platform(self, spec: OculusSpec):
    # ... существующие компоненты ...
    
    if spec.alertmanager and spec.alertmanager.enabled:
        builder = AlertmanagerBuilder(spec.alertmanager, self.namespace)
        resources = builder.build_resources()
        self.apply_resources(resources)
```

---

## Лучшие практики расширения

### Организация кода

1. **Один компонент — один файл билдера**
2. **Группируйте связанные конфигурации в подкаталоги**
3. **Делайте билдеры stateless**
4. **Используйте dependency injection**
5. **Следуйте существующим паттернам**

### Соглашения об именовании

```python
# Билдер
class ComponentNameBuilder(BaseComponentBuilder)

# Конфигурация
class ComponentNameConfig(ComponentConfig)

# Имена файлов
component_name_builder.py
component_name_config.py
```

### Обработка ошибок

```python
class MyBuilder(BaseComponentBuilder):
    def build_resources(self) -> Dict[str, Any]:
        try:
            return self._generate_resources()
        except Exception as e:
            logger.error(f"Failed to build resources: {e}")
            raise BuildError(f"Component build failed: {e}")
```

### Стратегия тестирования

1. **Unit Tests**: Тестируйте билдеры изолированно
2. **Integration Tests**: Тестируйте развёртывание компонента
3. **E2E Tests**: Тестируйте полную платформу с компонентом

```python
def test_alertmanager_builder():
    config = AlertmanagerConfig(replicas=3)
    builder = AlertmanagerBuilder(config, "test-ns")
    resources = builder.build_resources()
    
    assert 'deployment' in resources
    assert resources['deployment']['spec']['replicas'] == 3
```

---

## Распространённые паттерны расширения

### Паттерн 1: Добавление компонента хранилища

**Случай использования**: Добавление Thanos, VictoriaMetrics и т.д.

**Шаги**:
1. Создайте модель конфигурации с полями для хранилища
2. Создайте билдер, генерирующий StatefulSet (не Deployment)
3. Создайте генератор конфигурации для хранилища
4. Добавьте генерацию PersistentVolumeClaim
5. Обновите секцию storage в CRD

### Паттерн 2: Добавление UI-компонента

**Случай использования**: Добавление пользовательского дашборда, админ-интерфейса

**Шаги**:
1. Создайте модель конфигурации с UI-специфичными полями
2. Создайте билдер с поддержкой Ingress
3. Генерируйте Deployment + Service + Ingress
4. Добавьте аутентификацию при необходимости
5. Настройте подключения к источникам данных

### Паттерн 3: Добавление Sidecar

**Случай использования**: Добавление сборщика логов, экспортёра метрик

**Шаги**:
1. Модифицируйте существующие билдеры deployment
2. Добавьте sidecar-контейнер в pod spec
3. Добавьте общие volumes при необходимости
4. Настройте sidecar в конфигурации компонента

### Паттерн 4: Добавление CRD

**Случай использования**: Добавление нового custom resource

**Шаги**:
1. Определите YAML CRD
2. Создайте Pydantic модель
3. Создайте обработчик Kopf
4. Создайте билдер для ресурсов
5. Добавьте в шаблоны CRD

---

## Примеры расширений

### Пример 1: Простой компонент

Добавление Prometheus Blackbox Exporter:

```python
class BlackboxConfig(ComponentConfig):
    replicas: int = 1
    version: str = "0.24.0"

class BlackboxBuilder(BaseComponentBuilder):
    def build_deployment(self):
        return {
            'apiVersion': 'apps/v1',
            'kind': 'Deployment',
            'metadata': {
                'name': 'blackbox-exporter',
                'namespace': self.namespace,
            },
            'spec': {
                'replicas': self.config.replicas,
                'template': {
                    'spec': {
                        'containers': [{
                            'name': 'blackbox',
                            'image': f'prom/blackbox-exporter:{self.config.version}',
                        }]
                    }
                }
            }
        }
```

### Пример 2: Компонент с пользовательской конфигурацией

Добавление Alertmanager с пользовательской конфигурацией:

```python
def generate_alertmanager_config(receivers: List[str]) -> Dict:
    return {
        'global': {
            'resolve_timeout': '5m',
        },
        'route': {
            'receiver': 'default',
        },
        'receivers': [
            {'name': receiver} for receiver in receivers
        ]
    }
```

### Пример 3: Компонент с зависимостями

Добавление компонента, зависящего от другого:

```python
class AlertmanagerBuilder(BaseComponentBuilder):
    def __init__(self, config, namespace, mimir_endpoint):
        self.config = config
        self.namespace = namespace
        self.mimir_endpoint = mimir_endpoint  # Зависимость
    
    def build_configmap(self):
        config = {
            'alertmanager': {
                'external_url': f'http://alertmanager.{self.namespace}',
            },
            'mimir_endpoint': self.mimir_endpoint,  # Использование зависимости
        }
        return self.generate_configmap(config)
```

---

## Тестирование расширений

### Модульное тестирование

```python
import pytest
from oculus_operator.builders.alertmanager_builder import AlertmanagerBuilder
from oculus_operator.models import AlertmanagerConfig

def test_alertmanager_builder():
    config = AlertmanagerConfig(replicas=3, version="0.26.0")
    builder = AlertmanagerBuilder(config, "test-ns")
    
    resources = builder.build_resources()
    
    assert 'deployment' in resources
    assert 'service' in resources
    assert resources['deployment']['spec']['replicas'] == 3
```

### Интеграционное тестирование

```python
@pytest.mark.integration
async def test_alertmanager_deployment(k8s_client):
    spec = OculusSpec(
        namespace="test",
        alertmanager=AlertmanagerConfig(enabled=True, replicas=2)
    )
    
    handler = OculusDeploymentManager(spec)
    await handler.deploy_platform()
    
    # Проверка существования deployment
    deployment = k8s_client.get_deployment("alertmanager", "test")
    assert deployment.spec.replicas == 2
```

---

## Отладка расширений

### Включение отладочного логирования

```python
import logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class MyBuilder(BaseComponentBuilder):
    def build_resources(self):
        logger.debug(f"Building resources for {self.config}")
        resources = self._generate()
        logger.debug(f"Generated: {resources.keys()}")
        return resources
```

### Режим Dry-Run

```python
def apply_resources(self, resources, dry_run=False):
    for name, resource in resources.items():
        if dry_run:
            print(f"Would create: {resource['kind']} {resource['metadata']['name']}")
        else:
            self.k8s_client.create(resource)
```

### Инспекция ресурсов

```bash
# Проверка сгенерированных ресурсов
kubectl get all -n test-namespace

# Описание ресурсов
kubectl describe deployment alertmanager -n test-namespace

# Проверка логов
kubectl logs -n test-namespace deployment/alertmanager
```

---

## Внесение вклада в расширения

### Процесс внесения вклада

1. **Обсуждение**: Откройте GitHub issue для обсуждения расширения
2. **Проектирование**: Задокументируйте дизайн и изменения API
3. **Реализация**: Напишите код, следуя стандартам проекта
4. **Тестирование**: Добавьте комплексные тесты
5. **Документация**: Обновите пользовательскую и разработческую документацию
6. **Отправка**: Создайте pull request

### Чек-лист код-ревью

- [ ] Следует существующим паттернам кода
- [ ] Включает модульные тесты
- [ ] Включает интеграционные тесты
- [ ] Обновляет CRD при необходимости
- [ ] Обновляет API reference
- [ ] Обновляет руководство пользователя
- [ ] Добавляет документацию компонента
- [ ] Нет ломающих изменений в существующем API

---

## Ресурсы

### Руководства по расширению

- [Добавление компонентов](adding-components.md) — полное руководство по добавлению новых компонентов
- [Пользовательские билдеры](custom-builders.md) — создание пользовательских билдеров ресурсов
- [Пользовательские рендереры](custom-renderers.md) — реализация пользовательских рендереров

### Справочная документация

- [Структура проекта](../project-structure.md) — организация кода
- [Спецификация CRD](../crd-specification.md) — детали схемы CRD
- [API Reference](../../api-reference/index.md) — пользовательский API

### Внешние ресурсы

- [Документация Kopf](https://kopf.readthedocs.io/) — фреймворк Kubernetes операторов
- [Документация Pydantic](https://docs.pydantic.dev/) — валидация данных
- [Kubernetes API](https://kubernetes.io/docs/reference/) — ресурсы Kubernetes

---

## Следующие шаги

- [Добавление нового компонента](adding-components.md) — пошаговое руководство
- [Создание пользовательского билдера](custom-builders.md) — реализация билдера
- [Реализация пользовательского рендерера](custom-renderers.md) — паттерны рендереров

