# Спецификация CRD

Этот документ содержит детальные технические спецификации Custom Resource Definitions (CRD) Oculus.

## Обзор

Oculus использует Kubernetes Custom Resource Definitions (CRD) для расширения API Kubernetes пользовательскими ресурсами. Это позволяет пользователям декларативно определять и управлять платформами наблюдаемости с помощью kubectl и других инструментов Kubernetes.

**Определённые CRD**:
1. **OculusPlatform** (`oculusplatforms.oculus.io/v1`) — основная конфигурация платформы
2. **Tenant** (`tenants.oculus.io/v1`) — управление тенантами для мультитенантности

---

## API Group и версия

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform  # или Tenant
```

**API Group**: `oculus.io`  
**API Version**: `v1`  
**Стабильность**: Beta (API может измениться в будущих версиях)

---

## OculusPlatform CRD

### Метаданные

```yaml
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: oculusplatforms.oculus.io
spec:
  group: oculus.io
  versions:
    - name: v1
      served: true
      storage: true
```

### Структура схемы

CRD использует схему OpenAPI v3 для валидации:

```yaml
schema:
  openAPIV3Schema:
    type: object
    properties:
      spec:
        type: object
        # Поля спецификации
      status:
        type: object
        # Поля статуса (управляются оператором)
```

---

## Поля Spec

### Поля верхнего уровня

#### spec.namespace

```yaml
namespace:
  type: string
  default: "oculus"
```

**Описание**: Kubernetes namespace для развёртывания компонентов  
**Валидация**: 1-63 символа, формат DNS-1123 label  
**По умолчанию**: `"oculus"`

#### spec.useDynamicGeneration

```yaml
useDynamicGeneration:
  type: boolean
  default: true
```

**Описание**: Включить динамическую генерацию манифестов из CRD  
**По умолчанию**: `true`  
**Если false**: Используются устаревшие статические манифесты

---

### Конфигурация мультитенантности

```yaml
multitenancy:
  type: object
  properties:
    enabled:
      type: boolean
      default: true
    tenantHeader:
      type: string
      default: "X-Scope-OrgID"
    defaultTenant:
      type: string
      default: "default"
    authEnabled:
      type: boolean
      default: true
```

**Поля**:
- `enabled`: Включить поддержку мультитенантности
- `tenantHeader`: Имя HTTP-заголовка для ID тенанта
- `defaultTenant`: Тенант по умолчанию, когда заголовок не указан
- `authEnabled`: Требовать аутентификацию тенанта

---

### Конфигурация хранилища

```yaml
storage:
  type: object
  required:
    - s3
  properties:
    backend:
      type: string
      default: "s3"
    s3:
      type: object
      required:
        - endpoint
      properties:
        endpoint:
          type: string
        region:
          type: string
          default: "us-east-1"
        bucketName:
          type: string
        accessKeyId:
          type: string
        secretAccessKey:
          type: string
        forcePathStyle:
          type: boolean
          default: false
        components:
          type: object
          additionalProperties:
            type: object
```

**Обязательные поля**:
- `s3.endpoint`: URL S3 endpoint (обязательно)

**Опциональные поля**:
- `s3.region`: Регион S3 (по умолчанию: `us-east-1`)
- `s3.bucketName`: Имя бакета по умолчанию
- `s3.accessKeyId`: Ключ доступа
- `s3.secretAccessKey`: Секретный ключ
- `s3.forcePathStyle`: Использовать URL в path-style формате
- `s3.components`: Переопределения бакетов для компонентов

**Валидация**:
- `endpoint` должен быть указан
- `forcePathStyle` обязателен для MinIO

---

### Конфигурация компонентов

Все компоненты (Mimir, Loki, Tempo, Grafana, Consul, Gateway, MinIO) используют общую схему:

```yaml
<component>:
  type: object
  properties:
    enabled:
      type: boolean
      default: true
    replicas:
      type: integer
      minimum: 1
      maximum: 10
      default: 3
    version:
      type: string
      default: "<специфично для компонента>"
    resources:
      type: object
      properties:
        requests:
          type: object
          properties:
            cpu:
              type: string
            memory:
              type: string
        limits:
          type: object
          properties:
            cpu:
              type: string
            memory:
              type: string
    hpa:
      type: object
      properties:
        enabled:
          type: boolean
          default: false
        minReplicas:
          type: integer
          minimum: 1
          default: 1
        maxReplicas:
          type: integer
          minimum: 1
          maximum: 100
          default: 10
        targetCpuUtilization:
          type: integer
          minimum: 1
          maximum: 100
        targetMemoryUtilization:
          type: integer
          minimum: 1
          maximum: 100
