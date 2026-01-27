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

## Распространённые проблемы {#common-issues}

### Оператор не запускается {#operator-issues}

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

### Компоненты не запускаются {#component-issues}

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

### Grafana не показывает данные {#query-issues}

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

