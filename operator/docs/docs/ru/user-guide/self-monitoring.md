# Самомониторинг с помощью Grafana Alloy

## Обзор

Oculus включает встроенные возможности самомониторинга с использованием [Grafana Alloy](https://grafana.com/docs/alloy/latest/), коллектора телеметрии нового поколения. Эта функция автоматически собирает метрики и логи со всех компонентов Oculus и делает их доступными через тот же стек наблюдаемости.

### Что такое самомониторинг?

Самомониторинг — это практика наблюдения за самой платформой наблюдаемости. Мониторинг компонентов Oculus (Mimir, Loki, Tempo, Grafana, Gateway) позволяет:

- **Отслеживать здоровье платформы:** Мониторить использование ресурсов, частоту запросов, частоту ошибок
- **Обнаруживать проблемы заранее:** Выявлять проблемы до того, как они повлияют на конечных пользователей
- **Оптимизировать производительность:** Понимать узкие места и потребление ресурсов
- **Обеспечить эксплуатацию:** Обеспечить видимость поведения платформы

### Как это работает

Когда самомониторинг включен, оператор Oculus разворачивает агента Grafana Alloy в том же namespace, что и компоненты Oculus. Этот агент:

1. **Обнаруживает** все компоненты Oculus используя service discovery Kubernetes
2. **Собирает** метрики Prometheus с каждого компонента
3. **Собирает** логи со всех pod'ов Oculus
4. **Пересылает** как метрики, так и логи через Oculus Gateway
5. **Сохраняет** данные в Mimir (метрики) и Loki (логи) с настраиваемым tenant ID

### Ключевые возможности

- **Ограничено namespace:** Мониторит только компоненты в namespace Oculus (без прав на уровне кластера)
- **Изоляция тенантов:** Данные самомониторинга используют отдельный tenant ID
- **Настраиваемый:** Контроль того, что собирается (метрики, логи или оба)
- **Легковесный:** Минимальный объем ресурсов (100m CPU, 256Mi память по умолчанию)
- **Автоматический:** Не требуется ручная настройка

## Конфигурация

### Базовая конфигурация

Самомониторинг **включен по умолчанию** с разумными настройками:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: my-platform
spec:
  namespace: oculus
  selfMonitoring:
    enabled: true
```

### Полные опции конфигурации

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: my-platform
spec:
  namespace: oculus
  selfMonitoring:
    # Включить или отключить самомониторинг
    enabled: true
    
    # Версия Grafana Alloy
    version: "1.4.0"
    
    # Количество реплик агента Alloy (1-3)
    replicas: 1
    
    # Tenant ID для данных самомониторинга
    # Используйте отличный от данных приложения
    tenant: "default"
    
    # Уровень логирования агента: debug, info, warn, error
    logLevel: "info"
    
    # Как часто собирать метрики
    scrapeInterval: "30s"
    
    # Сбор метрик
    metrics:
      enabled: true
    
    # Сбор логов
    logs:
      enabled: true
    
    # Лимиты ресурсов для агента Alloy
    resources:
      requests:
        cpu: "100m"
        memory: "256Mi"
      limits:
        cpu: "500m"
        memory: "512Mi"
```

## Просмотр данных в Grafana

### Доступ к данным самомониторинга

1. **Откройте Grafana** - Получите доступ к вашему экземпляру Grafana через Oculus Gateway

2. **Выберите тенант** - Используйте выпадающий список тенантов для выбора вашего тенанта самомониторинга (по умолчанию: `default`)

3. **Исследуйте метрики** - Перейдите в Explore и выберите Mimir в качестве источника данных

4. **Исследуйте логи** - Перейдите в Explore и выберите Loki в качестве источника данных

### Примеры запросов метрик

**Запрос частоты запросов Mimir:**
```promql
rate(cortex_request_duration_seconds_count{job="oculus-mimir"}[5m])
```

**Запрос кодов ответа Gateway:**
```promql
sum by (code) (rate(traefik_service_requests_total{job="oculus-gateway"}[5m]))
```

**Запрос скорости поступления в Loki:**
```promql
rate(loki_distributor_bytes_received_total{job="oculus-loki"}[5m])
```

### Примеры запросов логов

**Просмотр логов Mimir:**
```logql
{job="oculus-mimir"}
```

**Фильтрация по уровню лога:**
```logql
{job="oculus-loki"} |= "level=error"
```

**Поиск конкретных ошибок:**
```logql
{component="distributor"} |~ "error|failed"
```

## Устранение неполадок

### Не появляются метрики

**Симптомы:** В Grafana не видны метрики для компонентов Oculus

**Возможные причины:**
1. Gateway не запущен
2. Mimir не включен
3. В Grafana выбран неправильный тенант
4. Агент Alloy не запущен

**Шаги диагностики:**

```bash
# Проверить, запущен ли Alloy
kubectl get pods -n <namespace> -l app.kubernetes.io/name=self-monitoring

# Проверить логи Alloy
kubectl logs -n <namespace> -l app.kubernetes.io/name=self-monitoring

# Проверить, запущен ли Gateway
kubectl get pods -n <namespace> -l app.kubernetes.io/name=gateway

# Проверить, может ли Alloy достичь Gateway
kubectl exec -n <namespace> deployment/oculus-self-monitoring -- \
  wget -O- http://oculus-gateway:8080/ready
```

### Не появляются логи

**Симптомы:** В Grafana не видны логи для компонентов Oculus

**Возможные причины:**
1. Сбор логов отключен
2. Loki не включен
3. В Grafana выбран неправильный тенант

**Шаги диагностики:**

```bash
# Проверить selfMonitoring.logs.enabled в вашем OculusPlatform CR
kubectl get oculusplatform <name> -o yaml | grep -A 5 selfMonitoring

# Проверить конфигурацию Alloy
kubectl get configmap oculus-self-monitoring-config -n <namespace> -o yaml
```

## Лучшие практики

### 1. Используйте выделенный тенант

Всегда используйте отдельный tenant ID для самомониторинга для изоляции метрик платформы от метрик приложений:

```yaml
selfMonitoring:
  tenant: "platform"  # или "oculus-internal" и т.д.
```

### 2. Настройте интервал сбора в зависимости от масштаба

Для больших развертываний увеличьте интервал сбора для снижения нагрузки:

```yaml
selfMonitoring:
  scrapeInterval: "60s"  # Вместо 30s по умолчанию
```

### 3. Установите подходящие лимиты ресурсов

Для production выделите достаточно ресурсов:

```yaml
selfMonitoring:
  resources:
    requests:
      cpu: "200m"
      memory: "512Mi"
    limits:
      cpu: "1000m"
      memory: "1Gi"
```

### 4. Используйте уровень логирования Info или Warn в production

Снизьте детальность логирования в production:

```yaml
selfMonitoring:
  logLevel: "warn"  # или "info"
```

## Дополнительная информация

- [Документация Grafana Alloy](https://grafana.com/docs/alloy/latest/)
- [Prometheus Remote Write](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#remote_write)
- [Loki HTTP API](https://grafana.com/docs/loki/latest/api/)
- [Kubernetes Service Discovery](https://grafana.com/docs/alloy/latest/reference/components/discovery.kubernetes/)

---

**Последнее обновление:** 1 декабря 2025  
**Версия Oculus:** Prototype