```

**Ограничения полей**:
- `replicas`: 1-10 (большинство компонентов), 1-5 (MinIO)
- `hpa.minReplicas`: ≥ 1
- `hpa.maxReplicas`: 1-100
- `hpa.targetCpuUtilization`: 1-100 (проценты)
- `hpa.targetMemoryUtilization`: 1-100 (проценты)

---

### Конфигурация Ingress

Для компонентов Gateway и Grafana:

```yaml
ingress:
  type: object
  properties:
    enabled:
      type: boolean
      default: false  # true для gateway
    className:
      type: string
      default: "nginx"
    host:
      type: string
    pathPrefix:
      type: string
      default: ""
    pathType:
      type: string
      enum: ["Prefix", "Exact", "ImplementationSpecific"]
      default: "Prefix"
    tls:
      type: object
      properties:
        enabled:
          type: boolean
          default: false
        secretName:
          type: string
    annotations:
      type: object
      additionalProperties:
        type: string
    labels:
      type: object
      additionalProperties:
        type: string
```

**Правила валидации**:
- `host` обязателен, когда `enabled: true`
- `pathPrefix` должен начинаться с `/`, если не пустой
- `pathPrefix` не должен заканчиваться на `/`
- `tls.secretName` обязателен, когда `tls.enabled: true`

---

### Специфичная конфигурация Gateway

```yaml
gateway:
  type: object
  properties:
    # Общие поля компонентов...
    mtls:
      type: object
      properties:
        enabled:
          type: boolean
          default: false
        caSecretName:
          type: string
        serverCertSecretName:
          type: string
        clientAuth:
          type: string
          enum: ["NoClientCert", "RequestClientCert", "RequireAnyClientCert", 
                 "VerifyClientCertIfGiven", "RequireAndVerifyClientCert"]
          default: "RequireAndVerifyClientCert"
    routing:
      type: object
      properties:
        enableCompression:
          type: boolean
          default: true
        enableAccessLog:
          type: boolean
          default: true
        enableMetrics:
          type: boolean
          default: true
        rateLimit:
          type: object
        cors:
          type: object
        timeout:
          type: object
    service:
      type: object
    healthCheck:
      type: object
```

---

### Специфичная конфигурация MinIO

```yaml
minio:
  type: object
  properties:
    # Общие поля компонентов...
    autoCreateBuckets:
      type: boolean
      default: true
    persistence:
      type: object
      properties:
        enabled:
          type: boolean
          default: false
        size:
          type: string
          default: "10Gi"
        storageClass:
          type: string
        accessModes:
          type: array
          items:
            type: string
          default: ["ReadWriteOnce"]
```

---

## Подресурс Status

Подресурс status управляется оператором и отражает текущее состояние.

```yaml
status:
  type: object
  properties:
    phase:
      type: string
      enum: ["Pending", "Deploying", "Running", "Degraded", "Error"]
    components:
      type: object
      additionalProperties:
        type: string
    message:
      type: string
    observedGeneration:
      type: integer
```

### Фазы статуса

| Фаза | Описание |
|------|----------|
| `Pending` | Ресурс создан, развёртывание начинается |
| `Deploying` | Компоненты разворачиваются |
| `Running` | Все компоненты исправны |
| `Degraded` | Некоторые компоненты неисправны |
| `Error` | Развёртывание не удалось |

### Поля статуса

- `phase`: Текущая фаза развёртывания
- `components`: Map имён компонентов к их статусам
- `message`: Понятное сообщение о статусе
- `observedGeneration`: Последнее обработанное поколение spec

---

## Tenant CRD

### Схема

```yaml
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: tenants.oculus.io
spec:
  group: oculus.io
  versions:
    - name: v1
      served: true
      storage: true
      schema:
        openAPIV3Schema:
          type: object
          properties:
            spec:
              type: object
              required:
                - tenantId
              properties:
                tenantId:
                  type: string
                  minLength: 1
                  maxLength: 63
                description:
                  type: string
                limits:
                  type: object
                  properties:
                    ingestionRate:
                      type: integer
                    maxSeries:
                      type: integer
                labels:
                  type: object
                  additionalProperties:
                    type: string
                annotations:
                  type: object
                  additionalProperties:
                    type: string
            status:
              type: object
              properties:
                phase:
                  type: string
                createdAt:
                  type: string
                lastUpdated:
                  type: string
                message:
                  type: string
                observedGeneration:
                  type: integer
```

### Правила валидации

**tenantId**:
- Обязательное поле
- 1-63 символа
- Только буквенно-цифровые символы + дефисы + подчёркивания
- Не может начинаться/заканчиваться специальными символами

**Пример валидации**:
```python
def validate_tenant_id(v: str) -> str:
    if not v or len(v) > 63:
        raise ValueError("Tenant ID must be 1-63 characters")
    if not all(c.isalnum() or c in ["-", "_"] for c in v):
        raise ValueError("Invalid characters in tenant ID")
    return v
