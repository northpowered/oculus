# Устранение проблем запуска Consul

Это руководство помогает диагностировать и решать проблемы запуска Consul и выбора лидера в платформе Oculus.

## Распространенные проблемы

### 1. Ошибка "No cluster leader"

**Симптомы**:
- Pod'ы Consul запущены, но не готовы
- Компоненты Loki/Mimir падают с ошибками подключения
- Ошибка в логах: `Unexpected response code: 500 (No cluster leader)`

**Диагностика**:
```bash
# Проверить статус pod'ов Consul
kubectl get pods -n <namespace> -l app=consul

# Проверить лидера Consul
kubectl exec -n <namespace> consul-0 -- curl -s http://localhost:8500/v1/status/leader

# Проверить членов кластера
kubectl exec -n <namespace> consul-0 -- consul members
```

**Решения**:

#### Решение 1: Ждать выбора лидера (автоматически)
С новыми функциями надежности Consul должен выбрать лидера автоматически. Startup probe позволяет до 5 минут для формирования начального кластера.

```bash
# Мониторить прогресс запуска
kubectl logs -n <namespace> consul-0 -f

# Наблюдать за готовностью pod
kubectl get pods -n <namespace> -l app=consul -w
```

#### Решение 2: Проверить политику управления Pod
Убедитесь, что StatefulSet использует OrderedReady для последовательного запуска:

```bash
kubectl get statefulset consul -n <namespace> -o jsonpath='{.spec.podManagementPolicy}'
# Должно вывести: OrderedReady
```

Если установлено неправильно:
```bash
kubectl patch statefulset consul -n <namespace> -p '{"spec":{"podManagementPolicy":"OrderedReady"}}'
```

#### Решение 3: Ручное восстановление (последнее средство)
Если автоматическое восстановление не удается после 10 минут, используйте скрипт восстановления:

```bash
./scripts/fix-consul-rejoin-issue.sh <namespace>
```

### 2. Server Rejoin Age Too Old

**Симптомы**:
- Ошибка: `refusing to rejoin cluster because server has been offline for more than the configured server_rejoin_age_max`
- Pod'ы Consul перезапускаются повторно

**Диагностика**:
```bash
# Проверить логи pod
kubectl logs -n <namespace> consul-0 | grep "rejoin"

# Проверить возраст PVC
kubectl get pvc -n <namespace> -l app=consul
```

**Решения**:

#### Решение 1: Автоматическое переприсоединение (новая функция)
С `server_rejoin_age_max: 720h` (30 дней), Consul теперь позволяет переприсоединяться после продолжительного простоя автоматически.

#### Решение 2: Ручное восстановление
Если кластер был отключен более 30 дней:

```bash
# Использовать автоматизированный скрипт восстановления
./scripts/fix-consul-rejoin-issue.sh <namespace>
```

Или вручную:
```bash
# 1. Масштабировать Consul до нуля
kubectl scale statefulset consul -n <namespace> --replicas=0

# 2. Удалить устаревшие PVC
kubectl delete pvc -n <namespace> data-consul-0 data-consul-1 data-consul-2

# 3. Масштабировать Consul обратно
kubectl scale statefulset consul -n <namespace> --replicas=3

# 4. Ждать формирования кластера
kubectl wait --for=condition=ready pod -l app=consul -n <namespace> --timeout=600s
```

### 3. Зависимые компоненты запускаются до Consul

**Симптомы**:
- Pod'ы Loki/Mimir падают сразу после запуска
- Логи init контейнера отсутствуют или показывают ошибки
- Ошибка: `connection refused` к Consul

**Диагностика**:
```bash
# Проверить наличие init контейнеров
kubectl get pod <loki-pod> -n <namespace> -o jsonpath='{.spec.initContainers[*].name}'
# Должно включать: wait-for-consul

# Проверить логи init контейнера
kubectl logs <loki-pod> -n <namespace> -c wait-for-consul
```

