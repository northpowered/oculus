# Установка

Это руководство описывает установку Oculus Operator в вашем Kubernetes кластере.

## Предварительные требования

Перед установкой Oculus убедитесь, что у вас есть:

- **Kubernetes кластер** версии 1.25 или выше
- **kubectl**, настроенный для работы с вашим кластером
- **Helm** v3.x (для установки через Helm)
- **Права администратора кластера** для установки CRD и создания ресурсов
- **S3-совместимое объектное хранилище** (AWS S3, MinIO, Google Cloud Storage и т.д.)

!!! info "Требования к хранилищу"
    Oculus требует S3-совместимое хранилище для метрик, логов и трейсов.
    Для тестирования и разработки вы можете включить встроенный компонент MinIO.

### Требования к ресурсам

Минимальные ресурсы кластера для базового развёртывания:

| Компонент | CPU (минимум) | Память (минимум) | Реплики |
|-----------|---------------|------------------|---------|
| Mimir     | 200m          | 512Mi            | 1-3     |
| Loki      | 200m          | 512Mi            | 1-3     |
| Tempo     | 200m          | 512Mi            | 1-3     |
| Grafana   | 100m          | 128Mi            | 1-2     |
| Consul    | 100m          | 128Mi            | 3       |
| Gateway   | 100m          | 128Mi            | 2       |
| **Итого** | **~1.5 CPU** | **~3Gi RAM**     | -       |

!!! tip "Рекомендации для production"
    Для production-развёртываний планируйте как минимум 4 CPU и 16Gi RAM на ноду,
    а также несколько нод для высокой доступности.

## Методы установки

=== "Helm (Рекомендуется)"

    ### Добавление Helm репозитория

    ```bash
    helm repo add oculus https://oculus.github.io/charts
    helm repo update
    ```

    ### Установка оператора

    ```bash
    helm install oculus-operator oculus/oculus-operator \
      --namespace oculus-system \
      --create-namespace
    ```

    ### Пользовательские значения

    Чтобы настроить установку:

    ```bash
    # Скачать значения по умолчанию
    helm show values oculus/oculus-operator > values.yaml

    # Отредактируйте values.yaml, затем установите
    helm install oculus-operator oculus/oculus-operator \
      --namespace oculus-system \
      --create-namespace \
      --values values.yaml
    ```

    ### Проверка установки

    ```bash
    kubectl get pods -n oculus-system
    ```

    Ожидаемый вывод:
    ```
    NAME                               READY   STATUS    RESTARTS   AGE
    oculus-operator-7d4b5c8f9-xyz12   1/1     Running   0          1m
    ```

=== "kubectl"

    ### Применить CRD

    ```bash
    kubectl apply -f https://raw.githubusercontent.com/oculus/oculus-operator/main/operator/k8s/crd.yaml
    ```

    ### Создать namespace

    ```bash
    kubectl create namespace oculus-system
    ```

    ### Развернуть оператор

    ```bash
    kubectl apply -f https://raw.githubusercontent.com/oculus/oculus-operator/main/operator/k8s/deployment.yaml
    ```

    ### Проверка установки

    ```bash
    kubectl get pods -n oculus-system
    kubectl logs -n oculus-system deployment/oculus-operator
    ```

=== "Разработка (локально)"

    Для локальной разработки и тестирования:

    ```bash
    # Клонировать репозиторий
    git clone https://github.com/oculus/oculus-operator.git
    cd oculus-operator/operator

    # Установить зависимости
    uv sync

    # Применить CRD
    kubectl apply -f k8s/crd.yaml

    # Запустить оператор локально
    uv run kopf run oculus_operator/main.py --verbose
    ```

    !!! warning "Режим разработки"
        Этот способ запускает оператор вне кластера и подходит
        только для разработки и тестирования.

## Действия после установки

### Проверка CRD

Убедитесь, что Custom Resource Definitions установлены:

```bash
kubectl get crds | grep oculus.io
```

Ожидаемый вывод:
```
oculusplatforms.oculus.io    2024-11-26T10:00:00Z
tenants.oculus.io            2024-11-26T10:00:00Z
```

### Проверка логов оператора

```bash
kubectl logs -n oculus-system -l app=oculus-operator --tail=50
```

Ищите сообщения, указывающие на готовность оператора:
```
[INFO] Operator started successfully
[INFO] Watching for OculusPlatform resources
[INFO] Watching for Tenant resources
```