```

---

## Вебхуки валидации

### Admission Webhooks

Оператор использует фреймворк валидации Kopf для проверки ресурсов перед принятием.

**Точки валидации**:
1. **Наличие полей**: Обязательные поля присутствуют
2. **Проверка типов**: Поля соответствуют ожидаемым типам
3. **Ограничения значений**: Значения в допустимых диапазонах
4. **Кросс-валидация полей**: Связанные поля согласованы
5. **Бизнес-логика**: Пользовательские правила валидации

### Примеры валидации

**Валидация Namespace**:
```python
@field_validator("namespace")
@classmethod
def validate_namespace(cls, v: str) -> str:
    if not v or len(v) > 63:
        raise ValueError("Namespace must be 1-63 characters")
    return v
```

**Валидация Ingress**:
```python
@field_validator("host")
@classmethod
def validate_host_when_enabled(cls, v: Optional[str], info) -> Optional[str]:
    if info.data.get("enabled", False) and not v:
        raise ValueError("host is required when ingress is enabled")
    return v
```

**Валидация PathPrefix**:
```python
@field_validator("path_prefix")
@classmethod
def validate_path_prefix(cls, v: str) -> str:
    if v:
        if not v.startswith("/"):
            raise ValueError('pathPrefix must start with "/"')
        if v.endswith("/"):
            raise ValueError('pathPrefix must not end with "/"')
    return v
