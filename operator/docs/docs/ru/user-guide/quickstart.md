# Быстрый старт

Запустите вашу первую платформу наблюдаемости Oculus за несколько минут.

## Обзор

Это руководство по быстрому старту покажет вам как:

1. Развернуть минимальную платформу Oculus со встроенным MinIO
2. Проверить, что все компоненты запущены
3. Получить доступ к дашборду Grafana
4. Отправить тестовые метрики и логи

!!! tip "Предварительные требования"
    Перед началом убедитесь, что вы [установили Oculus Operator](installation.md).

## Шаг 1: Развернуть платформу

Создайте минимальную конфигурацию платформы используя встроенный MinIO для хранилища:

```yaml title="oculus-quickstart.yaml"
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: quickstart
  namespace: default
spec:
  # Целевой namespace для компонентов платформы
  namespace: oculus-quickstart
  
  # Конфигурация хранилища с использованием MinIO
  storage:
    backend: s3
    s3:
      endpoint: minio.oculus-quickstart.svc.cluster.local:9000
      region: us-east-1
      bucketName: oculus-data
      accessKeyId: minioadmin
      secretAccessKey: minioadmin
      forcePathStyle: true  # Требуется для MinIO
  
  # Включить MinIO для локального хранилища
  minio:
    enabled: true
    replicas: 1
    autoCreateBuckets: true
    persistence:
      enabled: true
      size: 10Gi
  
  # Основные компоненты наблюдаемости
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
  
  # Конфигурация мультитенантности
  multitenancy:
    enabled: true
    defaultTenant: default
```

Примените конфигурацию:

```bash
kubectl apply -f oculus-quickstart.yaml
```

Ожидаемый вывод:
```
oculusplatform.oculus.io/quickstart created
```

## Шаг 2: Мониторинг развертывания

Следите за процессом развертывания платформы:

```bash
# Следите за созданием namespace и запуском pods
kubectl get namespaces -w | grep oculus-quickstart

# Проверьте все pods в namespace платформы
kubectl get pods -n oculus-quickstart
```

Развертывание занимает примерно 2-5 минут. Подождите пока все pods не перейдут в статус `Running`:

```bash
kubectl wait --for=condition=Ready pods --all \
  -n oculus-quickstart \
  --timeout=5m
```

Ожидаемый вывод:
```
NAME                                 READY   STATUS    RESTARTS   AGE
mimir-0                              1/1     Running   0          2m
loki-0                               1/1     Running   0          2m
tempo-0                              1/1     Running   0          2m
grafana-6b7f8d9c5-abc12              1/1     Running   0          2m
consul-0                             1/1     Running   0          2m
minio-0                              1/1     Running   0          3m
gateway-7c8f9d4b-xyz34               1/1     Running   0          2m
```

!!! tip "Проверьте логи оператора"
    Если pods не запускаются, проверьте логи оператора:
    ```bash
    kubectl logs -n oculus-system -l app=oculus-operator --tail=50
    ```

## Шаг 3: Доступ к Grafana

### Port Forward к Grafana

```bash
kubectl port-forward -n oculus-quickstart svc/grafana 3000:3000
```

### Откройте в браузере

