# Stage 6: Translate Developer Guide Extension Pages

## Objective

Translate CRD specification and extension guides for adding custom components, builders, and renderers.

## Files to Translate

| Source (English) | Target (Russian) |
|------------------|------------------|
| `docs/developer-guide/crd-specification.md` | `docs/ru/developer-guide/crd-specification.md` |
| `docs/developer-guide/extending/index.md` | `docs/ru/developer-guide/extending/index.md` |
| `docs/developer-guide/extending/adding-components.md` | `docs/ru/developer-guide/extending/adding-components.md` |
| `docs/developer-guide/extending/custom-builders.md` | `docs/ru/developer-guide/extending/custom-builders.md` |
| `docs/developer-guide/extending/custom-renderers.md` | `docs/ru/developer-guide/extending/custom-renderers.md` |

## Prerequisites

- Stages 1-5 completed
- Create directory: `mkdir -p docs/ru/developer-guide/extending`

## Key Terms

| English | Russian |
|---------|---------|
| CRD Specification | Спецификация CRD |
| Extending | Расширение |
| Adding Components | Добавление компонентов |
| Custom Builders | Пользовательские билдеры |
| Custom Renderers | Пользовательские рендереры |
| Schema | Схема |
| Validation | Валидация |
| Field | Поле |

## Translation Rules

### Keep in English

- All CRD field names (`enabled`, `replicas`, `bucketName`)
- All Python class/function names
- All type names (`boolean`, `string`, `integer`)
- Kubernetes resource types

### Translate

- Descriptions and explanations
- Section headings
- Comments in prose (not in code)

---

## File 1: docs/ru/developer-guide/crd-specification.md

### Template Structure

```markdown
---
title: Спецификация CRD
---

# Спецификация CRD

Полная документация схемы OculusPlatform Custom Resource Definition.

## Обзор

OculusPlatform CRD определяет конфигурацию платформы наблюдаемости.

## Схема

### Метаданные

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: my-platform
  namespace: default
```

### spec.namespace

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | Нет |
| По умолчанию | `"oculus"` |

Namespace для развёртывания компонентов.

[Continue for each field...]
```

---

## File 2: docs/ru/developer-guide/extending/index.md

### Template

```markdown
---
title: Расширение оператора
---

# Расширение Oculus Operator

Руководство по добавлению новой функциональности в оператор.

## Точки расширения

- **Новые компоненты** — добавление поддержки новых систем
- **Пользовательские билдеры** — изменение генерации ресурсов
- **Пользовательские рендереры** — изменение конфигурационных файлов

## Руководства

- [Добавление компонентов](adding-components.md)
- [Пользовательские билдеры](custom-builders.md)
- [Пользовательские рендереры](custom-renderers.md)
```

---

## File 3: docs/ru/developer-guide/extending/adding-components.md

### Key Sections

```markdown
# Добавление новых компонентов

Пошаговое руководство по добавлению поддержки нового компонента.

## Шаги

### Шаг 1: Обновление CRD схемы

Добавьте секцию для нового компонента в `k8s/crd.yaml`.

### Шаг 2: Добавление Pydantic моделей

Создайте модели в `models.py`:

```python
class MyComponentConfig(ComponentConfig):
    custom_field: str = Field(default="value")
```

### Шаг 3: Создание Builder

[Code examples unchanged...]

### Шаг 4: Создание Renderer

[Code examples unchanged...]

### Шаг 5: Регистрация в ComponentBuilder

[Code examples unchanged...]

### Шаг 6: Добавление тестов

[Testing examples...]
```

---

## File 4: docs/ru/developer-guide/extending/custom-builders.md

### Key Sections

```markdown
# Пользовательские билдеры

Билдеры отвечают за создание Kubernetes ресурсов.

## BaseComponentBuilder

Все билдеры наследуют от `BaseComponentBuilder`:

```python
class BaseComponentBuilder(ABC):
    @abstractmethod
    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        pass
```

## Создание билдера

```python
class MyBuilder(BaseComponentBuilder):
    def __init__(self):
        super().__init__("mycomponent")
    
    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        # Реализация
        pass
```

## Основные методы

| Метод | Описание |
|-------|----------|
| `build_all()` | Точка входа, возвращает все ресурсы |
| `is_enabled()` | Проверка, включён ли компонент |
| `get_image()` | Получение образа контейнера |
| `get_replicas()` | Получение количества реплик |
```

---

## File 5: docs/ru/developer-guide/extending/custom-renderers.md

### Key Sections

```markdown
# Пользовательские рендереры

Рендереры генерируют конфигурационные файлы компонентов.

## ConfigRenderer

Базовый класс для рендереров:

```python
class ConfigRenderer(ABC):
    @abstractmethod
    def render(self, component: str) -> str:
        pass
```

## Создание рендерера

```python
class MyRenderer(ConfigRenderer):
    def render(self, component: str) -> str:
        config = {
            "setting": self.get_setting_value(),
        }
        return yaml.dump(config)
```

## Вспомогательные методы

| Метод | Описание |
|-------|----------|
| `get_s3_endpoint()` | Получить S3 endpoint |
| `get_bucket_name()` | Получить имя бакета |
| `get_consul_host()` | Получить адрес Consul |
```

---

## Quality Checklist

- [ ] All code examples unchanged
- [ ] All field/class names in English
- [ ] Method descriptions translated
- [ ] Tables translated (except technical columns)
- [ ] Internal links work

## Next Stage

Proceed to `07_developer_guide_dev.md` for testing and contributing guides.


