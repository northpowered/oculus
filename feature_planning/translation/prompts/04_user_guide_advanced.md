# Stage 4: Translate User Guide Advanced Pages

## Objective

Translate the advanced user guide pages: multitenancy, storage configuration, and troubleshooting.

## Files to Translate

| Source (English) | Target (Russian) |
|------------------|------------------|
| `docs/user-guide/multitenancy.md` | `docs/ru/user-guide/multitenancy.md` |
| `docs/user-guide/storage.md` | `docs/ru/user-guide/storage.md` |
| `docs/user-guide/troubleshooting.md` | `docs/ru/user-guide/troubleshooting.md` |

## Prerequisites

- Stages 1-3 completed
- Review `TERMINOLOGY.md` for standard translations

## Translation Guidelines

### Key Terms for This Stage

| English | Russian |
|---------|---------|
| Multitenancy | Мультитенантность |
| Tenant | Тенант |
| Isolation | Изоляция |
| Quota | Квота |
| Rate limit | Лимит запросов |
| Storage | Хранилище |
| Bucket | Бакет |
| Persistence | Персистентность |
| Troubleshooting | Устранение неполадок |
| Common issues | Распространённые проблемы |
| Solution | Решение |
| Debug | Отладка |

---

## File 1: docs/ru/user-guide/multitenancy.md

### Translation Template

```markdown
---
title: Мультитенантность
---

# Мультитенантность

Oculus поддерживает мультитенантность, обеспечивая изоляцию данных между различными тенантами.

## Обзор

Мультитенантность позволяет:

- **Изолировать данные** — каждый тенант видит только свои данные
- **Устанавливать лимиты** — ограничения на ресурсы для каждого тенанта
- **Управлять доступом** — контроль доступа на уровне тенанта

## Как работает мультитенантность

Тенант идентифицируется по HTTP заголовку `X-Scope-OrgID`:

```
X-Scope-OrgID: tenant-a
```

Все запросы с этим заголовком будут ассоциированы с тенантом `tenant-a`.

## Конфигурация

### Включение мультитенантности

```yaml
spec:
  multitenancy:
    enabled: true
    tenantHeader: "X-Scope-OrgID"
    defaultTenant: "default"
    authEnabled: true
```

### Поля конфигурации

| Поле | Тип | По умолчанию | Описание |
|------|-----|--------------|----------|
| enabled | boolean | true | Включить мультитенантность |
| tenantHeader | string | X-Scope-OrgID | Заголовок для идентификации тенанта |
| defaultTenant | string | default | Тенант по умолчанию |
| authEnabled | boolean | true | Требовать аутентификацию |

## Создание тенанта

### Использование Tenant CRD

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: tenant-a
  namespace: oculus
spec:
  tenantId: tenant-a
  description: "Тенант команды A"
  limits:
    maxSeries: 1000000
    maxLogsRate: "10MB"
```

### Применение

```bash
kubectl apply -f tenant-a.yaml
```

## Настройка Grafana Alloy

Для отправки данных от имени тенанта, настройте Alloy:

```river
prometheus.remote_write "mimir" {
  endpoint {
    url = "https://oculus.example.com/api/v1/push"
    headers = {
      "X-Scope-OrgID" = "tenant-a",
    }
  }
}
```

## Изоляция данных

Каждый тенант имеет:

- Отдельные метрики в Mimir
- Отдельные логи в Loki
- Отдельные трейсы в Tempo

!!! warning "Предупреждение"
    Данные разных тенантов хранятся в одном бакете S3, 
    но логически изолированы. Для физической изоляции 
    используйте отдельные инсталляции Oculus.

## Лимиты для тенантов

### Настройка лимитов

```yaml
spec:
  tenantId: tenant-a
  limits:
    maxSeries: 1000000          # Максимум временных рядов
    maxLogsRate: "10MB"         # Скорость приёма логов
    maxTracesRate: "5MB"        # Скорость приёма трейсов
    retentionPeriod: "30d"      # Период хранения
```

## См. также

- [Конфигурация](configuration.md) — общие настройки
- [Справочник Tenant API](../api-reference/tenant.md) — полная спецификация
```

---

## File 2: docs/ru/user-guide/storage.md

### Translation Template

```markdown
---
title: Хранилище
---

# Конфигурация хранилища

Oculus использует S3-совместимое объектное хранилище для всех персистентных данных.

## Обзор

Все компоненты (Mimir, Loki, Tempo) хранят данные в S3:

- **Метрики** — блоки TSDB в Mimir
- **Логи** — чанки и индексы в Loki
- **Трейсы** — блоки в Tempo

## Поддерживаемые хранилища

