# OculusPlatform

Полный справочник API для пользовательского ресурса `OculusPlatform`.

## Обзор

Ресурс `OculusPlatform` определяет полное развёртывание платформы наблюдаемости, включая Mimir, Loki, Tempo, Grafana и вспомогательные компоненты.

## Определение ресурса

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: my-platform
  namespace: default
spec:
  namespace: oculus
  multitenancy:
    enabled: true
  storage:
    s3:
      endpoint: s3.amazonaws.com
  mimir:
    enabled: true
  loki:
    enabled: true
  tempo:
    enabled: true
  grafana:
    enabled: true
  gateway:
    enabled: true
  consul:
    enabled: true
  minio:
    enabled: false
status:
  phase: Running
  components:
    mimir: Running
    loki: Running
```

---

## Конфигурация верхнего уровня

### spec.namespace

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | Нет |
| По умолчанию | `"oculus"` |
| Ограничения | 1-63 символа, формат DNS-1123 label |

**Описание**: Kubernetes namespace, в котором будут развёрнуты компоненты платформы. Оператор создаст этот namespace, если он не существует.

**Примеры**:

```yaml
spec:
  namespace: observability      # Пользовательский namespace
  namespace: oculus-prod        # Для конкретного окружения
  namespace: team-platform      # Для конкретной команды
```

---

### spec.useDynamicGeneration

| Свойство | Значение |
|----------|----------|
| Тип | `boolean` |
| Обязательно | Нет |
| По умолчанию | `true` |

**Описание**: Включить динамическую генерацию манифестов из спецификации CRD. Когда `true`, оператор генерирует все ресурсы Kubernetes из спецификации. Когда `false`, используются статические манифесты (legacy-режим).

**Пример**:

```yaml
spec:
  useDynamicGeneration: true  # Рекомендуется
```

---

## Конфигурация мультитенантности

### spec.multitenancy

**Тип**: `object`

Конфигурация мультитенантности для изоляции данных.

#### spec.multitenancy.enabled

| Свойство | Значение |
|----------|----------|
| Тип | `boolean` |
| Обязательно | Нет |
| По умолчанию | `true` |

**Описание**: Включить поддержку мультитенантности.

#### spec.multitenancy.tenantHeader

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | Нет |
| По умолчанию | `"X-Scope-OrgID"` |

**Описание**: Имя HTTP-заголовка для идентификации тенанта.

#### spec.multitenancy.defaultTenant

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | Нет |
| По умолчанию | `"default"` |

**Описание**: ID тенанта по умолчанию, когда заголовок не предоставлен.

#### spec.multitenancy.authEnabled

| Свойство | Значение |
|----------|----------|
| Тип | `boolean` |
| Обязательно | Нет |
| По умолчанию | `true` |

**Описание**: Включить аутентификацию тенантов. Когда `true`, gateway проверяет существование тенанта перед приёмом данных.

**Пример**:

```yaml
spec:
  multitenancy:
    enabled: true
    tenantHeader: X-Scope-OrgID
    defaultTenant: default
    authEnabled: true
```

---

## Конфигурация хранилища

### spec.storage

**Тип**: `object`  
**Обязательно**: Да (для production)

Конфигурация хранилища для метрик, логов и трейсов.

#### spec.storage.backend

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | Нет |
| По умолчанию | `"s3"` |
| Опции | `"s3"` |

**Описание**: Тип бэкенда хранилища. В настоящее время поддерживается только S3.

#### spec.storage.s3

**Тип**: `object`  
**Обязательно**: Да

Конфигурация S3-совместимого хранилища.

##### spec.storage.s3.endpoint

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | **Да** |

**Описание**: URL S3 endpoint (без протокола).

**Примеры**:

```yaml
# AWS S3
endpoint: s3.amazonaws.com
endpoint: s3.us-west-2.amazonaws.com

# Google Cloud Storage
endpoint: storage.googleapis.com

# MinIO
endpoint: minio.oculus.svc.cluster.local:9000

