# Tenant

Полный справочник API для пользовательского ресурса `Tenant`.

## Обзор

Ресурс `Tenant` определяет тенанта для мультитенантной изоляции в Oculus. Тенанты обеспечивают логическое разделение данных и квоты ресурсов для различных команд, окружений или клиентов.

## Определение ресурса

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: tenant-production
  namespace: default
spec:
  tenantId: production
  description: Production environment tenant
  limits:
    ingestionRate: 100000
    maxSeries: 500000
  labels:
    environment: production
  annotations:
    contact: team@example.com
status:
  phase: Active
  createdAt: "2024-11-26T10:00:00Z"
  lastUpdated: "2024-11-26T10:00:00Z"
```

## Поля спецификации

### spec.tenantId

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | **Да** |
| Ограничения | 1-63 символа, буквенно-цифровые + дефисы/подчёркивания |

**Описание**: Уникальный идентификатор тенанта. Этот ID используется в заголовке тенанта (`X-Scope-OrgID`) при отправке данных.

**Правила валидации**:
- Длина: 1-63 символа
- Допустимые символы: `a-z`, `A-Z`, `0-9`, `-`, `_`
- Не может начинаться или заканчиваться специальными символами

**Примеры**:

```yaml
# Корректные tenant ID
tenantId: production
tenantId: team-platform
tenantId: customer_acme
tenantId: env-prod-us-east-1

# Некорректные tenant ID
tenantId: ""                    # Слишком короткий
tenantId: "production@company"  # Недопустимый символ
tenantId: "a" * 64              # Слишком длинный
```

---

### spec.description

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | Нет |
| По умолчанию | `""` |

**Описание**: Человекочитаемое описание назначения тенанта.

**Примеры**:

```yaml
description: Production environment tenant
description: Development team workspace
description: Customer ACME Corp observability data
```

---

### spec.limits

| Свойство | Значение |
|----------|----------|
| Тип | `object` |
| Обязательно | Нет |
| По умолчанию | `{}` |

**Описание**: Лимиты ресурсов для тенанта для контроля использования и затрат.

#### spec.limits.ingestionRate

| Свойство | Значение |
|----------|----------|
| Тип | `integer` |
| Обязательно | Нет |
| Единица измерения | Сэмплы в секунду |

**Описание**: Максимальная скорость приёма метрик (сэмплов в секунду).

**Примеры**:

```yaml
limits:
  ingestionRate: 10000   # 10K сэмплов/сек
  ingestionRate: 100000  # 100K сэмплов/сек
  ingestionRate: 1000000 # 1M сэмплов/сек
```

**Поведение при превышении**:
- Новые данные отклоняются с HTTP 429 (Too Many Requests)
- Существующие данные остаются доступными для запросов
- Оператор логирует нарушение лимита
- Инкрементируется счётчик метрик: `mimir_distributor_samples_discarded_total{reason="rate_limited"}`

#### spec.limits.maxSeries

| Свойство | Значение |
|----------|----------|
| Тип | `integer` |
| Обязательно | Нет |
| Единица измерения | Количество активных серий |

**Описание**: Максимальное количество активных временных серий для тенанта.

**Примеры**:

```yaml
limits:
  maxSeries: 50000    # Маленький тенант
  maxSeries: 500000   # Средний тенант
  maxSeries: 5000000  # Большой тенант
```

**Поведение при превышении**:
- Новые серии отклоняются
- Существующие серии продолжают работать
- Рекомендуется настроить алерт для уведомления операционной команды

---

### spec.labels

| Свойство | Значение |
|----------|----------|
| Тип | `object` (map[string]string) |
| Обязательно | Нет |
| По умолчанию | `{}` |

**Описание**: Метки, применяемые к ресурсу тенанта для организации и выборки.

**Примеры**:

```yaml
labels:
  environment: production
  team: platform
  cost-center: engineering
  priority: critical
```

**Сценарии использования**:
- **Организация**: Группировка тенантов по команде, окружению, клиенту
- **Выборка**: Запрос тенантов через kubectl labels
- **Автоматизация**: Запуск автоматизации на основе меток
- **Отслеживание затрат**: Тегирование для биллинга и аллокации расходов

---

### spec.annotations

| Свойство | Значение |
|----------|----------|
| Тип | `object` (map[string]string) |
| Обязательно | Нет |
| По умолчанию | `{}` |

**Описание**: Аннотации для хранения метаданных о тенанте.

**Примеры**:

```yaml
annotations:
  contact: platform-team@example.com
  slack-channel: "#team-platform"
  pagerduty-service: "PXXXXXX"
  documentation: "https://wiki.company.com/tenants/production"
  created-by: "john.doe@example.com"
