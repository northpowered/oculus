---
title: Тестирование
---

# Тестирование

Подробное руководство по тестированию Oculus Operator.

## Обзор

Oculus Operator использует **pytest** для тестирования с поддержкой:

- **Модульные тесты**: тестирование отдельных компонентов в изоляции
- **Интеграционные тесты**: тестирование взаимодействия компонентов
- **Тесты webhook'ов**: тестирование валидационных webhook'ов
- **Поддержка mock'ов**: mock-объекты для вызовов Kubernetes API
- **Покрытие кода**: отслеживание покрытия тестами

## Запуск тестов

### Быстрый старт

```bash
# Запуск всех тестов
uv run pytest

# Запуск с подробным выводом
uv run pytest -v

# Запуск конкретного файла
uv run pytest tests/test_handlers.py

# Запуск конкретного теста
uv run pytest tests/test_handlers.py::test_create_platform

# Остановка на первой ошибке
uv run pytest -x

# Запуск последних упавших тестов
uv run pytest --lf
```

### С покрытием

```bash
# Запуск с покрытием
uv run pytest --cov=oculus_operator

# Генерация HTML-отчёта
uv run pytest --cov=oculus_operator --cov-report=html

# Просмотр покрытия
open htmlcov/index.html

# Показать непокрытые строки
uv run pytest --cov=oculus_operator --cov-report=term-missing
```

### По категориям тестов

Тесты организованы с помощью маркеров pytest:

```bash
# Только модульные тесты
uv run pytest -m unit

# Только интеграционные тесты
uv run pytest -m integration

# Только тесты валидации webhook'ов
uv run pytest -m webhook

# Исключить интеграционные тесты
uv run pytest -m "not integration"
```

## Структура тестов

### Структура каталогов

```
tests/
├── conftest.py              # Фикстуры pytest
├── test_handlers.py         # Тесты обработчиков Kopf
├── test_models.py           # Тесты моделей Pydantic
├── test_builders/           # Тесты билдеров
│   ├── test_mimir_builder.py
│   ├── test_loki_builder.py
│   └── test_gateway_builder.py
├── test_generators/         # Тесты генераторов
│   ├── test_deployment_generator.py
│   └── test_service_generator.py
├── test_renderers/          # Тесты рендереров
│   ├── test_mimir_renderer.py
│   └── test_loki_renderer.py
└── fixtures/                # Тестовые данные
    ├── sample_specs.py
    └── mock_resources.py
```

### Категории тестов

Тесты помечаются декораторами:

```python
import pytest

@pytest.mark.unit
def test_unit_example():
    """Быстрый изолированный модульный тест."""
    pass

@pytest.mark.integration
def test_integration_example():
    """Интеграционный тест с зависимостями."""
    pass

@pytest.mark.webhook
def test_webhook_example():
    """Тест валидации webhook."""
    pass
```

## Написание тестов

### Модульные тесты

Тестирование отдельных функций/классов в изоляции:

```python
import pytest
from oculus_operator.models import OculusSpec, MimirConfig

@pytest.mark.unit
def test_oculusspec_defaults():
    """Тест значений по умолчанию OculusSpec."""
    spec = OculusSpec(
        namespace="test",
        storage={
            "backend": "s3",
            "s3": {
                "endpoint": "s3.amazonaws.com",
                "region": "us-east-1",
                "bucketName": "test-bucket"
            }
        }
    )
    
    # Проверка значений по умолчанию
    assert spec.namespace == "test"
    assert spec.mimir.enabled is True
    assert spec.mimir.replicas == 3
    assert spec.loki.enabled is True

@pytest.mark.unit
def test_mimir_config_validation():
    """Тест валидации конфигурации Mimir."""
    config = MimirConfig(
        enabled=True,
        replicas=5,
        version="2.15.0"
    )
    
    assert config.replicas == 5
    
    # Тест валидации
    with pytest.raises(ValueError):
        MimirConfig(replicas=0)  # Should fail (min=1)
```

### Интеграционные тесты

Тестирование взаимодействия компонентов:

```python
import pytest
from oculus_operator.oculus_handler import OculusDeploymentManager
from oculus_operator.models import OculusSpec

@pytest.mark.integration
def test_full_deployment(sample_spec, mock_k8s_client):
    """Тест полного развёртывания платформы."""
    manager = OculusDeploymentManager()
    
    # Развёртывание платформы
    success = manager.deploy_all_resources("test-ns", sample_spec)
    assert success
    
    # Проверка создания пространства имён
    assert mock_k8s_client.namespace_exists("test-ns")
    
    # Проверка создания Secret'ов
    secrets = mock_k8s_client.list_secrets("test-ns")
    assert "mimir-secret" in [s.metadata.name for s in secrets]
    
    # Проверка создания Deployment'ов
    deployments = mock_k8s_client.list_deployments("test-ns")
    assert len(deployments) > 0
```

### Тесты webhook'ов

Тестирование логики валидации:

```python
import pytest
import kopf
from oculus_operator.handlers import validate_oculus_platform

@pytest.mark.webhook
def test_validate_missing_storage():
    """Тест валидации без конфигурации хранилища."""
    spec = {
        "namespace": "test"
        # Missing storage
    }
    
    with pytest.raises(kopf.AdmissionError) as exc_info:
        validate_oculus_platform(
            spec=spec,
            name="test-platform",
            namespace="default"
        )
    
    assert "storage.s3.endpoint is required" in str(exc_info.value)

@pytest.mark.webhook
def test_validate_invalid_namespace():
    """Тест валидации неправильного пространства имён."""
    spec = {
        "namespace": "a" * 64,  # Too long
        "storage": {
            "s3": {"endpoint": "s3.amazonaws.com"}
        }
    }
    
    with pytest.raises(kopf.AdmissionError):
        validate_oculus_platform(
            spec=spec,
            name="test",
            namespace="default"
        )
```

## Фикстуры

### Общие фикстуры

Определены в `conftest.py`:

```python
import pytest
from oculus_operator.models import OculusSpec

@pytest.fixture
def sample_spec():
    """Пример OculusSpec для тестирования."""
    return OculusSpec(
        namespace="test",
        storage={
            "backend": "s3",
            "s3": {
                "endpoint": "minio.test.svc:9000",
                "region": "us-east-1",
                "bucketName": "test-bucket",
                "accessKeyId": "minioadmin",
                "secretAccessKey": "minioadmin",
                "forcePathStyle": True
            }
        },
        mimir={"enabled": True, "replicas": 1},
        loki={"enabled": True, "replicas": 1},
        tempo={"enabled": True, "replicas": 1},
        grafana={"enabled": True, "replicas": 1},
        consul={"enabled": True, "replicas": 1},
        minio={"enabled": True, "replicas": 1}
    )

@pytest.fixture
def mock_k8s_client(mocker):
    """Mock-клиент Kubernetes."""
    mock_client = mocker.MagicMock()
    
    # Mock общих методов
    mock_client.create_namespace.return_value = True
    mock_client.create_secret.return_value = True
    mock_client.create_deployment.return_value = True
    
    return mock_client
```

### Использование фикстур

```python
def test_with_fixtures(sample_spec, mock_k8s_client):
    """Тест с использованием фикстур."""
    # sample_spec и mock_k8s_client предоставляются автоматически
    assert sample_spec.namespace == "test"
    assert mock_k8s_client is not None
```

## Mocking

### Mock'инг Kubernetes API

```python
import pytest
from unittest.mock import Mock, MagicMock, patch

def test_deploy_namespace_new(mocker):
    """Тест создания нового пространства имён."""
    # Mock Kubernetes API
    mock_core_v1 = mocker.MagicMock()
    
    # Симуляция отсутствия пространства имён
    from kubernetes.client.rest import ApiException
    mock_core_v1.read_namespace.side_effect = ApiException(status=404)
    
    # Тест создания пространства имён
    mock_core_v1.create_namespace.return_value = True
    
    manager = OculusDeploymentManager()
    manager.core_v1 = mock_core_v1
    
    result = manager.deploy_namespace("test-ns")
    
    assert result is True
    mock_core_v1.create_namespace.assert_called_once()
```

### Mock'инг внешних сервисов

```python
@patch('oculus_operator.resource_applier.ResourceApplier')
def test_with_mocked_applier(mock_applier):
    """Тест с mock'ом resource applier."""
    mock_applier.return_value.apply.return_value = True
    
    # Ваш тестовый код здесь
    pass
```

## Тестовые данные

### Примеры спецификаций

```python
# tests/fixtures/sample_specs.py

MINIMAL_SPEC = {
    "namespace": "test",
    "storage": {
        "backend": "s3",
        "s3": {
            "endpoint": "minio:9000",
            "bucketName": "test"
        }
    }
}

FULL_SPEC = {
    "namespace": "test",
    "storage": {
        "backend": "s3",
        "s3": {
            "endpoint": "s3.amazonaws.com",
            "region": "us-east-1",
            "bucketName": "oculus-prod",
            "accessKeyId": "key",
            "secretAccessKey": "secret"
        }
    },
    "multitenancy": {
        "enabled": True,
        "authEnabled": True
    },
    "mimir": {
        "enabled": True,
        "replicas": 3,
        "hpa": {
            "enabled": True,
            "minReplicas": 3,
            "maxReplicas": 10
        }
    },
    # ... дополнительная конфигурация
}
```

## Параметризованные тесты

Тестирование множества сценариев:

```python
@pytest.mark.parametrize("replicas,expected", [
    (1, 1),
    (3, 3),
    (10, 10),
])
def test_replica_count(replicas, expected):
    """Тест различного количества реплик."""
    config = MimirConfig(enabled=True, replicas=replicas)
    assert config.replicas == expected

@pytest.mark.parametrize("config,should_fail", [
    ({"replicas": 0}, True),    # Invalid
    ({"replicas": 1}, False),   # Valid
    ({"replicas": 11}, True),   # Invalid
])
def test_validation(config, should_fail):
    """Тест валидации с различными конфигурациями."""
    if should_fail:
        with pytest.raises(ValueError):
            MimirConfig(**config)
    else:
        MimirConfig(**config)
```