```

---

## Соглашение об именовании полей

### YAML (CRD) vs Python (код)

Поля CRD используют **camelCase**, код Python использует **snake_case**:

| YAML (CRD) | Python (код) |
|------------|--------------|
| `tenantId` | `tenant_id` |
| `bucketName` | `bucket_name` |
| `forcePathStyle` | `force_path_style` |
| `minReplicas` | `min_replicas` |
| `targetCpuUtilization` | `target_cpu_utilization` |

**Pydantic выполняет преобразование**:
```python
class Config(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    
    min_replicas: int = Field(alias="minReplicas")
```

---

## Значения по умолчанию

### Значения компонентов по умолчанию

| Компонент | Реплики | Версия |
|-----------|---------|--------|
| Mimir | 3 | 2.15.0 |
| Loki | 3 | 2.9.0 |
| Tempo | 3 | 2.3.0 |
| Grafana | 2 | 10.2.0 |
| Consul | 3 | 1.18.0 |
| Gateway | 3 | 3.0 |
| MinIO | 1 | RELEASE.2024-01-16T16-07-38Z |

### Значения конфигурации по умолчанию

| Поле | По умолчанию |
|------|--------------|
| `namespace` | `"oculus"` |
| `useDynamicGeneration` | `true` |
| `multitenancy.enabled` | `true` |
| `multitenancy.tenantHeader` | `"X-Scope-OrgID"` |
| `multitenancy.defaultTenant` | `"default"` |
| `storage.backend` | `"s3"` |
| `storage.s3.region` | `"us-east-1"` |
| `storage.s3.forcePathStyle` | `false` |
| `hpa.enabled` | `false` |
| `hpa.minReplicas` | `1` |
| `hpa.maxReplicas` | `10` |
| `ingress.enabled` | `false` (Gateway: `true`) |
| `ingress.className` | `"nginx"` |
| `ingress.pathType` | `"Prefix"` |

---

## Расположение файла CRD

**Файл**: `helm/oculus-operator/templates/crd.yaml`

**Установка**:
```bash
kubectl apply -f helm/oculus-operator/templates/crd.yaml
```

**Проверка**:
```bash
# Проверить, что CRD установлены
kubectl get crd oculusplatforms.oculus.io
kubectl get crd tenants.oculus.io

# Описать CRD
kubectl describe crd oculusplatforms.oculus.io
```

---

## Схема OpenAPI

CRD использует схему OpenAPI v3 для валидации. Это обеспечивает:

1. **Валидация kubectl**: Ошибки до попадания в оператор
2. **Документация API**: Автогенерируемая документация
3. **Генерация клиентов**: Генерация типизированных клиентов
4. **Поддержка IDE**: Автодополнение в редакторах

**Структура схемы**:
```yaml
openAPIV3Schema:
  type: object          # Корень всегда object
  properties:           # Свойства верхнего уровня
    spec:               # Спецификация
      type: object
      properties:       # Поля Spec
        ...
    status:             # Статус (только для чтения)
      type: object
      properties:       # Поля Status
        ...
```

---

## Примеры определений CRD

### Минимальный OculusPlatform

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: minimal
spec:
  storage:
    s3:
      endpoint: minio.default.svc:9000
```

### Полный OculusPlatform

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: production
spec:
  namespace: observability
  useDynamicGeneration: true
  
  multitenancy:
    enabled: true
    tenantHeader: X-Scope-OrgID
    defaultTenant: default
    authEnabled: true
  
  storage:
    backend: s3
    s3:
      endpoint: s3.amazonaws.com
      region: us-west-2
      accessKeyId: ${AWS_KEY}
      secretAccessKey: ${AWS_SECRET}
      components:
        mimir:
          bucket: prod-metrics
        loki:
          bucket: prod-logs
  
  mimir:
    enabled: true
    replicas: 5
    version: "2.15.0"
    resources:
      requests:
        cpu: "1"
        memory: "2Gi"
      limits:
        cpu: "4"
        memory: "8Gi"
    hpa:
      enabled: true
      minReplicas: 5
      maxReplicas: 15
      targetCpuUtilization: 70
  
  grafana:
    enabled: true
    replicas: 2
    ingress:
      enabled: true
      className: nginx
      host: grafana.example.com
      tls:
        enabled: true
        secretName: grafana-tls
```

### Пример Tenant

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
  labels:
    environment: production
    team: platform
```

---

## Эволюция схемы

### Стратегия версионирования

**Текущая**: `v1` (beta)  
**Будущая**: `v1` (stable), `v2` (если потребуются ломающие изменения)

**Обратная совместимость**:
- Новые опциональные поля могут быть добавлены в `v1`
- Существующие поля не могут быть удалены в `v1`
- Ломающие изменения требуют новой версии (`v2`)

### Вебхуки конверсии

Для будущей поддержки нескольких версий:

```yaml
conversion:
  strategy: Webhook
  webhook:
    clientConfig:
      service:
        name: oculus-operator-webhook
        namespace: oculus-system
        path: /convert
    conversionReviewVersions: ["v1", "v2"]
```

В настоящее время не реализовано (существует только `v1`).

---

## Лучшие практики

### Проектирование CRD

1. **Используйте значения по умолчанию**: Минимизируйте обязательные поля
2. **Валидируйте рано**: Добавляйте правила валидации в CRD
3. **Используйте enum**: Ограничивайте строковые поля, где возможно
4. **Документируйте поля**: Добавляйте описания в схему
5. **Тестируйте валидацию**: Проверяйте, что валидация работает как ожидается

### Проектирование полей

1. **Единообразное именование**: Используйте camelCase в YAML
2. **Чёткие описания**: Помогайте пользователям понять поля
3. **Разумные умолчания**: Большинству пользователей не нужно менять
4. **Min/max ограничения**: Предотвращают недопустимые значения
5. **Обязательные поля**: Только действительно необходимые поля

### Проектирование статуса

1. **Информативные фазы**: Чёткие переходы состояний
2. **Детализация компонентов**: Статус по каждому компоненту
3. **Понятные сообщения**: Помогают при отладке
4. **observedGeneration**: Отслеживание изменений spec

---

## Тестирование CRD

### Тестирование валидации

```bash
# Тест валидного CRD
kubectl apply --dry-run=server -f valid-platform.yaml

# Тест невалидного CRD (должен завершиться с ошибкой)
kubectl apply --dry-run=server -f invalid-platform.yaml
```

### Валидация полей

```bash
# Отсутствующее обязательное поле
kubectl apply -f - <<EOF
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test
spec:
  # Отсутствует storage.s3.endpoint (обязательно)
  storage:
    s3:
      region: us-east-1
EOF
# Должно завершиться с ошибкой валидации
```

### Тестирование ограничений

```bash
# Replicas вне диапазона
kubectl apply -f - <<EOF
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test
spec:
  mimir:
    replicas: 15  # Максимум 10
EOF
# Должно завершиться с ошибкой ограничения
```

---

## Устранение неполадок

### CRD не установлен

```bash
# Проверить, существует ли CRD
kubectl get crd oculusplatforms.oculus.io

# Если нет, установить его
kubectl apply -f helm/oculus-operator/templates/crd.yaml
```

### Ошибки валидации

```bash
# Получить подробную ошибку
kubectl apply -f platform.yaml -v=9

# Проверить схему CRD
kubectl get crd oculusplatforms.oculus.io -o yaml | less
```

### Статус не обновляется

```bash
# Проверить логи оператора
kubectl logs -n oculus-system deployment/oculus-operator

# Проверить статус ресурса
kubectl get oculusplatform my-platform -o yaml
```

---

## Следующие шаги

- [Структура проекта](project-structure.md) — организация кода
- [Расширение оператора](extending/index.md) — добавление пользовательской функциональности
- [API Reference](../api-reference/index.md) — документация API для пользователей
- [Руководство по тестированию](testing.md) — написание и запуск тестов