| Хранилище | Статус | Примечания |
|-----------|--------|------------|
| AWS S3 | ✅ Рекомендуется | Production ready |
| Google Cloud Storage | ✅ Поддерживается | Через S3-совместимый API |
| MinIO | ⚠️ Только для разработки | Не для production |
| DigitalOcean Spaces | ✅ Поддерживается | S3-совместимый |

## Базовая конфигурация

### Минимальная конфигурация S3

```yaml
spec:
  storage:
    backend: s3
    s3:
      endpoint: https://s3.amazonaws.com
      region: us-west-2
      bucketName: oculus-data
```

### С учётными данными

```yaml
spec:
  storage:
    s3:
      endpoint: https://s3.amazonaws.com
      region: us-west-2
      bucketName: oculus-data
      accessKeyId: "AKIAIOSFODNN7EXAMPLE"
      secretAccessKey: "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
```

!!! warning "Предупреждение"
    Не храните учётные данные в CRD манифесте. 
    Используйте Kubernetes Secret или IAM роли.

## Использование Kubernetes Secret

### Создание Secret

```bash
kubectl create secret generic s3-credentials \
  --namespace oculus \
  --from-literal=access-key-id=AKIAIOSFODNN7EXAMPLE \
  --from-literal=secret-access-key=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
```

Oculus автоматически использует Secret с именем `s3-credentials` в целевом namespace.

## Раздельные бакеты для компонентов

Для изоляции данных используйте отдельные бакеты:

```yaml
spec:
  storage:
    s3:
      endpoint: https://s3.amazonaws.com
      region: us-west-2
      components:
        mimir:
          bucket: oculus-mimir-data
        loki:
          bucket: oculus-loki-data
        tempo:
          bucket: oculus-tempo-data
```

## MinIO для разработки

### Включение MinIO

```yaml
spec:
  minio:
    enabled: true
    persistence:
      enabled: true
      size: "50Gi"
    autoCreateBuckets: true
  
  storage:
    s3:
      endpoint: http://minio.oculus.svc.cluster.local:9000
      forcePathStyle: true
```

### Path Style адресация

Для MinIO и некоторых S3-совместимых хранилищ требуется path-style:

```yaml
spec:
  storage:
    s3:
      forcePathStyle: true
```

## Персистентность данных

### Стратегии персистентности

| Компонент | Данные | Хранение |
|-----------|--------|----------|
| Mimir | Метрики | S3 (долгосрочное) |
| Loki | Логи | S3 (долгосрочное) |
| Tempo | Трейсы | S3 (долгосрочное) |
| MinIO | Объекты | PVC (если включено) |
| Consul | Состояние | PVC |

### Настройка персистентности MinIO

```yaml
spec:
  minio:
    persistence:
      enabled: true
      storageClass: "fast-ssd"
      size: "100Gi"
      accessModes:
        - ReadWriteOnce
```

## Резервное копирование

!!! tip "Совет"
    Настройте резервное копирование S3 бакетов 
    с помощью инструментов вашего облачного провайдера.

Рекомендации:

1. Включите версионирование S3 бакетов
2. Настройте lifecycle политики для старых данных
3. Используйте кросс-региональную репликацию для DR

## См. также

- [MinIO](components/minio.md) — локальное S3 хранилище
- [Конфигурация](configuration.md) — общие настройки
```

---

## File 3: docs/ru/user-guide/troubleshooting.md

### Translation Template

```markdown
---
title: Устранение неполадок
---

# Устранение неполадок

Руководство по диагностике и решению проблем с Oculus.

## Общая диагностика

### Проверка статуса оператора

```bash
kubectl get pods -n oculus-system
kubectl logs -n oculus-system deployment/oculus-operator
```

### Проверка статуса платформы

```bash
kubectl get oculusplatforms -A
kubectl describe oculusplatform <name> -n <namespace>
```

### Проверка компонентов

```bash
kubectl get pods -n oculus
kubectl get services -n oculus
```

## Распространённые проблемы

### Оператор не запускается

**Симптомы:**
- Pod оператора в статусе `CrashLoopBackOff`
- Ошибки при запуске

**Возможные причины и решения:**

??? example "Недостаточно прав RBAC"
    
    Проверьте, что ClusterRole и ClusterRoleBinding созданы:
    
    ```bash
    kubectl get clusterrole oculus-operator
    kubectl get clusterrolebinding oculus-operator
    ```
    
    **Решение:** Переустановите оператор с правильными RBAC манифестами.

??? example "CRD не установлены"
    
    ```bash
    kubectl get crd oculusplatforms.oculus.io
    ```
    
    **Решение:** Установите CRD:
    ```bash
    kubectl apply -f operator/k8s/crd.yaml
    ```

---

### Компоненты не запускаются

**Симптомы:**
- Pod'ы в статусе `Pending` или `CrashLoopBackOff`
- Статус платформы `Degraded`