# Пользовательский S3
endpoint: s3.example.com
```

##### spec.storage.s3.region

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | Нет |
| По умолчанию | `"us-east-1"` |

**Описание**: Регион S3.

##### spec.storage.s3.bucketName

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | Нет (если используются бакеты по компонентам) |

**Описание**: Имя бакета по умолчанию для всех компонентов. Может быть переопределено для каждого компонента.

##### spec.storage.s3.accessKeyId

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | Нет |

**Описание**: S3 access key ID. Можно не указывать при использовании IAM-ролей (AWS).

##### spec.storage.s3.secretAccessKey

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | Нет |

**Описание**: S3 secret access key. Можно не указывать при использовании IAM-ролей (AWS).

!!! warning "Секреты в CRD"
    Избегайте хранения учётных данных напрямую в CRD. Используйте Kubernetes Secrets или внешние менеджеры секретов.

##### spec.storage.s3.forcePathStyle

| Свойство | Значение |
|----------|----------|
| Тип | `boolean` |
| Обязательно | Нет |
| По умолчанию | `false` |

**Описание**: Использовать path-style адресацию вместо virtual-hosted style. **Обязательно для MinIO**.

**Примеры**:

```yaml
# Virtual-hosted style (AWS S3)
forcePathStyle: false
# Результат: https://bucket.s3.amazonaws.com/object

# Path style (MinIO, некоторые S3-совместимые сервисы)
forcePathStyle: true
# Результат: http://minio:9000/bucket/object
```

##### spec.storage.s3.components

| Свойство | Значение |
|----------|----------|
| Тип | `object` |
| Обязательно | Нет |

**Описание**: Конфигурация бакетов по компонентам. Переопределяет глобальный `bucketName`.

**Структура**:

```yaml
components:
  mimir:
    bucket: string
    endpoint: string  # Опциональное переопределение
    region: string    # Опциональное переопределение
    forcePathStyle: boolean  # Опциональное переопределение
  loki:
    bucket: string
  tempo:
    bucket: string
```

**Пример**:

```yaml
spec:
  storage:
    s3:
      endpoint: s3.amazonaws.com
      region: us-west-2
      accessKeyId: AKIAIOSFODNN7EXAMPLE
      secretAccessKey: wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLE
      components:
        mimir:
          bucket: prod-metrics
        loki:
          bucket: prod-logs
          region: us-east-1  # Другой регион
        tempo:
          bucket: prod-traces
```

---

## Конфигурация компонентов

Все компоненты (mimir, loki, tempo, grafana, consul) имеют общие поля конфигурации:

### Общие поля компонентов

#### enabled

| Свойство | Значение |
|----------|----------|
| Тип | `boolean` |
| Обязательно | Нет |
| По умолчанию | `true` (кроме MinIO: `false`) |

**Описание**: Включить или отключить компонент.

#### replicas

| Свойство | Значение |
|----------|----------|
| Тип | `integer` |
| Обязательно | Нет |
| По умолчанию | Зависит от компонента |
| Ограничения | 1-10 |

**Значения по умолчанию для компонентов**:
- Mimir: `3`
- Loki: `3`
- Tempo: `3`
- Grafana: `2`
- Consul: `3`
- Gateway: `3`
- MinIO: `1`

#### version

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | Нет |
| По умолчанию | Зависит от компонента |

**Описание**: Версия/тег образа компонента.

**Значения по умолчанию**:
- Mimir: `"2.15.0"`
- Loki: `"2.9.0"`
- Tempo: `"2.3.0"`
- Grafana: `"10.2.0"`
- Consul: `"1.18.0"`
- Gateway: `"3.0"`
- MinIO: `"RELEASE.2024-01-16T16-07-38Z"`

#### resources

**Тип**: `object`

Запросы и лимиты ресурсов.

**Структура**:

```yaml
resources:
  requests:
    cpu: string     # например, "100m", "1", "2"
    memory: string  # например, "256Mi", "1Gi"
  limits:
    cpu: string
    memory: string
```

**Пример**:

```yaml
spec:
  mimir:
    resources:
      requests:
        cpu: "500m"
        memory: "1Gi"
      limits:
        cpu: "2"
        memory: "4Gi"
```

#### hpa

**Тип**: `object`

Конфигурация Horizontal Pod Autoscaler.

**Структура**:

```yaml
hpa:
  enabled: boolean             # По умолчанию: false
  minReplicas: integer         # По умолчанию: 1, мин: 1
  maxReplicas: integer         # По умолчанию: 10, мин: 1, макс: 100
  targetCpuUtilization: integer    # 1-100, опционально
  targetMemoryUtilization: integer # 1-100, опционально
```

**Пример**:

```yaml
spec:
  mimir:
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 15
      targetCpuUtilization: 70
      targetMemoryUtilization: 80
