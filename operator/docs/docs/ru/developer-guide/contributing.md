---
title: Участие в разработке
---

# Участие в разработке

Благодарим за интерес к участию в разработке Oculus Operator! Это руководство поможет вам начать.

## Быстрый старт

```bash
# 1. Форк и клонирование
git clone https://github.com/YOUR_USERNAME/oculus-operator.git
cd oculus-operator/operator

# 2. Установка зависимостей
uv sync --all-groups

# 3. Применение CRD
kubectl apply -f k8s/crd.yaml

# 4. Запуск тестов
uv run pytest

# 5. Внесение изменений
# ... редактирование кода ...

# 6. Форматирование и линтинг
uv run black oculus_operator/
uv run isort oculus_operator/
uv run flake8 oculus_operator/

# 7. Повторный запуск тестов
uv run pytest --cov=oculus_operator

# 8. Коммит и push
git add .
git commit -m "feat: your feature description"
git push origin your-branch

# 9. Открытие Pull Request
```

## Настройка окружения разработки

### Предварительные требования

- **Python 3.13+**
- **uv** — быстрый менеджер пакетов Python ([установка](https://docs.astral.sh/uv/))
- **kubectl** — CLI для Kubernetes
- **Docker** — для сборки образов
- **Кластер Kubernetes** — kind, minikube или реальный кластер

### Начальная настройка

```bash
# Клонирование репозитория
git clone https://github.com/oculus/oculus-operator.git
cd oculus-operator/operator

# Установка всех зависимостей (включая dev и docs)
uv sync --all-groups

# Проверка установки
uv run python -c "import oculus_operator; print('OK')"
```

### Локальный запуск оператора

```bash
# Применение CRD к вашему кластеру
kubectl apply -f k8s/crd.yaml

# Запуск оператора в режиме verbose
uv run kopf run oculus_operator/main.py --verbose

# В другом терминале применение тестовой платформы
kubectl apply -f ../examples/crd/oculus-platform.yaml
```

## Стиль кода

Мы используем несколько инструментов для поддержания качества кода:

### Black (форматирование кода)

```bash
# Форматирование всего кода
uv run black oculus_operator/

# Проверка без изменения
uv run black --check oculus_operator/
```

**Конфигурация** (в `pyproject.toml`):
```toml
[tool.black]
line-length = 100
target-version = ['py313']
```

### isort (сортировка импортов)

```bash
# Сортировка импортов
uv run isort oculus_operator/

# Проверка без изменения
uv run isort --check oculus_operator/
```

**Конфигурация** (в `pyproject.toml`):
```toml
[tool.isort]
profile = "black"
line_length = 100
src_paths = ["oculus_operator", "tests"]
```

### Flake8 (линтер)

```bash
# Запуск линтера
uv run flake8 oculus_operator/
```

**Конфигурация** (в `.flake8` или `setup.cfg`):
```ini
[flake8]
max-line-length = 100
extend-ignore = E203, W503
exclude = .git,__pycache__,build,dist
```

### Mypy (проверка типов)

```bash
# Запуск проверки типов
uv run mypy oculus_operator/
```

**Конфигурация** (в `pyproject.toml`):
```toml
[tool.mypy]
python_version = "3.13"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = false
ignore_missing_imports = true
```

### Проверка всего перед коммитом

Запуск всех проверок перед коммитом:

```bash
#!/bin/bash
# Сохраните как scripts/pre-commit.sh

set -e

echo "Running black..."
uv run black oculus_operator/

echo "Running isort..."
uv run isort oculus_operator/

echo "Running flake8..."
uv run flake8 oculus_operator/

echo "Running mypy..."
uv run mypy oculus_operator/

echo "Running tests..."
uv run pytest

echo "✅ All checks passed!"
```

## Тестирование

### Запуск тестов

```bash
# Запуск всех тестов
uv run pytest

# Запуск с покрытием
uv run pytest --cov=oculus_operator --cov-report=html

# Запуск конкретного файла
uv run pytest tests/test_handlers.py

# Запуск конкретного теста
uv run pytest tests/test_handlers.py::test_create_platform

# Запуск по маркеру
uv run pytest -m unit
uv run pytest -m integration
```

### Написание тестов

Размещайте тесты в каталоге `tests/`:

```python
import pytest
from oculus_operator.models import OculusSpec

def test_oculusspec_validation():
    """Тест валидации OculusSpec."""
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
    assert spec.namespace == "test"
    assert spec.storage.s3.endpoint == "s3.amazonaws.com"

@pytest.mark.unit
def test_component_builder():
    """Тест билдера компонента."""
    # Ваш тест здесь
    pass
```

### Покрытие тестами

Мы стремимся к **>80% покрытию тестами**:

```bash
# Генерация отчёта о покрытии
uv run pytest --cov=oculus_operator --cov-report=term --cov-report=html

# Просмотр HTML-отчёта
open htmlcov/index.html
```

## Сообщения коммитов

Мы следуем [Conventional Commits](https://www.conventionalcommits.org/):

### Формат

```
<тип>(<область>): <описание>

<тело>

<подвал>
```

### Типы

- **feat**: новая функциональность
- **fix**: исправление ошибки
- **docs**: изменения документации
- **style**: изменения стиля кода (форматирование и т.д.)
- **refactor**: рефакторинг кода
- **test**: добавление или обновление тестов
- **chore**: задачи обслуживания

### Примеры

```bash
# Новая функциональность
git commit -m "feat(mimir): add configurable retention period"

# Исправление ошибки
git commit -m "fix(gateway): correct mTLS certificate validation"

# Документация
git commit -m "docs: update installation guide for Helm"

# Многострочное сообщение
git commit -m "feat(loki): add multi-tenancy support

- Add tenant header configuration
- Implement tenant validation
- Update tests

Closes #123"
```

## Процесс Pull Request

### 1. Создание ветки функциональности

```bash
git checkout -b feature/your-feature-name
# или
git checkout -b fix/bug-description
```

### 2. Внесение изменений

- Напишите код
- Добавьте/обновите тесты
- Обновите документацию
- Запустите все проверки

### 3. Коммит изменений

```bash
git add .
git commit -m "feat: your feature description"
```

### 4. Push ветки

```bash
git push origin feature/your-feature-name
```

### 5. Открытие Pull Request

На GitHub:
1. Нажмите "New Pull Request"
2. Выберите вашу ветку
3. Заполните шаблон PR
4. Запросите ревью

### Шаблон Pull Request

```markdown
## Описание
Краткое описание изменений

## Тип изменения
- [ ] Исправление ошибки
- [ ] Новая функциональность
- [ ] Ломающее изменение
- [ ] Обновление документации

## Тестирование
- [ ] Модульные тесты добавлены/обновлены
- [ ] Интеграционные тесты добавлены/обновлены
- [ ] Ручное тестирование выполнено

## Чеклист
- [ ] Код соответствует стайлгайду
- [ ] Самопроверка выполнена
- [ ] Комментарии добавлены для сложного кода
- [ ] Документация обновлена
- [ ] Новых предупреждений нет
- [ ] Тесты проходят локально
- [ ] Покрытие сохранено/улучшено
```

## Код-ревью

### Для авторов

- Отвечайте на отзывы оперативно
- Не воспринимайте критику лично
- Задавайте вопросы, если что-то неясно
- Вносите изменения по замечаниям
- Запрашивайте повторное ревью когда готово

### Для ревьюеров

- Будьте уважительны и конструктивны
- Объясняйте «почему» за предложениями
- Отмечайте хороший код
- Фокусируйтесь на важных проблемах
- Подтверждайте, когда удовлетворены

## Процесс релиза

### Версионирование

Мы используем [Semantic Versioning](https://semver.org/):

- **MAJOR**: ломающие изменения
- **MINOR**: новая функциональность (обратно совместимая)
- **PATCH**: исправления ошибок

### Шаги релиза

1. **Обновление версии**
   ```bash
   # В pyproject.toml
   version = "0.2.0"
   ```

2. **Обновление Changelog**
   ```markdown
   ## [0.2.0] - 2024-11-26
   ### Added
   - New feature X
   ### Fixed
   - Bug Y
   ```

3. **Создание тега**
   ```bash
   git tag v0.2.0
   git push origin v0.2.0
   ```

4. **GitHub Release**
   - Создайте релиз из тега
   - Добавьте заметки о релизе
   - Приложите бинарные файлы при необходимости

## Документация

### Пользовательская документация

Расположена в `operator/docs/docs/user-guide/`:

```bash
# Редактирование markdown-файлов
vim docs/docs/user-guide/installation.md

# Локальный предпросмотр
cd docs
./scripts/serve-docs.sh
```

### Документация для разработчиков

Расположена в `operator/docs/docs/developer-guide/`:

```bash
# Редактирование markdown-файлов
vim docs/docs/developer-guide/architecture.md

# Сборка документации
cd operator
uv run --group docs mkdocs build --config-file docs/mkdocs.yml
```

### Документация API

Обновляйте docstring'и в коде:

```python
def deploy_platform(self, namespace: str, spec: OculusSpec) -> bool:
    """
    Развернуть платформу Oculus в Kubernetes.
    
    Args:
        namespace: Целевое пространство имён Kubernetes
        spec: OculusSpec с конфигурацией платформы
        
    Returns:
        True если развёртывание успешно, False в противном случае
        
    Raises:
        ValueError: Если валидация spec не прошла
        ApiException: Если вызов Kubernetes API не удался
    """
    pass
```

## Получение помощи

- **GitHub Issues**: [Сообщить об ошибке или запросить функцию](https://github.com/oculus/oculus-operator/issues)
- **Discussions**: [Задать вопросы](https://github.com/oculus/oculus-operator/discussions)
- **Slack**: Присоединяйтесь к нашему каналу сообщества
- **Email**: dev@oculus.io

## Кодекс поведения

### Наше обязательство

Мы обязуемся сделать участие в нашем проекте свободным от притеснений для всех.

### Наши стандарты

**Позитивное поведение:**
- Использование приветливого и инклюзивного языка
- Уважение к различным точкам зрения
- Принятие конструктивной критики
- Фокус на том, что лучше для сообщества

**Неприемлемое поведение:**
- Притеснения или дискриминационные высказывания
- Троллинг или оскорбительные комментарии
- Публичные или приватные притеснения
- Публикация личной информации других

### Применение

Нарушения могут привести к временному или постоянному бану из проекта.

## Лицензия

Участвуя в проекте, вы соглашаетесь, что ваши вклады будут лицензированы под той же лицензией, что и проект (Apache License 2.0 / MIT — см. файл LICENSE).

## Признание

Участники отмечены:
- На странице контрибьюторов GitHub
- В заметках о релизах
- В файле CONTRIBUTORS.md
- В README проекта

Благодарим за участие в Oculus! 🎉

