# Справочник API

Полный справочник Custom Resource Definitions (CRD) Oculus.

## Пользовательские ресурсы

Oculus определяет два пользовательских ресурса:

| Ресурс | API Group | Версия | Описание |
|--------|-----------|--------|----------|
| **OculusPlatform** | `oculus.io` | `v1` | Определяет полное развёртывание платформы наблюдаемости |
| **Tenant** | `oculus.io` | `v1` | Определяет тенанта для мультитенантной изоляции |

## Быстрые ссылки

<div class="grid cards" markdown>

-   :material-eye:{ .lg .middle } __OculusPlatform__

    ---

    Полный справочник конфигурации платформы

    [:octicons-arrow-right-24: Спецификация](oculusplatform.md)

-   :material-account-group:{ .lg .middle } __Tenant__

    ---

    Справочник ресурса тенанта

    [:octicons-arrow-right-24: Спецификация](tenant.md)

</div>

## Формат ресурсов

Все ресурсы Oculus следуют стандартному формату ресурсов Kubernetes:

```yaml
apiVersion: oculus.io/v1
kind: <ResourceKind>
metadata:
  name: resource-name
  namespace: kubernetes-namespace
spec:
  # Спецификация ресурса
status:
  # Статус ресурса (управляется оператором)
```

## Общие паттерны

### Именование полей

Поля CRD используют **camelCase** в YAML манифестах:

| Python (models.py) | YAML (CRD) | Пример |
|--------------------|------------|--------|
| `bucket_name` | `bucketName` | `bucketName: my-bucket` |
| `force_path_style` | `forcePathStyle` | `forcePathStyle: true` |
| `tenant_header` | `tenantHeader` | `tenantHeader: X-Scope-OrgID` |
| `min_replicas` | `minReplicas` | `minReplicas: 3` |

### Конфигурация ресурсов

Все компоненты поддерживают стандартную конфигурацию ресурсов Kubernetes:

```yaml
resources:
  requests:
    cpu: "100m"      # Запрос CPU
    memory: "256Mi"  # Запрос памяти
  limits:
    cpu: "1"         # Лимит CPU (ядра)
    memory: "1Gi"    # Лимит памяти
```

**Единицы измерения:**
- **CPU**: `m` (миллиядра), например `100m`, `500m`, `2` (2 ядра)
- **Memory**: `Mi` (мебибайты), `Gi` (гибибайты), например `256Mi`, `2Gi`

### HPA (Horizontal Pod Autoscaler)

Все масштабируемые компоненты поддерживают конфигурацию HPA:

```yaml
hpa:
  enabled: true
  minReplicas: 2              # Минимальное количество подов
  maxReplicas: 10             # Максимальное количество подов
  targetCpuUtilization: 70    # Целевой % CPU (1-100)
  targetMemoryUtilization: 80 # Целевой % памяти (1-100)
```

### Конфигурация Ingress

Компоненты с пользовательским интерфейсом поддерживают Kubernetes Ingress:

```yaml
ingress:
  enabled: true
  className: nginx            # Ingress class
  host: app.example.com       # Обязательный hostname
  pathPrefix: ""              # Опциональный префикс пути
  pathType: Prefix            # Тип сопоставления пути
  tls:
    enabled: true
    secretName: app-tls       # Имя TLS секрета
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
```

### Структура компонентов

Все компоненты следуют общей структуре:

```yaml
<component>:
  enabled: true        # Включить/отключить компонент
  replicas: 3          # Количество реплик
  version: "1.0.0"     # Версия образа
  resources:           # Запросы/лимиты ресурсов
    requests:
      cpu: "200m"
      memory: "512Mi"
  hpa:                 # Автомасштабирование (опционально)
    enabled: true
    minReplicas: 2
    maxReplicas: 10
```

## Валидация

### Webhook-валидация

Oculus Operator использует admission webhooks для валидации ресурсов перед созданием:

- **Обязательные поля**: Проверка наличия обязательных полей
- **Ограничения значений**: Валидация диапазонов значений (например, replicas 1-10)
- **Валидация формата**: Проверка форматов строк (например, имя namespace)
- **Бизнес-логика**: Валидация зависимостей между полями

### Примеры валидации

```yaml
# ✅ Валидно
spec:
  namespace: my-platform
  storage:
    s3:
      endpoint: s3.amazonaws.com

# ❌ Невалидно - namespace слишком длинный
spec:
  namespace: this-namespace-name-is-way-too-long-and-exceeds-sixty-three-characters-limit

# ❌ Невалидно - отсутствует обязательный endpoint
spec:
  namespace: my-platform
  storage:
    s3: {}

# ❌ Невалидно - replicas вне допустимого диапазона
spec:
  mimir:
    replicas: 15  # Максимум 10
```

## Подресурс Status

Все ресурсы Oculus включают подресурс `status`, управляемый оператором:

```yaml
status:
  phase: Running                    # Текущая фаза
  components:                       # Статус каждого компонента
    mimir: Running
    loki: Running
  message: "All components healthy" # Человекочитаемое сообщение
  observedGeneration: 5             # Последнее обработанное поколение spec
```

### Фазы статуса

| Фаза | Описание |
|------|----------|
| `Pending` | Ресурс создан, развёртывание начинается |
| `Deploying` | Компоненты развёртываются |
| `Running` | Все компоненты работоспособны |
| `Degraded` | Некоторые компоненты неработоспособны |
| `Error` | Ошибка развёртывания или критическая ошибка |

## Версии API

### Текущая: v1

Все ресурсы используют `apiVersion: oculus.io/v1`.

**Стабильность**: Beta — API может измениться в будущих версиях

### Политика устаревания

- Версии API поддерживаются минимум 2 минорных релиза после объявления устаревшими
- Оператор логирует предупреждения об устаревании
- Руководства по миграции предоставляются для критических изменений

## Интеграция с kubectl

### Просмотр ресурсов

```bash
# Список платформ
kubectl get oculusplatforms
kubectl get oculusplatforms -A  # Все namespace'ы

# Список тенантов
kubectl get tenants
kubectl get tenants -A
```

### Описание ресурсов

```bash
# Подробный вид
kubectl describe oculusplatform my-platform

# Вывод YAML
kubectl get oculusplatform my-platform -o yaml

# Вывод JSON
kubectl get oculusplatform my-platform -o json
```

### Наблюдение за ресурсами

```bash
# Отслеживание изменений
kubectl get oculusplatforms --watch

# Отслеживание со статусом
kubectl get oculusplatforms --watch -o wide
```

## Примеры

### Минимальная платформа

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: minimal
spec:
  storage:
    s3:
      endpoint: http://minio.minio.svc:9000
      bucketName: oculus-data
```

### Production-платформа

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: production
spec:
  namespace: observability
  multitenancy:
    enabled: true
    authEnabled: true
  storage:
    s3:
      endpoint: https://s3.amazonaws.com
      region: us-west-2
      components:
        mimir:
          bucket: prod-metrics
        loki:
          bucket: prod-logs
        tempo:
          bucket: prod-traces
  mimir:
    enabled: true
    replicas: 5
    hpa:
      enabled: true
      minReplicas: 5
      maxReplicas: 15
```

### Базовый тенант

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: production
spec:
  tenantId: production
  description: Production environment
  limits:
    ingestionRate: 100000
    maxSeries: 500000
```

## Следующие шаги

- :material-eye: [Справочник OculusPlatform](oculusplatform.md) — Полная документация полей
- :material-account-group: [Справочник Tenant](tenant.md) — Документация полей тенанта
- :material-book: [Руководство пользователя](../user-guide/index.md) — Примеры использования
- :material-school: [Руководство разработчика](../developer-guide/index.md) — Внутреннее устройство оператора