## Асинхронные тесты

Тестирование асинхронного кода:

```python
import pytest

@pytest.mark.asyncio
async def test_async_handler():
    """Тест асинхронного обработчика."""
    result = await some_async_function()
    assert result is not None
```

## Вспомогательные инструменты

### Утверждения

```python
# Базовые утверждения
assert value == expected
assert value is True
assert value in collection
assert isinstance(value, MyClass)

# Приблизительные сравнения
assert pytest.approx(0.1 + 0.2) == 0.3

# Утверждения исключений
with pytest.raises(ValueError) as exc_info:
    raise ValueError("error message")
assert "error message" in str(exc_info.value)

# Утверждения предупреждений
with pytest.warns(UserWarning):
    warnings.warn("warning message", UserWarning)
```

### Маркеры тестов

```python
@pytest.mark.skip(reason="Not implemented yet")
def test_future_feature():
    pass

@pytest.mark.skipif(sys.version_info < (3, 13), reason="Requires Python 3.13+")
def test_python_313_feature():
    pass

@pytest.mark.xfail(reason="Known issue")
def test_known_bug():
    pass
```

## Покрытие кода

### Конфигурация

В `pyproject.toml`:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
addopts = [
    "-v",
    "--strict-markers",
    "--tb=short",
    "--cov=oculus_operator",
    "--cov-report=term-missing",
    "--cov-report=html",
]
markers = [
    "unit: Unit tests",
    "integration: Integration tests",
    "webhook: Webhook validation tests",
]
```

### Цели покрытия

- **Общее покрытие**: >80%
- **Критические пути**: >90%
- **Новый код**: 100%

### Проверка покрытия

```bash
# Отчёт в терминале
uv run pytest --cov=oculus_operator --cov-report=term

# HTML-отчёт
uv run pytest --cov=oculus_operator --cov-report=html
open htmlcov/index.html

# XML-отчёт (для CI)
uv run pytest --cov=oculus_operator --cov-report=xml
```

## Непрерывная интеграция

### Пример GitHub Actions

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Install uv
        uses: astral-sh/setup-uv@v1
      
      - name: Install dependencies
        run: uv sync --all-groups
      
      - name: Run linters
        run: |
          uv run black --check oculus_operator/
          uv run isort --check oculus_operator/
          uv run flake8 oculus_operator/
      
      - name: Run tests
        run: uv run pytest --cov=oculus_operator --cov-report=xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

## Лучшие практики

### 1. Именование тестов

```python
# Хорошо: описательное название
def test_mimir_builder_creates_statefulset_with_correct_replicas():
    pass

# Плохо: неинформативное название
def test_mimir():
    pass
```

### 2. Arrange-Act-Assert

```python
def test_example():
    # Arrange: подготовка тестовых данных
    spec = OculusSpec(...)
    
    # Act: выполнение тестируемого кода
    result = function_under_test(spec)
    
    # Assert: проверка результата
    assert result == expected
```

### 3. Один концепт на тест

```python
# Хорошо: один концепт
def test_validation_rejects_missing_endpoint():
    # Тестируем одну вещь
    pass

def test_validation_rejects_invalid_replicas():
    # Тестируем другую вещь
    pass

# Плохо: несколько концептов
def test_validation():
    # Тестируем сразу несколько вещей
    pass
```

### 4. Использование фикстур

```python
# Хорошо: переиспользуемая фикстура
@pytest.fixture
def sample_spec():
    return OculusSpec(...)

def test_one(sample_spec):
    # Используем фикстуру
    pass

def test_two(sample_spec):
    # Переиспользуем фикстуру
    pass
```

### 5. Mock'инг внешних зависимостей

```python
# Хорошо: mock Kubernetes API
def test_deploy(mock_k8s_client):
    manager = OculusDeploymentManager()
    manager.core_v1 = mock_k8s_client
    # Тестируем без реального кластера
```

## Устранение неполадок

### Тесты падают локально

```bash
# Очистка кэша pytest
rm -rf .pytest_cache/

# Переустановка зависимостей
uv sync --all-groups

# Запуск с подробным выводом
uv run pytest -vv
```

### Ошибки импорта

```bash
# Проверка установки пакета
uv run python -c "import oculus_operator"

# Переустановка в редактируемом режиме
uv sync
```

### Покрытие не генерируется

```bash
# Установка плагина покрытия
uv add --group dev pytest-cov

# Проверка наличия .coveragerc
cat .coveragerc
```

## Следующие шаги

- :material-folder: [Структура проекта](project-structure.md) — организация кода
- :material-puzzle: [Расширение](extending/index.md) — добавление функций
- :material-account-group: [Участие в разработке](contributing.md) — внесение вклада