??? example "Pod в статусе Pending"
    
    Проверьте события:
    ```bash
    kubectl describe pod <pod-name> -n oculus
    ```
    
    **Возможные причины:**
    - Недостаточно ресурсов в кластере
    - PVC не может быть создан
    - Нет подходящих нод (affinity)
    
    **Решение:** Уменьшите requests в конфигурации:
    ```yaml
    spec:
      mimir:
        resources:
          requests:
            cpu: "100m"
            memory: "256Mi"
    ```

??? example "Ошибка подключения к S3"
    
    Проверьте логи компонента:
    ```bash
    kubectl logs -n oculus deployment/mimir-distributor
    ```
    
    **Возможные причины:**
    - Неверный endpoint S3
    - Неверные учётные данные
    - Бакет не существует
    
    **Решение:** Проверьте конфигурацию storage:
    ```yaml
    spec:
      storage:
        s3:
          endpoint: http://minio:9000  # Проверьте URL
          forcePathStyle: true         # Для MinIO
    ```

---

### Grafana не показывает данные

**Симптомы:**
- Дашборды пустые
- Ошибки при выполнении запросов

??? example "Источники данных не настроены"
    
    Проверьте источники данных в Grafana:
    1. Откройте Grafana → Configuration → Data Sources
    2. Убедитесь, что Mimir, Loki, Tempo настроены
    
    **Решение:** Перезапустите Grafana Pod:
    ```bash
    kubectl rollout restart deployment/grafana -n oculus
    ```

??? example "Нет данных от агентов"
    
    Проверьте, что данные отправляются:
    ```bash
    # Проверьте метрики Gateway
    kubectl port-forward svc/gateway 8080:80 -n oculus
    curl http://localhost:8080/metrics | grep http_requests
    ```
    
    **Решение:** Проверьте конфигурацию Alloy агентов.

---

### Проблемы с Gateway

??? example "mTLS ошибки"
    
    **Симптомы:**
    - Агенты не могут подключиться
    - Ошибка `certificate verify failed`
    
    **Диагностика:**
    ```bash
    kubectl logs -n oculus deployment/gateway | grep -i tls
    ```
    
    **Решение:**
    1. Проверьте, что Secret с сертификатами существует
    2. Убедитесь, что CA сертификат одинаковый на Gateway и агенте
    
    ```bash
    kubectl get secret oculus-ca -n oculus
    kubectl get secret oculus-server-cert -n oculus
    ```

??? example "Gateway недоступен"
    
    Проверьте Service и Ingress:
    ```bash
    kubectl get svc gateway -n oculus
    kubectl get ingress gateway -n oculus
    ```

---

## Сбор диагностической информации

### Сбор логов всех компонентов

```bash
#!/bin/bash
NAMESPACE=oculus
OUTPUT_DIR=oculus-debug-$(date +%Y%m%d-%H%M%S)
mkdir -p $OUTPUT_DIR

# Список Pod'ов
kubectl get pods -n $NAMESPACE -o wide > $OUTPUT_DIR/pods.txt

# Логи каждого Pod'а
for pod in $(kubectl get pods -n $NAMESPACE -o name); do
  kubectl logs -n $NAMESPACE $pod > $OUTPUT_DIR/${pod#pod/}.log 2>&1
done

# События
kubectl get events -n $NAMESPACE > $OUTPUT_DIR/events.txt

# Статус OculusPlatform
kubectl get oculusplatforms -A -o yaml > $OUTPUT_DIR/platforms.yaml

echo "Диагностика собрана в $OUTPUT_DIR"
```

### Проверка состояния компонентов

```bash
# Health check Mimir
kubectl exec -n oculus deployment/mimir-querier -- wget -qO- http://localhost:8080/ready

# Health check Loki
kubectl exec -n oculus deployment/loki-querier -- wget -qO- http://localhost:3100/ready

# Health check Tempo
kubectl exec -n oculus deployment/tempo-querier -- wget -qO- http://localhost:3200/ready
```

## Получение помощи

Если проблема не решена:

1. Соберите диагностическую информацию (см. выше)
2. Проверьте [GitHub Issues](https://github.com/oculus/oculus-operator/issues)
3. Создайте новый Issue с:
   - Описанием проблемы
   - Версией оператора
   - Конфигурацией OculusPlatform (без секретов!)
   - Логами оператора и компонентов
```

---

## Quality Checklist

- [ ] All commands unchanged
- [ ] Error messages in English
- [ ] Admonitions have Russian titles
- [ ] Collapsible sections (???) work
- [ ] Internal links work
- [ ] Terminology consistent

## Validation

```bash
cd operator/docs
mkdocs build --strict
mkdocs serve
```

## Next Stage

Proceed to `05_developer_guide_core.md` for core developer documentation.


