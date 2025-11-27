# Конфигурация

Полное руководство по настройке платформ и компонентов Oculus.

## Обзор

Oculus настраивается через Custom Resource Definition (CRD) `OculusPlatform`. Это руководство охватывает все доступные опции конфигурации с примерами.

## Структура CRD OculusPlatform

CRD `OculusPlatform` имеет следующую структуру верхнего уровня:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: <platform-name>
  namespace: <kubernetes-namespace>
spec:
  namespace: <target-namespace>      # Где будут развернуты компоненты
  storage:                            # Конфигурация хранилища (обязательно)
  multitenancy:                       # Настройки мультитенантности
  mimir:                              # Конфигурация Mimir
  loki:                               # Конфигурация Loki
  tempo:                              # Конфигурация Tempo
  grafana:                            # Конфигурация Grafana
  consul:                             # Конфигурация Consul
  gateway:                            # Конфигурация Gateway
  minio:                              # Конфигурация MinIO (опционально)
```

## Конфигурация хранилища

Конфигурация хранилища **обязательна** и определяет, где хранятся метрики, логи и трейсы.

### S3 хранилище

```yaml
spec:
  storage:
    backend: s3
    s3:
      # S3 endpoint (обязательно)
      endpoint: s3.amazonaws.com
      
      # S3 регион (опционально, по умолчанию: us-east-1)
      region: us-east-1
      
      # Глобальное имя bucket (обязательно, если не используются per-component buckets)
      bucketName: oculus-data
      
      # S3 credentials (обязательно)
      accessKeyId: YOUR_ACCESS_KEY
      secretAccessKey: YOUR_SECRET_KEY
      
      # Принудительная path-style адресация (требуется для MinIO)
      forcePathStyle: false  # Установите true для MinIO
```

### Per-component Buckets

Для лучшей организации используйте отдельные buckets для каждого компонента:

```yaml
spec:
  storage:
    backend: s3
    s3:
      endpoint: s3.amazonaws.com
      region: us-east-1
      accessKeyId: YOUR_ACCESS_KEY
      secretAccessKey: YOUR_SECRET_KEY
      
      # Конфигурация bucket для каждого компонента
      components:
        mimir:
          bucket: oculus-metrics
        loki:
          bucket: oculus-logs
        tempo:
          bucket: oculus-traces
```

!!! tip "Автоматическое создание Bucket"
    При использовании MinIO с `autoCreateBuckets: true`, buckets автоматически
    создаются для всех включенных компонентов.

### MinIO хранилище

Для разработки или on-premise развертываний:

```yaml
spec:
  storage:
    backend: s3
    s3:
      endpoint: minio.oculus.svc.cluster.local:9000
      region: us-east-1
      bucketName: oculus-data
      accessKeyId: minioadmin
      secretAccessKey: minioadmin
      forcePathStyle: true  # Требуется для MinIO
  
  minio:
    enabled: true
    replicas: 1
    autoCreateBuckets: true
    persistence:
      enabled: true
      size: 100Gi
      storageClass: standard
```

## Конфигурация мультитенантности

Включите мультитенантность для изоляции данных между командами или средами:

```yaml
spec:
  multitenancy:
    # Включить мультитенантность (по умолчанию: false)
    enabled: true
    
    # HTTP заголовок для идентификации tenant (по умолчанию: X-Scope-OrgID)
    tenantHeader: X-Scope-OrgID
    
    # Tenant по умолчанию, когда заголовок не предоставлен
    defaultTenant: default
    
    # Включить аутентификацию (требует существования tenant)
    authEnabled: true
```

!!! info "Управление Tenants"
    Tenants управляются отдельно с использованием CRD `Tenant`.
    См. [Руководство по мультитенантности](multitenancy.md) для деталей.

## Конфигурация компонентов

Все компоненты используют общую структуру конфигурации:

### Общие опции компонентов

```yaml
spec:
  <component>:
    # Включить/отключить компонент (по умолчанию: true кроме MinIO)
    enabled: true
    
    # Количество реплик (по умолчанию: зависит от компонента)
    replicas: 3
    
    # Версия компонента/image tag (опционально)
    version: "2.15.0"
    
    # Requests и limits для ресурсов
    resources:
      requests:
        cpu: 200m
        memory: 512Mi
      limits:
        cpu: 1000m
        memory: 2Gi
    
    # Horizontal Pod Autoscaler
    hpa:
      enabled: true
      minReplicas: 2
      maxReplicas: 10
      targetCpuUtilization: 70
      targetMemoryUtilization: 80