```

---

## Конфигурация Mimir

### spec.mimir

**Тип**: `ComponentConfig`

Конфигурация хранилища метрик Grafana Mimir.

**Пример**:

```yaml
spec:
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
```

**См.**: [Руководство по компоненту Mimir](../user-guide/components/mimir.md)

---

## Конфигурация Loki

### spec.loki

**Тип**: `ComponentConfig`

Конфигурация хранилища логов Grafana Loki. Структура аналогична `spec.mimir`.

**Пример**:

```yaml
spec:
  loki:
    enabled: true
    replicas: 3
    version: "2.9.0"
    resources:
      requests:
        cpu: "500m"
        memory: "1Gi"
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 10
```

**См.**: [Руководство по компоненту Loki](../user-guide/components/loki.md)

---

## Конфигурация Tempo

### spec.tempo

**Тип**: `ComponentConfig`

Конфигурация хранилища трейсов Grafana Tempo. Структура аналогична `spec.mimir`.

**Пример**:

```yaml
spec:
  tempo:
    enabled: true
    replicas: 3
    version: "2.3.0"
    resources:
      requests:
        cpu: "500m"
        memory: "1Gi"
```

**См.**: [Руководство по компоненту Tempo](../user-guide/components/tempo.md)

---

## Конфигурация Grafana

### spec.grafana

**Тип**: `GrafanaConfig` (расширяет `ComponentConfig`)

Конфигурация визуализации и дашбордов Grafana.

**Дополнительные поля**:

#### spec.grafana.plugins

**Тип**: `[]GrafanaPluginConfig` (опционально)

Список плагинов Grafana для установки через отдельные initContainer. Каждый плагин получает собственный том и initContainer для изоляции.

**Структура**:

```yaml
plugins:
  - name: string          # Имя плагина (обязательно, используется для именования томов/контейнеров)
    image: string         # Образ контейнера с плагином (обязательно)
    pluginPath: string    # Путь в контейнере где находится плагин (по умолчанию: "/plugins")
```

**Пример**:

```yaml
spec:
  grafana:
    enabled: true
    plugins:
      - name: oculus-metrics-datasource
        image: "ghcr.io/oculus/oculus-metrics-plugin:1.0.0"
      - name: oculus-logs-datasource
        image: "ghcr.io/oculus/oculus-logs-plugin:1.0.0"
```

Каждый образ плагина должен содержать собранный плагин по указанному `pluginPath` (по умолчанию: `/plugins/`). Оператор создаёт:

- Отдельный EmptyDir том для каждого плагина (`plugin-{name}`)
- Отдельный initContainer для каждого плагина (`install-plugin-{name}`)
- Монтирование томов в `/var/lib/grafana/plugins/{name}`

#### spec.grafana.ingress

**Тип**: `IngressConfig`

Конфигурация Ingress для внешнего доступа к Grafana.

**Структура**:

```yaml
ingress:
  enabled: boolean          # По умолчанию: false
  className: string         # По умолчанию: "nginx"
  host: string             # Обязательно при enabled
  pathPrefix: string       # По умолчанию: ""
  pathType: string         # По умолчанию: "Prefix"
  tls:
    enabled: boolean       # По умолчанию: true
    secretName: string     # Имя TLS-секрета
  annotations:
    key: value
  labels:
    key: value
```

**Пример**:

```yaml
spec:
  grafana:
    enabled: true
    replicas: 2
    version: "10.2.0"
    ingress:
      enabled: true
      className: nginx
      host: grafana.example.com
      pathPrefix: ""
      pathType: Prefix
      tls:
        enabled: true
        secretName: grafana-tls
      annotations:
        cert-manager.io/cluster-issuer: letsencrypt-prod
        nginx.ingress.kubernetes.io/force-ssl-redirect: "true"
```

**Валидация**:
- `host` **обязателен** когда `ingress.enabled` равен `true`
- `pathPrefix` должен начинаться с `/` если указан
- `pathPrefix` не должен заканчиваться на `/`
- `pathType` должен быть одним из: `Prefix`, `Exact`, `ImplementationSpecific`

**См.**: [Руководство по компоненту Grafana](../user-guide/components/grafana.md)

---

## Конфигурация Gateway

### spec.gateway

**Тип**: `GatewayConfig` (расширяет `ComponentConfig`)

Конфигурация API Gateway (на базе Traefik).

#### spec.gateway.mtls

**Тип**: `object`

Конфигурация Mutual TLS.

**Структура**:

```yaml
mtls:
  enabled: boolean                  # По умолчанию: false
  caSecretName: string             # Секрет с CA-сертификатом
  serverCertSecretName: string     # Секрет с сертификатом сервера
  clientAuth: string               # По умолчанию: "RequireAndVerifyClientCert"