```

**Типичные аннотации**:
- Контактная информация
- ID внешних инструментов (PagerDuty, Slack и т.д.)
- Ссылки на документацию
- Метаданные создания
- Пользовательские бизнес-метаданные

---

## Подресурс Status

Подресурс status управляется оператором и отражает текущее состояние тенанта.

### status.phase

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Возможные значения | `Pending`, `Active`, `Error` |

**Описание**: Текущая фаза тенанта.

| Фаза | Описание |
|------|----------|
| `Pending` | Тенант создан, обрабатывается |
| `Active` | Тенант активен и принимает данные |
| `Error` | Произошла ошибка при обработке тенанта |

---

### status.createdAt

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Формат | ISO 8601 timestamp |

**Описание**: Временная метка создания тенанта.

**Пример**: `"2024-11-26T10:00:00Z"`

---

### status.lastUpdated

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Формат | ISO 8601 timestamp |

**Описание**: Временная метка последнего обновления тенанта.

**Пример**: `"2024-11-26T15:30:00Z"`

---

### status.message

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | Нет |

**Описание**: Человекочитаемое сообщение о статусе с дополнительным контекстом.

**Примеры**:
- `"Tenant active and accepting data"`
- `"Tenant created successfully"`
- `"Error: ingestion rate limit exceeded"`

---

### status.observedGeneration

| Свойство | Значение |
|----------|----------|
| Тип | `integer` |
| По умолчанию | `0` |

**Описание**: Поколение спецификации, последний раз обработанное оператором. Используется для определения, были ли обработаны изменения spec.

---

## Полные примеры

### Минимальный тенант

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: simple
  namespace: default
spec:
  tenantId: simple
  description: Simple tenant with no limits
```

### Production-тенант

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: production
  namespace: default
spec:
  tenantId: production
  description: Production environment tenant
  
  limits:
    ingestionRate: 100000   # 100K сэмплов/сек
    maxSeries: 500000       # 500K активных серий
  
  labels:
    environment: production
    team: platform
    priority: critical
    cost-center: engineering
  
  annotations:
    contact: platform-team@example.com
    slack-channel: "#platform-alerts"
    pagerduty-service: "P123456"
    documentation: "https://wiki.company.com/tenants/production"
```

### Тенант для разработки

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: development
  namespace: default
spec:
  tenantId: dev
  description: Development environment tenant
  
  limits:
    ingestionRate: 5000     # 5K сэмплов/сек
    maxSeries: 20000        # 20K активных серий
  
  labels:
    environment: development
    team: platform
    priority: low
```

### Тенант команды

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: team-backend
  namespace: default
spec:
  tenantId: team-backend
  description: Backend team tenant
  
  limits:
    ingestionRate: 25000
    maxSeries: 100000
  
  labels:
    team: backend
    cost-center: engineering
  
  annotations:
    contact: backend-team@example.com
    lead: alice@example.com
```

### Тенант клиента

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: customer-acme
  namespace: default
spec:
  tenantId: customer_acme_corp
  description: Acme Corp customer tenant
  
  limits:
    ingestionRate: 50000
    maxSeries: 200000
  
  labels:
    customer: acme-corp
    plan: enterprise
    region: us-east-1
  
  annotations:
    customer-id: "CUST-12345"
    contract-end: "2025-12-31"
    support-tier: "premium"
```

## Таблица полей

Краткий справочник всех полей:

| Поле | Тип | Обязательно | По умолчанию | Ограничения |
|------|-----|-------------|--------------|-------------|
| `spec.tenantId` | string | Да | - | 1-63 символа, буквенно-цифровые + -_ |
| `spec.description` | string | Нет | `""` | - |
| `spec.limits.ingestionRate` | integer | Нет | - | сэмплов/сек |
| `spec.limits.maxSeries` | integer | Нет | - | количество активных серий |
| `spec.labels` | map[string]string | Нет | `{}` | Kubernetes labels |
| `spec.annotations` | map[string]string | Нет | `{}` | Kubernetes annotations |

## Правила валидации

### Валидация при создании

Оператор валидирует тенанты перед созданием:

```yaml
# ✅ Валидно
spec:
  tenantId: production

# ❌ Невалидно - отсутствует обязательное поле
spec:
  description: "Missing tenant ID"

# ❌ Невалидно - tenant ID слишком длинный
spec:
  tenantId: "this-is-a-very-long-tenant-id-that-exceeds-the-maximum-allowed-length-of-sixty-three-characters"

# ❌ Невалидно - недопустимые символы
spec:
  tenantId: "production@company"
```

### Валидация при обновлении

Tenant ID не может быть изменён после создания:

```bash
# Это не сработает
kubectl patch tenant production -p '{"spec":{"tenantId":"new-id"}}'
# Error: tenantId is immutable
```

## Операции kubectl

### Создание тенанта

```bash
kubectl apply -f tenant.yaml
```

### Просмотр тенантов

```bash
# Все тенанты
kubectl get tenants

# В конкретном namespace
kubectl get tenants -n my-namespace

# Все namespace'ы
kubectl get tenants -A

# С метками
kubectl get tenants -l environment=production
```

### Описание тенанта

```bash
kubectl describe tenant production
```

### Получение YAML тенанта

```bash
kubectl get tenant production -o yaml
```

### Обновление тенанта

```bash
# Интерактивное редактирование
kubectl edit tenant production

# Или применение обновлённого YAML
kubectl apply -f tenant-updated.yaml

# Patch конкретных полей
kubectl patch tenant production --type=merge -p '{
  "spec": {
    "limits": {
      "ingestionRate": 150000
    }
  }
}'
```

### Удаление тенанта

```bash
kubectl delete tenant production
```

!!! warning "Сохранение данных"
    Удаление ресурса тенанта **не** удаляет данные тенанта из хранилища.
    Данные остаются в S3 до очистки через lifecycle policies или ручного удаления.

## Использование тенантов

### Отправка данных с тенантом

Для приёма данных требуется заголовок тенанта:

```bash
# Метрики
curl -X POST http://gateway.oculus.svc/prometheus/api/v1/push \
  -H "X-Scope-OrgID: production" \
  -d @metrics.pb

# Логи
curl -X POST http://gateway.oculus.svc/loki/api/v1/push \
  -H "X-Scope-OrgID: production" \
  -d @logs.json
```

### Запрос данных по тенанту

```bash
# Запрос метрик для тенанта
curl -G http://gateway.oculus.svc/prometheus/api/v1/query \
  -H "X-Scope-OrgID: production" \
  --data-urlencode 'query=up'

# Запрос логов для тенанта
curl -G http://gateway.oculus.svc/loki/api/v1/query \
  -H "X-Scope-OrgID: production" \
  --data-urlencode 'query={job="api"}'
```

## Мониторинг тенантов

### Метрики тенантов

```promql
# Скорость приёма по тенантам
sum by (tenant) (rate(mimir_distributor_samples_in_total[5m]))

# Активные серии по тенантам
sum by (tenant) (mimir_ingester_active_series)

# Использование хранилища по тенантам
sum by (tenant) (mimir_ingester_tsdb_storage_blocks_bytes)
```

### Проверка статуса тенанта

```bash
# Получить статус тенанта
kubectl get tenant production -o jsonpath='{.status.phase}'

# Получить статусы всех тенантов
kubectl get tenants -o custom-columns=NAME:.metadata.name,TENANT-ID:.spec.tenantId,PHASE:.status.phase
```

## Лучшие практики

### Именование

- Используйте описательные tenant ID: `production`, `team-backend`, а не `tenant1`
- Следуйте единой конвенции именования в организации
- Включайте окружение/команду/клиента в ID для ясности

### Лимиты

- Начинайте с консервативных лимитов
- Мониторьте фактическое использование
- Корректируйте лимиты на основе метрик
- Настройте алерты для приближения к лимитам

### Организация

- Используйте метки для группировки (environment, team, customer)
- Используйте аннотации для метаданных (контакты, ссылки, ID)
- Документируйте назначение тенанта в description
- Поддерживайте инвентарь тенантов

## Следующие шаги

- :material-eye: [Справочник OculusPlatform](oculusplatform.md) — API платформы
- :material-account-multiple: [Руководство по мультитенантности](../user-guide/multitenancy.md) — Руководство по использованию
- :material-gate: [Конфигурация Gateway](../user-guide/components/gateway.md) — Маршрутизация и заголовки