```

### Конфигурация Mimir

Grafana Mimir для хранения метрик:

```yaml
spec:
  mimir:
    enabled: true
    replicas: 3
    version: "2.15.0"
    
    resources:
      requests:
        cpu: 500m
        memory: 1Gi
      limits:
        cpu: 2000m
        memory: 4Gi
    
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 10
      targetCpuUtilization: 75
```

!!! tip "Production размер"
    Для высокой нагрузки метрик (>1M series):
    - **Replicas**: 5-10
    - **CPU**: 2-4 ядра на реплику
    - **Memory**: 4-8Gi на реплику

### Конфигурация Loki

Grafana Loki для агрегации логов:

```yaml
spec:
  loki:
    enabled: true
    replicas: 3
    version: "2.9.0"
    
    resources:
      requests:
        cpu: 300m
        memory: 768Mi
      limits:
        cpu: 1500m
        memory: 3Gi
    
    hpa:
      enabled: true
      minReplicas: 2
      maxReplicas: 8
      targetCpuUtilization: 70
```

### Конфигурация Tempo

Grafana Tempo для распределенной трассировки:

```yaml
spec:
  tempo:
    enabled: true
    replicas: 2
    version: "2.3.0"
    
    resources:
      requests:
        cpu: 200m
        memory: 512Mi
      limits:
        cpu: 1000m
        memory: 2Gi
```

### Конфигурация Grafana

Grafana для визуализации:

```yaml
spec:
  grafana:
    enabled: true
    replicas: 2
    version: "10.2.0"
    
    resources:
      requests:
        cpu: 100m
        memory: 256Mi
      limits:
        cpu: 500m
        memory: 1Gi
    
    # Конфигурация Ingress для внешнего доступа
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
```

!!! info "Предварительно настроенные Datasources"
    Grafana автоматически настроена с datasources для Mimir, Loki и Tempo.

### Конфигурация Consul

Consul для координации сервисов:

```yaml
spec:
  consul:
    enabled: true
    replicas: 3  # Рекомендуется для HA
    version: "1.18.0"
    
    resources:
      requests:
        cpu: 100m
        memory: 128Mi
      limits:
        cpu: 500m
        memory: 512Mi
```

!!! warning "Количество реплик Consul"
    Всегда используйте нечетное количество реплик (1, 3, 5) для правильного consensus.

### Конфигурация Gateway

API gateway на базе Traefik:

```yaml
spec:
  gateway:
    enabled: true
    replicas: 2
    version: "v3.0"
    
    resources:
      requests:
        cpu: 100m
        memory: 128Mi
      limits:
        cpu: 500m
        memory: 512Mi
    
    # Конфигурация mTLS
    mtls:
      enabled: true
      clientCertSecret: client-certs
      caCertSecret: ca-certs
    
    # Ingress для внешнего доступа
    ingress:
      enabled: true
      className: nginx
      host: gateway.example.com
      tls:
        enabled: true
        secretName: gateway-tls
```

### Конфигурация MinIO

Опциональное встроенное S3-совместимое хранилище:

```yaml
spec:
  minio:
    enabled: true
    replicas: 1  # Поддерживается 1-5
    version: "RELEASE.2024-01-16T16-07-38Z"
    
    # Автоматически создавать buckets для включенных компонентов
    autoCreateBuckets: true
    
    # Persistent хранилище
    persistence:
      enabled: true
      size: 100Gi
      storageClass: fast-ssd
      accessModes:
        - ReadWriteOnce
    
    resources:
      requests:
        cpu: 200m
        memory: 512Mi
      limits:
        cpu: 1000m
        memory: 2Gi