```

**Опции clientAuth**:
- `NoClientCert` — Клиентский сертификат не требуется
- `RequestClientCert` — Запрашивать, но не требовать
- `RequireAnyClientCert` — Требовать любой клиентский сертификат
- `VerifyClientCertIfGiven` — Проверять, если предоставлен
- `RequireAndVerifyClientCert` — Требовать и проверять (по умолчанию, наиболее безопасно)

**Пример**:

```yaml
spec:
  gateway:
    enabled: true
    replicas: 3
    mtls:
      enabled: true
      caSecretName: gateway-ca
      serverCertSecretName: gateway-server-cert
      clientAuth: RequireAndVerifyClientCert
```

#### spec.gateway.routing

**Тип**: `object`

Конфигурация маршрутизации.

**Структура**:

```yaml
routing:
  enableCompression: boolean    # По умолчанию: true
  enableAccessLog: boolean      # По умолчанию: true
  enableMetrics: boolean        # По умолчанию: true
  rateLimit:
    enabled: boolean
    average: integer           # Запросов в секунду
    burst: integer            # Ёмкость всплеска
    period: string            # По умолчанию: "1s"
  cors:
    enabled: boolean
    allowOrigins: [string]
    allowMethods: [string]    # По умолчанию: ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    allowHeaders: [string]
  timeout:
    read: string              # По умолчанию: "60s"
    write: string             # По умолчанию: "60s"
    idle: string              # По умолчанию: "180s"
```

**Пример**:

```yaml
spec:
  gateway:
    routing:
      enableCompression: true
      enableAccessLog: true
      enableMetrics: true
      rateLimit:
        enabled: true
        average: 1000
        burst: 2000
      cors:
        enabled: true
        allowOrigins:
          - "https://grafana.example.com"
        allowMethods:
          - GET
          - POST
      timeout:
        read: "120s"
        write: "120s"
        idle: "300s"
```

#### spec.gateway.service

**Тип**: `object`

Конфигурация Service для gateway.

**Структура**:

```yaml
service:
  type: string                      # По умолчанию: "LoadBalancer"
  annotations: map[string]string
  loadBalancerIP: string
  externalTrafficPolicy: string     # По умолчанию: "Cluster"
```

**Пример**:

```yaml
spec:
  gateway:
    service:
      type: LoadBalancer
      loadBalancerIP: 10.0.0.100
      externalTrafficPolicy: Local
      annotations:
        service.beta.kubernetes.io/aws-load-balancer-type: nlb
```

#### spec.gateway.healthCheck

**Тип**: `object`

Конфигурация проверки работоспособности бэкенда.

**Структура**:

```yaml
healthCheck:
  enabled: boolean     # По умолчанию: true
  path: string        # По умолчанию: "/ready"
  interval: string    # По умолчанию: "10s"
  timeout: string     # По умолчанию: "3s"
```

#### spec.gateway.ingress

**Тип**: `GatewayIngressConfig` (расширяет `IngressConfig`)

Конфигурация Ingress для gateway. Структура аналогична `spec.grafana.ingress`, но с `enabled: true` по умолчанию.

**Пример**:

```yaml
spec:
  gateway:
    ingress:
      enabled: true     # По умолчанию true для gateway
      className: nginx
      host: gateway.example.com
      tls:
        enabled: true
        secretName: gateway-tls
```

**См.**: [Руководство по компоненту Gateway](../user-guide/components/gateway.md)

---

## Конфигурация Consul

### spec.consul

**Тип**: `ComponentConfig`

Конфигурация Consul для service discovery и координации.

**Пример**:

```yaml
spec:
  consul:
    enabled: true
    replicas: 3  # Используйте нечётные числа (1, 3, 5)
    version: "1.18.0"
    resources:
      requests:
        cpu: "100m"
        memory: "128Mi"
```

!!! tip "Количество реплик"
    Всегда используйте нечётное количество реплик (1, 3, 5) для правильного консенсуса.

---

## Конфигурация MinIO

### spec.minio

**Тип**: `MinIOConfig` (расширяет `ComponentConfig`)

Конфигурация S3-совместимого хранилища MinIO (опционально).

#### spec.minio.autoCreateBuckets

| Свойство | Значение |
|----------|----------|
| Тип | `boolean` |
| Обязательно | Нет |
| По умолчанию | `true` |

**Описание**: Автоматически создавать S3-бакеты для включённых компонентов.

#### spec.minio.persistence

**Тип**: `object`

Конфигурация персистентного хранилища для MinIO.

**Структура**:

```yaml
persistence:
  enabled: boolean           # По умолчанию: false
  size: string              # По умолчанию: "10Gi"
  storageClass: string      # Опционально, использует default кластера
  accessModes: [string]     # По умолчанию: ["ReadWriteOnce"]
