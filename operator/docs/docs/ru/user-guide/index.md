# Руководство пользователя

Добро пожаловать в руководство пользователя Oculus Operator. Этот раздел содержит всё необходимое для установки, настройки и эксплуатации платформы наблюдаемости Oculus.

## Начало работы

Вы новичок в Oculus? Начните здесь:

<div class="grid cards" markdown>

-   :material-download:{ .lg .middle } __Установка__

    ---

    Установите Oculus Operator в ваш Kubernetes кластер

    [:octicons-arrow-right-24: Установить Operator](installation.md)

-   :material-rocket-launch:{ .lg .middle } __Быстрый старт__

    ---

    Разверните вашу первую платформу за несколько минут

    [:octicons-arrow-right-24: Начать](quickstart.md)

-   :material-cog:{ .lg .middle } __Конфигурация__

    ---

    Настройте все аспекты вашей платформы

    [:octicons-arrow-right-24: Настроить](configuration.md)

</div>

## Компоненты платформы

Oculus разворачивает и управляет несколькими компонентами:

<div class="grid cards" markdown>

-   :material-chart-line: __Mimir__

    ---

    Масштабируемое хранилище метрик (совместимое с Prometheus)

    [:octicons-arrow-right-24: Узнать больше](components/mimir.md)

-   :material-text-box: __Loki__

    ---

    Экономичная агрегация логов

    [:octicons-arrow-right-24: Узнать больше](components/loki.md)

-   :material-graphql: __Tempo__

    ---

    Бэкенд распределённой трассировки

    [:octicons-arrow-right-24: Узнать больше](components/tempo.md)

-   :material-chart-areaspline: __Grafana__

    ---

    Визуализация и дашборды

    [:octicons-arrow-right-24: Узнать больше](components/grafana.md)

-   :material-gate: __Gateway__

    ---

    Единая точка входа для данных

    [:octicons-arrow-right-24: Узнать больше](components/gateway.md)

-   :material-database: __MinIO__

    ---

    Опциональное локальное S3 хранилище

    [:octicons-arrow-right-24: Узнать больше](components/minio.md)

</div>

## Основные темы

### Хранилище

Узнайте о настройке объектного хранилища для ваших данных наблюдаемости:

- [Обзор хранилища](storage.md) - Опции конфигурации S3
- [Настройка MinIO](components/minio.md) - Локальное хранилище для разработки
- [Облачные провайдеры](storage.md#supported-storage) - AWS, GCP, Azure

### Мультитенантность

Изолируйте данные между командами, окружениями или клиентами:

- [Руководство по мультитенантности](multitenancy.md) - Включение изоляции тенантов
- [Создание тенантов](multitenancy.md#creating-tenants) - Управление тенантами
- [Лимиты тенантов](multitenancy.md#tenant-limits) - Квоты ресурсов

### Компоненты

Подробное изучение каждого компонента:

- [Обзор компонентов](components/index.md) - Архитектура и поток данных
- [Mimir](components/mimir.md) - Хранение и запросы метрик
- [Loki](components/loki.md) - Агрегация и поиск по логам
- [Tempo](components/tempo.md) - Распределённая трассировка
- [Grafana](components/grafana.md) - Визуализация
- [Gateway](components/gateway.md) - Точка входа и маршрутизация
- [MinIO](components/minio.md) - S3-совместимое хранилище

## Примеры конфигурации

### Минимальная настройка для разработки

Идеально для локального тестирования:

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

### Настройка для production

Конфигурация высокой доступности:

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
      accessKeyId: YOUR_KEY
      secretAccessKey: YOUR_SECRET
      components:
        mimir:
          bucket: prod-metrics
        loki:
          bucket: prod-logs
        tempo:
          bucket: prod-traces
  
  multitenancy:
    enabled: true
    authEnabled: true
  
  mimir:
    enabled: true
    replicas: 5
    hpa:
      enabled: true
      minReplicas: 5
      maxReplicas: 15
      targetCpuUtilization: 70
    resources:
      requests:
        cpu: 1000m
        memory: 2Gi
      limits:
        cpu: 4000m
        memory: 8Gi
  
  loki:
    enabled: true
    replicas: 3
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 10
      targetCpuUtilization: 70
    resources:
      requests:
        cpu: 500m
        memory: 1Gi
      limits:
        cpu: 2000m
        memory: 4Gi
  
  tempo:
    enabled: true
    replicas: 3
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
```

## Общие задачи

### Отправка данных

Как отправлять метрики, логи и трейсы в Oculus:

- **Метрики**: Используйте Prometheus remote write на `/prometheus/api/v1/push`
- **Логи**: Используйте Loki API на `/loki/api/v1/push`
- **Трейсы**: Используйте OTLP на gRPC endpoint gateway

См. [Быстрый старт](quickstart.md#step-4-send-test-data) для примеров.

### Запрос данных

Доступ к вашим данным наблюдаемости:

- **Grafana UI**: Port-forward или настройка ingress
- **Прямой API**: Запросы к компонентам напрямую через gateway
- **CLI инструменты**: Используйте promtool, logcli и т.д.

См. руководства по компонентам для примеров запросов.

### Масштабирование

Масштабируйте вашу платформу по мере роста объёма данных:

- **Вертикальное**: Увеличьте ресурсы на реплику
- **Горизонтальное**: Добавьте больше реплик
- **Автомасштабирование**: Включите HPA для автоматического масштабирования

См. [Руководство по конфигурации](configuration.md) для деталей.

## Устранение неполадок

Есть проблемы? Проверьте руководство по устранению неполадок:

- [Руководство по устранению неполадок](troubleshooting.md) - Частые проблемы и решения
- [Проблемы оператора](troubleshooting.md#operator-issues) - Проблемы оператора
- [Проблемы компонентов](troubleshooting.md#component-issues) - Проблемы Pod'ов
- [Проблемы хранилища](troubleshooting.md#common-issues) - Проблемы S3/MinIO
- [Проблемы запросов](troubleshooting.md#query-issues) - Проблемы производительности

## Лучшие практики

### Production развёртывания

1. **Высокая доступность**: Запускайте несколько реплик всех компонентов
2. **Лимиты ресурсов**: Установите соответствующие лимиты CPU и памяти
3. **Автомасштабирование**: Включите HPA для динамического масштабирования
4. **Мониторинг**: Мониторьте саму платформу
5. **Резервное копирование**: Регулярные бэкапы конфигурации и данных S3

### Безопасность

1. **mTLS**: Включите взаимный TLS для gateway
2. **Secrets**: Используйте Kubernetes secrets или внешние менеджеры секретов
3. **RBAC**: Реализуйте правильный контроль доступа на основе ролей
4. **Network Policies**: Ограничьте сетевой трафик
5. **Аудит**: Включите логирование аудита

### Оптимизация затрат

1. **Политики хранения**: Реализуйте S3 lifecycle policies
2. **Раздельные бакеты**: Лучшее отслеживание затрат
3. **Размер ресурсов**: Правильно подбирайте размер ресурсов компонентов
4. **Классы хранилища**: Используйте подходящие S3 storage classes
5. **Контроль кардинальности**: Мониторьте и контролируйте кардинальность метрик

## Что дальше?

<div class="grid cards" markdown>

-   :material-school:{ .lg .middle } __Изучите архитектуру__

    ---

    Поймите, как работает Oculus

    [:octicons-arrow-right-24: Руководство разработчика](../developer-guide/index.md)

-   :material-api:{ .lg .middle } __Справочник API__

    ---

    Детальные спецификации CRD

    [:octicons-arrow-right-24: API документация](../api-reference/index.md)

-   :material-github:{ .lg .middle } __Внесите вклад__

    ---

    Помогите улучшить Oculus

    [:octicons-arrow-right-24: Участие в разработке](../developer-guide/contributing.md)

</div>

## Ресурсы

- :material-book: [Полная документация](../index.md)
- :material-github: [GitHub репозиторий](https://github.com/oculus/oculus-operator)
- :material-chat: [Поддержка сообщества](https://oculus.io/community)
- :material-file-document: [Примечания к выпускам](https://github.com/oculus/oculus-operator/releases)