```

!!! warning "MinIO для Production"
    Встроенный MinIO подходит для разработки и небольших развертываний.
    Для продакшена используйте внешнее S3-совместимое хранилище (AWS S3, Google Cloud Storage и т.д.).

## Примеры полной конфигурации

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
    backend: s3
    s3:
      endpoint: minio.oculus-dev.svc.cluster.local:9000
      region: us-east-1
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

### Production конфигурация с HPA

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: production
  namespace: default
spec:
  namespace: oculus-prod
  
  storage:
    backend: s3
    s3:
      endpoint: s3.amazonaws.com
      region: us-east-1
      accessKeyId: YOUR_ACCESS_KEY
      secretAccessKey: YOUR_SECRET_KEY
      components:
        mimir:
          bucket: prod-metrics
        loki:
          bucket: prod-logs
        tempo:
          bucket: prod-traces
  
  multitenancy:
    enabled: true
    defaultTenant: default
    authEnabled: true
  
  mimir:
    enabled: true
    replicas: 5
    version: "2.15.0"
    resources:
      requests:
        cpu: 1000m
        memory: 2Gi
      limits:
        cpu: 4000m
        memory: 8Gi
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
        cpu: 500m
        memory: 1Gi
      limits:
        cpu: 2000m
        memory: 4Gi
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
        cpu: 500m
        memory: 1Gi
      limits:
        cpu: 2000m
        memory: 4Gi
  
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
  
  consul:
    enabled: true
    replicas: 3
  
  gateway:
    enabled: true
    replicas: 3
    mtls:
      enabled: true
      clientCertSecret: gateway-client-certs
      caCertSecret: gateway-ca
    ingress:
      enabled: true
      className: nginx
      host: gateway.example.com
      tls:
        enabled: true
        secretName: gateway-tls
  
  minio:
    enabled: false  # Используйте внешний S3
```

## Обновление конфигурации

Для обновления существующей платформы:

```bash
# Отредактировать конфигурацию
kubectl edit oculusplatform <platform-name>

# Или применить обновленный YAML файл
kubectl apply -f platform-config.yaml
```

Оператор обнаружит изменения и обновит компоненты соответственно.

!!! warning "Rolling Updates"
    Изменения конфигурации вызывают rolling updates затронутых компонентов.
    Это может вызвать кратковременные перерывы в работе stateful компонентов.

## Лучшие практики конфигурации

### Планирование ресурсов

1. **Начинайте с малого**: Начните с минимальных ресурсов и масштабируйте на основе метрик
2. **Включите HPA**: Используйте Horizontal Pod Autoscaling для динамического масштабирования
3. **Установите лимиты**: Всегда настраивайте resource limits для предотвращения исчерпания ресурсов
4. **Мониторинг**: Используйте дашборды Grafana для мониторинга использования ресурсов

### Высокая доступность

1. **Множественные реплики**: Запускайте минимум 2-3 реплики каждого компонента
2. **Pod anti-affinity**: Распределяйте реплики по нодам (настроено автоматически)
3. **Health checks**: Readiness и liveness probes настроены по умолчанию
4. **Backup**: Убедитесь, что S3 хранилище имеет правильные политики backup и retention

### Безопасность

1. **Используйте secrets**: Храните S3 credentials в Kubernetes secrets
2. **Включите mTLS**: Настройте mutual TLS для gateway
3. **Network policies**: Реализуйте network policies для ограничения трафика
4. **RBAC**: Используйте role-based access control для управления платформой

### Производительность

1. **Раздельное хранилище**: Используйте per-component S3 buckets для лучшей организации
2. **SSD хранилище**: Используйте быстрые storage classes для MinIO persistence
3. **CPU affinity**: Рассмотрите node selectors для критичных к производительности компонентов
4. **Кеширование**: Mimir и Loki включают встроенные слои кеширования

## Следующие шаги

- :material-database: [Руководство по хранилищу](storage.md) - Углубленное изучение конфигурации хранилища
- :material-account-multiple: [Мультитенантность](multitenancy.md) - Настройка изоляции tenants
- :material-chart-line: [Руководства по компонентам](components/index.md) - Конфигурация для специфических компонентов
- :material-help-circle: [Устранение неполадок](troubleshooting.md) - Частые проблемы конфигурации