```

**Пример**:

```yaml
spec:
  minio:
    enabled: true
    replicas: 1
    version: "RELEASE.2024-01-16T16-07-38Z"
    autoCreateBuckets: true
    persistence:
      enabled: true
      size: 100Gi
      storageClass: fast-ssd
      accessModes:
        - ReadWriteOnce
    resources:
      requests:
        cpu: "500m"
        memory: "1Gi"
```

!!! note "Реплики MinIO"
    MinIO поддерживает 1-5 реплик. Для распределённого режима используйте минимум 4 реплики.

**См.**: [Руководство по компоненту MinIO](../user-guide/components/minio.md)

---

## Подресурс Status

Подресурс `status` управляется оператором.

### status.phase

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Возможные значения | См. таблицу ниже |

**Фазы**:

| Фаза | Описание |
|------|----------|
| `Pending` | Ресурс создан, развёртывание начинается |
| `Deploying` | Компоненты развёртываются |
| `Running` | Все компоненты работоспособны |
| `Degraded` | Некоторые компоненты неработоспособны |
| `Error` | Ошибка развёртывания или критическая ошибка |

### status.components

| Свойство | Значение |
|----------|----------|
| Тип | `map[string]string` |

**Описание**: Словарь имён компонентов и их статусов.

**Пример**:

```yaml
status:
  components:
    mimir: Running
    loki: Running
    tempo: Running
    grafana: Running
    gateway: Running
    consul: Running
```

### status.message

| Свойство | Значение |
|----------|----------|
| Тип | `string` |

**Описание**: Человекочитаемое сообщение о статусе.

**Примеры**:
- `"All components deployed successfully"`
- `"Waiting for Mimir to become ready"`
- `"Error: Failed to create MinIO bucket"`

### status.observedGeneration

| Свойство | Значение |
|----------|----------|
| Тип | `integer` |
| По умолчанию | `0` |

**Описание**: Последнее обработанное поколение спецификации. Используется для отслеживания обработки последних изменений spec.

---

## Полные примеры

### Минимальная конфигурация для разработки

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: dev
  namespace: default
spec:
  namespace: oculus-dev
  
  storage:
    s3:
      endpoint: minio.oculus-dev.svc.cluster.local:9000
      bucketName: oculus-dev
      accessKeyId: minioadmin
      secretAccessKey: minioadmin
      forcePathStyle: true
  
  minio:
    enabled: true
    autoCreateBuckets: true
  
  mimir:
    enabled: true
    replicas: 1
  
  loki:
    enabled: true
    replicas: 1
  
  tempo:
    enabled: true
    replicas: 1
  
  grafana:
    enabled: true
    replicas: 1
  
  consul:
    enabled: true
    replicas: 1
```

### Production с HPA

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: production
  namespace: default
spec:
  namespace: oculus-prod
  
  multitenancy:
    enabled: true
    authEnabled: true
  
  storage:
    s3:
      endpoint: s3.amazonaws.com
      region: us-west-2
      accessKeyId: ${AWS_ACCESS_KEY_ID}
      secretAccessKey: ${AWS_SECRET_ACCESS_KEY}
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
      targetMemoryUtilization: 80
  
  loki:
    enabled: true
    replicas: 3
    version: "2.9.0"
    resources:
      requests:
        cpu: "500m"
        memory: "1Gi"
      limits:
        cpu: "2"
        memory: "4Gi"
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 10
      targetCpuUtilization: 70
  
  tempo:
    enabled: true
    replicas: 3
    version: "2.3.0"
    resources:
      requests:
        cpu: "500m"
        memory: "1Gi"
      limits:
        cpu: "2"
        memory: "4Gi"
  
  grafana:
    enabled: true
    replicas: 2
    version: "10.2.0"
    ingress:
      enabled: true
      className: nginx
      host: grafana.example.com
      tls:
        enabled: true
        secretName: grafana-tls
      annotations:
        cert-manager.io/cluster-issuer: letsencrypt-prod
  
  consul:
    enabled: true
    replicas: 3
  
  gateway:
    enabled: true
    replicas: 3
    version: "3.0"
    mtls:
      enabled: true
      caSecretName: gateway-ca
      serverCertSecretName: gateway-server-cert
    ingress:
      enabled: true
      className: nginx
      host: gateway.example.com
      tls:
        enabled: true
        secretName: gateway-tls
    routing:
      enableCompression: true
      enableAccessLog: true
      rateLimit:
        enabled: true
        average: 1000
        burst: 2000
  
  minio:
    enabled: false  # Используется AWS S3