**Решения**:

#### Решение 1: Проверить init контейнеры
Init контейнеры должны добавляться оператором автоматически. Проверить их наличие:

```bash
# Проверить Loki distributor
kubectl get deployment loki-distributor -n <namespace> -o yaml | grep -A5 initContainers

# Проверить Mimir ingester
kubectl get statefulset mimir-ingester -n <namespace> -o yaml | grep -A5 initContainers
```

#### Решение 2: Повторное развертывание при отсутствии
Если init контейнеры отсутствуют, оператор нужно обновить:

```bash
# Повторно применить OculusPlatform CR
kubectl apply -f your-oculus-platform.yaml
```

## Команды проверки

### Проверка здоровья кластера
```bash
# Запустить комплексную проверку
./scripts/verify-consul-startup.sh <namespace>
```

### Ручные проверки
```bash
# 1. Проверить лидера
kubectl exec -n <namespace> consul-0 -- curl -s http://localhost:8500/v1/status/leader

# 2. Проверить членов
kubectl exec -n <namespace> consul-0 -- consul members

# 3. Проверить Raft peers
kubectl exec -n <namespace> consul-0 -- consul operator raft list-peers

# 4. Проверить политику управления pod
kubectl get statefulset consul -n <namespace> -o jsonpath='{.spec.podManagementPolicy}'

# 5. Проверить startup probe
kubectl get pod consul-0 -n <namespace> -o jsonpath='{.spec.containers[0].startupProbe}' | jq

# 6. Проверить init контейнеры на зависимых компонентах
kubectl get deployment loki-distributor -n <namespace> -o jsonpath='{.spec.template.spec.initContainers[*].name}'
```

## Предотвращение

### 1. Мониторить здоровье Consul
Добавьте алерты для здоровья кластера Consul:

```yaml
# Пример алерта Prometheus
- alert: ConsulNoLeader
  expr: consul_raft_leader == 0
  for: 5m
  annotations:
    summary: "Consul has no leader"
    description: "У кластера Consul нет выбранного лидера в течение 5 минут"
```

### 2. Регулярные резервные копии
Хотя данные Consul KV эфемерны для использования Oculus, рассмотрите периодические снимки:

```bash
# Создать снимок
kubectl exec -n <namespace> consul-0 -- consul snapshot save /tmp/backup.snap

# Скопировать снимок
kubectl cp <namespace>/consul-0:/tmp/backup.snap ./consul-backup-$(date +%Y%m%d).snap
```

### 3. Тестировать процедуры восстановления
Регулярно тестируйте сценарии восстановления:

```bash
# Тест 1: Отказ одного pod
kubectl delete pod consul-1 -n <namespace>
# Проверить автоматическое восстановление

# Тест 2: Полный перезапуск кластера
kubectl rollout restart statefulset consul -n <namespace>
# Проверить последовательный запуск и выбор лидера
```

## Получение помощи

Если проблемы сохраняются:

1. Собрать диагностическую информацию:
```bash
# Получить все логи pod'ов Consul
kubectl logs -n <namespace> -l app=consul --tail=100 > consul-logs.txt

# Получить описания pod
kubectl describe pods -n <namespace> -l app=consul > consul-pods.txt

# Получить конфигурацию StatefulSet
kubectl get statefulset consul -n <namespace> -o yaml > consul-statefulset.yaml

# Получить события
kubectl get events -n <namespace> --sort-by='.lastTimestamp' > events.txt
```

2. Проверить документацию по реализации:
   - `CONSUL_STARTUP_RELIABILITY_IMPLEMENTATION.md`
   - `BUGFIX_CONSUL_REJOIN_AGE.md`

3. Просмотреть документацию Consul:
   - [Архитектура Consul](https://developer.hashicorp.com/consul/docs/architecture)
   - [Consul в Kubernetes](https://developer.hashicorp.com/consul/docs/k8s)