### Настройка RBAC (при необходимости)

Оператору требуются определённые права. Если вы используете собственный service account:

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: oculus-operator
  namespace: oculus-system
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: oculus-operator
rules:
  - apiGroups: ["oculus.io"]
    resources: ["oculusplatforms", "tenants"]
    verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]
  - apiGroups: [""]
    resources: ["pods", "services", "configmaps", "secrets"]
    verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]
  - apiGroups: ["apps"]
    resources: ["deployments", "statefulsets"]
    verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: oculus-operator
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: oculus-operator
subjects:
  - kind: ServiceAccount
    name: oculus-operator
    namespace: oculus-system
```

## Обновление

Чтобы обновить оператор до новой версии:

=== "Helm"

    ```bash
    # Обновить репозиторий
    helm repo update

    # Обновить оператор
    helm upgrade oculus-operator oculus/oculus-operator \
      --namespace oculus-system
    ```

    Чтобы обновить до конкретной версии:

    ```bash
    helm upgrade oculus-operator oculus/oculus-operator \
      --namespace oculus-system \
      --version 0.2.0
    ```

=== "kubectl"

    ```bash
    # Обновить CRD (если изменились)
    kubectl apply -f https://raw.githubusercontent.com/oculus/oculus-operator/main/operator/k8s/crd.yaml

    # Обновить deployment
    kubectl apply -f https://raw.githubusercontent.com/oculus/oculus-operator/main/operator/k8s/deployment.yaml
    ```

!!! tip "Пошаговое обновление"
    Обновление оператора не влияет на уже запущенные экземпляры OculusPlatform.
    Обновление самих платформ выполняется отдельно через CRD OculusPlatform.

## Удаление

Чтобы полностью удалить Oculus из кластера:

!!! danger "Предупреждение об удалении данных"
    Удаление приведёт к удалению всех ресурсов Oculus. Убедитесь, что вы
    сделали бэкапы всех важных данных перед продолжением. Данные,
    хранящиеся в S3, будут сохранены.

### Шаг 1: Удалить экземпляры платформы

```bash
# Вывести все ресурсы OculusPlatform
kubectl get oculusplatforms --all-namespaces

# Удалить все платформы
kubectl delete oculusplatforms --all --all-namespaces
```

### Шаг 2: Удалить Tenants

```bash
# Удалить все ресурсы Tenant
kubectl delete tenants --all --all-namespaces
```

### Шаг 3: Удалить оператор

=== "Helm"

    ```bash
    helm uninstall oculus-operator -n oculus-system
    ```

=== "kubectl"

    ```bash
    kubectl delete -f https://raw.githubusercontent.com/oculus/oculus-operator/main/operator/k8s/deployment.yaml
    ```

### Шаг 4: Удалить CRD (опционально)

!!! warning "Удаление CRD"
    Удаление CRD навсегда удалит все custom ресурсы. Делайте это только в том случае,
    если вы полностью удаляете Oculus из кластера.

```bash
kubectl delete crd oculusplatforms.oculus.io
kubectl delete crd tenants.oculus.io
```

### Шаг 5: Очистить namespace

```bash
kubectl delete namespace oculus-system
```

## Устранение неполадок

### Оператор Pod не запускается

Проверьте логи оператора:

```bash
kubectl logs -n oculus-system -l app=oculus-operator
```

Распространённые проблемы:

- **Ошибки загрузки образа**: проверьте registry образа и учётные данные
- **Ошибки RBAC**: убедитесь в корректности прав service account
- **Проблемы с CRD**: проверьте, что CRD установлены корректно

### Установка CRD завершается с ошибкой

```bash
# Проверить, существуют ли CRD
kubectl get crds | grep oculus.io

# Принудительно обновить CRD
kubectl replace -f https://raw.githubusercontent.com/oculus/oculus-operator/main/operator/k8s/crd.yaml
```

### Ошибка "permission denied"

Убедитесь, что ваш kubectl-контекст имеет права cluster-admin:

```bash
kubectl auth can-i create customresourcedefinitions
# Должно вывести: yes
```

## Следующие шаги

Теперь, когда оператор установлен, вы можете:

- :material-rocket-launch: [Развернуть первую платформу](quickstart.md) — руководство по быстрому старту
- :material-cog: [Изучить конфигурацию](configuration.md) — настройка компонентов Oculus
- :material-help-circle: [Получить помощь](troubleshooting.md) — руководство по устранению неполадок