```

### Мультирегиональная конфигурация с отдельными бакетами

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: multi-region
spec:
  namespace: oculus
  
  storage:
    s3:
      endpoint: s3.amazonaws.com
      region: us-east-1
      accessKeyId: ${AWS_ACCESS_KEY}
      secretAccessKey: ${AWS_SECRET_KEY}
      components:
        mimir:
          bucket: metrics-us-east-1
          region: us-east-1
        loki:
          bucket: logs-eu-west-1
          region: eu-west-1
          endpoint: s3.eu-west-1.amazonaws.com
        tempo:
          bucket: traces-ap-southeast-1
          region: ap-southeast-1
          endpoint: s3.ap-southeast-1.amazonaws.com
  
  # Компоненты используют свои соответствующие бакеты
  mimir:
    enabled: true
  loki:
    enabled: true
  tempo:
    enabled: true
```

---

## Сводка полей

### Поля верхнего уровня

| Поле | Тип | Обязательно | По умолчанию |
|------|-----|-------------|--------------|
| `spec.namespace` | string | Нет | `"oculus"` |
| `spec.useDynamicGeneration` | boolean | Нет | `true` |

### Поля хранилища

| Поле | Тип | Обязательно | По умолчанию |
|------|-----|-------------|--------------|
| `spec.storage.backend` | string | Нет | `"s3"` |
| `spec.storage.s3.endpoint` | string | **Да** | - |
| `spec.storage.s3.region` | string | Нет | `"us-east-1"` |
| `spec.storage.s3.bucketName` | string | Нет | - |
| `spec.storage.s3.accessKeyId` | string | Нет | - |
| `spec.storage.s3.secretAccessKey` | string | Нет | - |
| `spec.storage.s3.forcePathStyle` | boolean | Нет | `false` |

### Поля компонентов (применимо ко всем)

| Поле | Тип | Обязательно | По умолчанию |
|------|-----|-------------|--------------|
| `spec.<component>.enabled` | boolean | Нет | `true` (MinIO: `false`) |
| `spec.<component>.replicas` | integer | Нет | Зависит от компонента |
| `spec.<component>.version` | string | Нет | Зависит от компонента |
| `spec.<component>.resources.requests.cpu` | string | Нет | - |
| `spec.<component>.resources.requests.memory` | string | Нет | - |
| `spec.<component>.resources.limits.cpu` | string | Нет | - |
| `spec.<component>.resources.limits.memory` | string | Нет | - |
| `spec.<component>.hpa.enabled` | boolean | Нет | `false` |
| `spec.<component>.hpa.minReplicas` | integer | Нет | `1` |
| `spec.<component>.hpa.maxReplicas` | integer | Нет | `10` |
| `spec.<component>.hpa.targetCpuUtilization` | integer | Нет | - |
| `spec.<component>.hpa.targetMemoryUtilization` | integer | Нет | - |

---

## Правила валидации

### Обязательные поля

- `spec.storage.s3.endpoint` — должен быть указан

### Минимум один компонент

Минимум один компонент наблюдаемости должен быть включён:
- `mimir.enabled` ИЛИ
- `loki.enabled` ИЛИ
- `tempo.enabled` ИЛИ
- `grafana.enabled`

### Ограничения namespace

- Длина: 1-63 символа
- Формат: DNS-1123 label (строчные буквы, цифры и дефисы)

### Ограничения реплик

- Диапазон: 1-10 для большинства компонентов
- Диапазон: 1-5 для MinIO
- Consul: используйте нечётные числа (1, 3, 5) для правильного консенсуса

### Валидация Ingress

- `host` **обязателен** когда `ingress.enabled` равен `true`
- `pathPrefix` должен начинаться с `/` если не пустой
- `pathPrefix` не должен заканчиваться на `/`

---

## Следующие шаги

- :material-account-group: [Справочник Tenant](tenant.md) — API CRD тенанта
- :material-book: [Руководство пользователя](../user-guide/index.md) — Примеры использования
- :material-cog: [Руководство по конфигурации](../user-guide/configuration.md) — Примеры конфигурации
- :material-school: [Руководство разработчика](../developer-guide/index.md) — Внутреннее устройство оператора

