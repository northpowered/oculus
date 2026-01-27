# Справочник CLI оператора Oculus

Оператор Oculus предоставляет интерфейс командной строки для запуска оператора и отладки генерации конфигурации.

## Установка

CLI доступен при установке оператора:

```bash
cd operator
uv sync
```

## Обзор команд

```
oculus-operator
├── run                  # Запуск Kubernetes оператора
└── cli                  # CLI инструменты для отладки
    └── config-generator # Генерация конфигураций из CRD
```

## Запуск оператора

### Базовое использование

```bash
python -m oculus_operator.main run
```

### Опции

| Опция | Короткая | По умолчанию | Описание |
|-------|----------|--------------|----------|
| `--metrics-port` | `-m` | 9090 | Порт для сервера метрик Prometheus |
| `--log-level` | `-l` | INFO | Уровень логирования (DEBUG, INFO, WARNING, ERROR) |

### Переменные окружения

Команда `run` также поддерживает конфигурацию через переменные окружения:

| Переменная | Описание |
|------------|----------|
| `METRICS_PORT` | Порт сервера метрик |
| `LOG_LEVEL` | Уровень логирования |
| `KOPF_WEBHOOKS_CERT_FILE` | Путь к TLS сертификату webhook |
| `KOPF_WEBHOOKS_KEY_FILE` | Путь к TLS ключу webhook |
| `KOPF_WEBHOOKS_CA_FILE` | Путь к CA сертификату webhook |
| `KOPF_WEBHOOKS_PORT` | Порт сервера webhook (по умолчанию: 9443) |
| `KOPF_WEBHOOKS_HOST` | Хост сервера webhook (по умолчанию: 0.0.0.0) |

### Примеры

```bash
# Запуск с пользовательским портом метрик
python -m oculus_operator.main run --metrics-port 8080

# Запуск с отладочным логированием
python -m oculus_operator.main run --log-level DEBUG

# Использование переменных окружения
METRICS_PORT=8080 LOG_LEVEL=DEBUG python -m oculus_operator.main run
```

## Генератор конфигурации

Инструмент генератора конфигурации отображает все конфигурации компонентов из файла CRD OculusPlatform. Это полезно для:

- Отладки проблем с конфигурацией
- Валидации спецификаций CRD
- Проверки сгенерированных конфигураций без развертывания

### Базовое использование

```bash
python -m oculus_operator.main cli config-generator <crd-file>
```

### Опции

| Опция | Короткая | По умолчанию | Описание |
|-------|----------|--------------|----------|
| `--output` | `-o` | `./output` | Выходной каталог для сгенерированных конфигураций |
| `--verbose` | `-v` | false | Показать детальный вывод с путями к файлам |
| `--namespace` | `-n` | (из CRD) | Переопределить namespace из CRD |

### Аргументы

| Аргумент | Обязательный | Описание |
|----------|--------------|----------|
| `CRD_FILE` | Да | Путь к YAML файлу OculusPlatform CRD |

### Примеры

```bash
# Генерация конфигураций с каталогом вывода по умолчанию
python -m oculus_operator.main cli config-generator examples/crd/oculus-platform.yaml

# Указание выходного каталога
python -m oculus_operator.main cli config-generator \
  examples/crd/oculus-platform.yaml \
  --output ./debug-configs

# Детальный вывод с отображением всех сгенерированных файлов
python -m oculus_operator.main cli config-generator \
  examples/crd/oculus-platform.yaml \
  -o ./debug-configs \
  --verbose

# Переопределение namespace
python -m oculus_operator.main cli config-generator \
  examples/crd/oculus-platform.yaml \
  --namespace production
```

### Структура вывода

Генератор конфигурации создает структуру каталогов, организованную по компонентам:

```
output/
├── mimir/
│   ├── distributor.yaml      # Конфигурация distributor Mimir
│   ├── ingester.yaml         # Конфигурация ingester Mimir
│   ├── querier.yaml          # Конфигурация querier Mimir
│   ├── query-frontend.yaml   # Конфигурация query-frontend Mimir
│   ├── query-scheduler.yaml  # Конфигурация query-scheduler Mimir
│   ├── store-gateway.yaml    # Конфигурация store-gateway Mimir
│   └── compactor.yaml        # Конфигурация compactor Mimir
├── loki/
│   ├── distributor.yaml      # Конфигурация distributor Loki
│   ├── ingester.yaml         # Конфигурация ingester Loki
│   ├── querier.yaml          # Конфигурация querier Loki
│   ├── query-frontend.yaml   # Конфигурация query-frontend Loki
│   └── compactor.yaml        # Конфигурация compactor Loki
├── tempo/
│   ├── distributor.yaml      # Конфигурация distributor Tempo
│   ├── ingester.yaml         # Конфигурация ingester Tempo
│   ├── querier.yaml          # Конфигурация querier Tempo
│   ├── compactor.yaml        # Конфигурация compactor Tempo
│   └── metrics-generator.yaml # Конфигурация metrics generator Tempo
├── gateway/
│   ├── static.yaml           # Статическая конфигурация Traefik
│   └── dynamic.yaml          # Динамическая конфигурация Traefik
├── grafana/
│   ├── grafana.ini           # Конфигурация сервера Grafana
│   └── datasources.yaml      # Источники данных Grafana
├── consul/
│   └── server.json           # Конфигурация сервера Consul
└── alloy/
    └── config.river          # Конфигурация Grafana Alloy River
```

## Устранение неполадок

### Команда не найдена

Если `python -m oculus_operator.main` не работает:

1. Убедитесь, что вы находитесь в каталоге `operator`
2. Активируйте виртуальное окружение: `source .venv/bin/activate`
3. Установите зависимости: `uv sync`

### Ошибки импорта

Если вы видите ошибки импорта:

```bash
# Переустановить зависимости
cd operator
uv sync --reinstall
```

### Ошибки валидации

Если валидация CRD не проходит:

1. Проверьте сообщение об ошибке для конкретного поля
2. Сравните ваш CRD с примерами CRD в `examples/crd/`
3. Убедитесь, что обязательные поля, такие как `storage.s3.endpoint`, предоставлены

## Команды помощи

Получить справку для любой команды:

```bash
# Основная справка
python -m oculus_operator.main --help

# Справка команды run
python -m oculus_operator.main run --help

# Справка CLI инструментов
python -m oculus_operator.main cli --help

# Справка генератора конфигурации
python -m oculus_operator.main cli config-generator --help
```
