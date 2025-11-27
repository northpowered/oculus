# Stage 7: Translate Developer Guide - Testing and Contributing

## Objective

Translate the testing guide and contributing guide for developers.

## Files to Translate

| Source (English) | Target (Russian) |
|------------------|------------------|
| `docs/developer-guide/testing.md` | `docs/ru/developer-guide/testing.md` |
| `docs/developer-guide/contributing.md` | `docs/ru/developer-guide/contributing.md` |

## Prerequisites

- Stages 1-6 completed

## Key Terms

| English | Russian |
|---------|---------|
| Testing | Тестирование |
| Unit tests | Модульные тесты |
| Integration tests | Интеграционные тесты |
| Coverage | Покрытие |
| Contributing | Участие в разработке |
| Pull Request | Pull Request (keep English) |
| Code review | Код-ревью |
| Code style | Стиль кода |

---

## File 1: docs/ru/developer-guide/testing.md

### Translation Template

```markdown
---
title: Тестирование
---

# Тестирование

Руководство по запуску и написанию тестов для Oculus Operator.

## Запуск тестов

### Все тесты

```bash
pytest
```

### С покрытием

```bash
pytest --cov=oculus_operator --cov-report=html
```

### Конкретный файл

```bash
pytest tests/test_handlers.py
```

### Конкретный тест

```bash
pytest tests/test_handlers.py::test_create_platform
```

## Категории тестов

Тесты организованы по маркерам:

```bash
# Только модульные тесты
pytest -m unit

# Только интеграционные тесты
pytest -m integration

# Тесты webhook'ов
pytest -m webhook
```

## Структура тестов

```
tests/
├── conftest.py          # Фикстуры pytest
├── test_handlers.py     # Тесты обработчиков
├── test_models.py       # Тесты моделей
├── test_configs/        # Тесты конфигураций
├── test_renderers/      # Тесты рендереров
└── test_integration/    # Интеграционные тесты
```

## Написание тестов

### Пример модульного теста

```python
import pytest
from oculus_operator.models import OculusSpec

def test_oculusspec_defaults():
    spec = OculusSpec(
        storage={"s3": {"endpoint": "http://minio:9000"}}
    )
    assert spec.namespace == "oculus"
    assert spec.mimir.replicas == 3
```

### Пример интеграционного теста

```python
@pytest.mark.integration
def test_full_deployment(k8s_client, sample_spec):
    manager = OculusDeploymentManager()
    manager.deploy_all_resources("test-ns", sample_spec)
    
    deployments = k8s_client.list_deployments("test-ns")
    assert len(deployments) > 0
```

### Использование фикстур

```python
@pytest.fixture
def sample_spec():
    return OculusSpec(
        storage={"s3": {"endpoint": "http://minio:9000"}}
    )

def test_with_fixture(sample_spec):
    assert sample_spec.mimir.enabled
```

## Требования к покрытию

- Минимальное покрытие: 80%
- Новый код должен иметь тесты
- Критические пути: 100%

## Запуск в CI

Тесты автоматически запускаются при:
- Push в любую ветку
- Создании Pull Request
- Merge в main

## Отладка тестов

```bash
# Подробный вывод
pytest -v

# Остановка на первой ошибке
pytest -x

# Отладочный вывод print
pytest -s

# Последний упавший тест
pytest --lf
```
```

---

## File 2: docs/ru/developer-guide/contributing.md

### Translation Template

```markdown
---
title: Участие в разработке
---

# Участие в разработке

Руководство по внесению вклада в Oculus Operator.

## Начало работы

### Настройка окружения

```bash
# Клонирование репозитория
git clone https://github.com/oculus/oculus-operator
cd oculus-operator/operator

# Создание виртуального окружения
python -m venv .venv
source .venv/bin/activate

# Установка зависимостей разработки
pip install -e ".[dev]"
```

### Проверка установки

```bash
# Запуск тестов
pytest

# Проверка линтеров
make lint
```

## Стиль кода

### Форматирование

Проект использует:
- **black** — форматирование кода
- **isort** — сортировка импортов
- **flake8** — линтер

```bash
# Форматирование
black oculus_operator tests
isort oculus_operator tests

# Проверка
black --check oculus_operator tests
flake8 oculus_operator tests
```

### Соглашения

- Длина строки: 100 символов
- Type hints для публичных функций
- Docstrings для классов и функций

## Процесс Pull Request

### 1. Создание ветки

```bash
git checkout -b feature/my-feature
```

### 2. Внесение изменений

- Пишите понятные коммиты
- Добавляйте тесты для нового кода
- Обновляйте документацию

### 3. Коммиты

Формат сообщений коммитов:

```
<тип>: краткое описание

Подробное описание изменений (опционально)

Fixes #123
```

Типы:
- `feat` — новая функциональность
- `fix` — исправление ошибки
- `docs` — документация
- `test` — тесты
- `refactor` — рефакторинг

### 4. Отправка Pull Request

```bash
git push origin feature/my-feature
```

Создайте Pull Request на GitHub с:
- Описанием изменений
- Связью с Issue (если есть)
- Скриншотами (для UI)

### 5. Код-ревью

- Отвечайте на комментарии
- Вносите запрошенные изменения
- Убедитесь, что CI проходит

## Чеклист Pull Request

- [ ] Код отформатирован (black, isort)
- [ ] Линтер проходит (flake8)
- [ ] Тесты написаны и проходят
- [ ] Документация обновлена
- [ ] Changelog обновлён (если нужно)

## Релизы

### Версионирование

Проект использует Semantic Versioning:
- MAJOR — несовместимые изменения API
- MINOR — новая функциональность
- PATCH — исправления ошибок

### Процесс релиза

1. Обновить версию в `pyproject.toml`
2. Обновить CHANGELOG
3. Создать тег: `git tag v0.2.0`
4. Push тега: `git push --tags`

## Получение помощи

- [GitHub Issues](https://github.com/oculus/oculus-operator/issues)
- [GitHub Discussions](https://github.com/oculus/oculus-operator/discussions)
```

---

## Quality Checklist

- [ ] All commands unchanged
- [ ] All tool names (pytest, black, flake8) in English
- [ ] Git commands unchanged
- [ ] Commit message format preserved
- [ ] Internal links work

## Next Stage

Proceed to `08_api_reference.md` for API documentation translation.