Перейдите по адресу [http://localhost:3000](http://localhost:3000)

Данные для входа по умолчанию:
- **Имя пользователя**: `admin`
- **Пароль**: `admin` (вам будет предложено изменить его)

!!! info "Datasources предварительно настроены"
    Grafana автоматически настроена с datasources для:
    
    - **Mimir** (Prometheus) - Метрики
    - **Loki** - Логи
    - **Tempo** - Трейсы

## Шаг 4: Отправить тестовые данные {#step-4-send-test-data}

### Отправить тестовые метрики

Используйте Prometheus remote write endpoint для отправки метрик:

```bash
# Port forward к gateway
kubectl port-forward -n oculus-quickstart svc/gateway 8080:80
```

Отправьте тестовую метрику используя curl:

```bash
cat <<EOF | curl -X POST http://localhost:8080/prometheus/api/v1/push \
  -H "Content-Type: application/x-protobuf" \
  -H "Content-Encoding: snappy" \
  -H "X-Prometheus-Remote-Write-Version: 0.1.0" \
  -H "X-Scope-OrgID: default" \
  --data-binary @-
{
  "timeseries": [
    {
      "labels": [
        {"name": "__name__", "value": "test_metric"},
        {"name": "job", "value": "quickstart"},
        {"name": "instance", "value": "test"}
      ],
      "samples": [
        {"value": 42, "timestamp": $(date +%s)000}
      ]
    }
  ]
}
EOF
```

### Отправить тестовые логи

Используйте Loki API для отправки логов:

```bash
curl -X POST http://localhost:8080/loki/api/v1/push \
  -H "Content-Type: application/json" \
  -H "X-Scope-OrgID: default" \
  -d '{
    "streams": [
      {
        "stream": {
          "job": "quickstart",
          "level": "info"
        },
        "values": [
          ["'$(date +%s)000000000'", "Hello from Oculus quickstart!"]
        ]
      }
    ]
  }'
```

### Проверьте в Grafana

1. **Откройте Grafana** по адресу [http://localhost:3000](http://localhost:3000)
2. **Перейдите в Explore** (иконка компаса в левой панели)
3. **Выберите datasource "Mimir"** из выпадающего списка
4. **Введите запрос**: `test_metric`
5. **Нажмите "Run Query"** - вы должны увидеть вашу тестовую метрику

Для логов:
1. **Выберите datasource "Loki"**
2. **Введите запрос**: `{job="quickstart"}`
3. **Нажмите "Run Query"** - вы должны увидеть ваш тестовый лог

!!! success "Поздравляем!"
    Теперь у вас есть полнофункциональная платформа наблюдаемости!

## Шаг 5: Создать Tenant

Создайте дополнительный tenant для изоляции:

```yaml title="tenant-dev.yaml"
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: development
  namespace: default
spec:
  tenantId: dev
  description: Tenant для среды разработки
  limits:
    ingestionRate: 10000
    maxSeries: 50000
  labels:
    environment: development
```

Примените:

```bash
kubectl apply -f tenant-dev.yaml
```

Теперь вы можете отправлять данные с заголовком `X-Scope-OrgID: dev` для изоляции от default tenant.

## Понимание вашего развертывания

### Архитектура

```mermaid
graph TD
    A[Alloy/Prometheus Agent] -->|Метрики| B[Gateway]
    A -->|Логи| B
    A -->|Трейсы| B
    B -->|Метрики| C[Mimir]
    B -->|Логи| D[Loki]
    B -->|Трейсы| E[Tempo]
    C --> F[MinIO S3 Storage]
    D --> F
    E --> F
    G[Grafana] -->|Запросы| C
    G -->|Запросы| D
    G -->|Запросы| E
    H[Consul] -.Координация.-> C
    H -.Координация.-> D
```

### Обзор компонентов

| Компонент | Назначение | Порт | Endpoint |
|-----------|------------|------|----------|
| **Gateway** | Единая точка входа, маршрутизация, mTLS | 80 | `/prometheus`, `/loki`, `/tempo` |
| **Mimir** | Долгосрочное хранилище метрик | 8080 | Запросы через Gateway |
| **Loki** | Агрегация логов | 3100 | Запросы через Gateway |
| **Tempo** | Распределенная трассировка | 3200 | Запросы через Gateway |
| **Grafana** | Дашборд для визуализации | 3000 | Прямой доступ |
| **Consul** | Координация сервисов | 8500 | Только внутренний |
| **MinIO** | S3-совместимое хранилище | 9000 | Только внутренний |

## Частые следующие шаги

### Настроить Ingress

Для доступа к Grafana извне без port-forward:

```yaml
spec:
  grafana:
    ingress:
      enabled: true
      className: nginx
      host: grafana.example.com
      tls:
        enabled: true
        secretName: grafana-tls
```

### Включить HPA для автомасштабирования

```yaml
spec:
  mimir:
    hpa:
      enabled: true
      minReplicas: 1
      maxReplicas: 5
      targetCpuUtilization: 70
```

### Добавить лимиты ресурсов

```yaml
spec:
  mimir:
    resources:
      requests:
        cpu: 200m
        memory: 512Mi
      limits:
        cpu: 1000m
        memory: 2Gi
```

## Очистка

Когда закончите тестирование, удалите платформу:

```bash
# Удалить платформу (это удалит все компоненты)
kubectl delete oculusplatform quickstart

# Оператор автоматически удалит namespace
```

!!! info "Сохранение данных"
    Данные MinIO сохраняются если вы включили persistence. Для полного удаления:
    ```bash
    kubectl delete pvc -n oculus-quickstart --all
    ```

## Устранение неполадок

### Pods не запускаются

Проверьте статус и события pods:

```bash
kubectl get pods -n oculus-quickstart
kubectl describe pod <pod-name> -n oculus-quickstart
```

### Проблемы с подключением к MinIO

Проверьте доступность MinIO:

```bash
kubectl exec -n oculus-quickstart minio-0 -- mc alias set local \
  http://localhost:9000 minioadmin minioadmin

kubectl exec -n oculus-quickstart minio-0 -- mc ls local
```

### Gateway не выполняет маршрутизацию

Проверьте логи gateway:

```bash
kubectl logs -n oculus-quickstart -l app=gateway --tail=50
```

### Datasources Grafana не работают

Проверьте конфигурацию datasource:

```bash
kubectl exec -n oculus-quickstart deployment/grafana -- \
  grafana-cli admin reset-admin-password admin
```

## Следующие шаги

Теперь, когда у вас есть работающая платформа:

- :material-cog: [Настройка компонентов](configuration.md) - Изучите все опции конфигурации
- :material-database: [Конфигурация хранилища](storage.md) - Используйте внешнее S3 хранилище
- :material-account-multiple: [Мультитенантность](multitenancy.md) - Настройте изоляцию tenants
- :material-chart-line: [Руководства по компонентам](components/index.md) - Углубленное изучение каждого компонента

