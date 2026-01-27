# Руководство по восстановлению кластера Consul

**Цель**: Пошаговые процедуры восстановления кластера Consul из различных сценариев отказа  
**Аудитория**: Команда эксплуатации, SRE, DevOps инженеры  
**Последнее обновление**: 19 января 2026

## Обзор

Это руководство предоставляет процедуры аварийного восстановления для отказов кластера Consul в платформе Oculus. Следуйте этим процедурам по порядку в зависимости от сценария отказа.

## Предварительные требования

- Доступ `kubectl` к кластеру
- Namespace, где развернут Oculus
- Скрипт восстановления Consul: `scripts/fix-consul-rejoin-issue.sh`

## Сценарии отказа

### Сценарий 1: Отказ одного Pod (автоматическое восстановление)

**Обнаружение**:
- Один pod Consul не готов
- Другие 2 pod'а здоровы
- Кластер имеет лидера

**Влияние**: Низкое - Кластер поддерживает кворум и операции продолжаются

**Восстановление** (автоматическое):
1. Политика OrderedReady обеспечивает последовательный запуск
2. Startup probe позволяет 5 минут для присоединения pod
3. Ручное вмешательство не требуется

**Проверка**:
```bash
# Проверить статус pod
kubectl get pods -n <namespace> -l app=consul

# Проверить членов кластера
kubectl exec -n <namespace> consul-0 -- consul members

# Ожидается: 3 живых сервера
```

**Ручное вмешательство** (если автоматическое восстановление не удается после 10 минут):
```bash
# Принудительное удаление и пересоздание pod
kubectl delete pod <consul-pod> -n <namespace> --force --grace-period=0

# Ждать перезапуска pod
kubectl wait --for=condition=ready pod/<consul-pod> -n <namespace> --timeout=300s
```

---

### Сценарий 2: Два Pod отключены (потеря кворума)

**Обнаружение**:
- Два или более pod'ов Consul не готовы
- Лидер не выбран (кворум потерян)
- Зависимые компоненты (Loki/Mimir) падают

**Влияние**: Высокое - Кластер неработоспособен, все компоненты затронуты

**Шаги восстановления**:

1. **Идентифицировать здоровый pod** (если есть):
```bash
kubectl get pods -n <namespace> -l app=consul -o wide
```

2. **Масштабировать StatefulSet до нуля**:
```bash
kubectl scale statefulset consul -n <namespace> --replicas=0
```

3. **Ждать завершения всех pod'ов**:
```bash
kubectl wait --for=delete pod -l app=consul -n <namespace> --timeout=120s
```

4. **Удалить PVC** (если данные повреждены):
```bash
# Только при необходимости - это стирает состояние кластера
kubectl delete pvc -n <namespace> data-consul-0 data-consul-1 data-consul-2
```

5. **Масштабировать StatefulSet обратно**:
```bash
kubectl scale statefulset consul -n <namespace> --replicas=3
```

6. **Мониторить последовательный запуск**:
```bash
# Наблюдать за запуском pod'ов по порядку
kubectl get pods -n <namespace> -l app=consul -w

# Ожидаемый порядок: consul-0 → consul-1 → consul-2
```

7. **Проверить формирование кластера**:
```bash
# Ждать, пока все pod'ы будут готовы
kubectl wait --for=condition=ready pod -l app=consul -n <namespace> --timeout=600s

# Проверить лидера
kubectl exec -n <namespace> consul-0 -- curl -s http://localhost:8500/v1/status/leader

# Проверить членов
kubectl exec -n <namespace> consul-0 -- consul members
```

**Расчетное время восстановления**: 5-10 минут

---

### Сценарий 3: Ошибка "Server Rejoin Age Too Old"

**Обнаружение**:
- Pod'ы Consul повторно перезапускаются
- Ошибка в логах: `refusing to rejoin cluster because server has been offline for more than the configured server_rejoin_age_max`
- Кластер был отключен длительное время (>30 дней)

**Влияние**: Критическое - Кластер не может запуститься, все компоненты заблокированы

**Автоматизированное восстановление**:
```bash
# Запустить автоматизированный скрипт восстановления
./scripts/fix-consul-rejoin-issue.sh <namespace>
```

**Ручное восстановление**:

1. **Подтвердить проблему**:
```bash
kubectl logs -n <namespace> consul-0 | grep "rejoin_age_max"
```

2. **Масштабировать Consul до нуля**:
```bash
kubectl scale statefulset consul -n <namespace> --replicas=0
```

3. **Удалить устаревшие PVC**:
```bash
kubectl delete pvc -n <namespace> \
  data-consul-0 \
  data-consul-1 \
  data-consul-2
```

4. **Проверить удаление PVC**:
```bash
kubectl get pvc -n <namespace> | grep consul
# Не должно вернуть результатов
```

5. **Масштабировать Consul обратно**:
```bash
kubectl scale statefulset consul -n <namespace> --replicas=3
```

6. **Мониторить запуск**:
```bash
# Наблюдать последовательный запуск
watch kubectl get pods -n <namespace> -l app=consul
```

7. **Проверить здоровье кластера**:
```bash
# Проверить выбор лидера
kubectl exec -n <namespace> consul-0 -- consul operator raft list-peers

# Проверить всех членов
kubectl exec -n <namespace> consul-0 -- consul members
```

**Потеря данных**: Безопасно - Consul хранит только метаданные координации (членство в ring), которые восстанавливаются автоматически

**Расчетное время восстановления**: 10-15 минут

---

## Проверка после восстановления

### 1. Проверки здоровья Consul
```bash
# Выбор лидера
kubectl exec -n <namespace> consul-0 -- curl -s http://localhost:8500/v1/status/leader

# Члены кластера (ожидается 3 живых)
kubectl exec -n <namespace> consul-0 -- consul members

# Статус Raft
kubectl exec -n <namespace> consul-0 -- consul operator raft list-peers
```

### 2. Проверки координации Ring
```bash
# Ring Loki
kubectl exec -n <namespace> loki-ingester-0 -- wget -qO- http://localhost:3100/ring | jq

# Ring ingester Mimir
kubectl exec -n <namespace> mimir-ingester-0 -- wget -qO- http://localhost:8080/ingester/ring | jq
```

### 3. Сквозная проверка
```bash
# Записать тестовые метрики в Mimir
curl -X POST http://mimir-distributor.<namespace>.svc.cluster.local:8080/api/v1/push \
  -H "Content-Type: application/json" \
  -d '{"series":[{"labels":[{"name":"__name__","value":"test_metric"}],"samples":[{"value":123,"timestamp_ms":'$(date +%s000)'}]}]}'

# Запросить тестовые метрики
curl http://mimir-query-frontend.<namespace>.svc.cluster.local:8080/prometheus/api/v1/query?query=test_metric
```

---

## Контакты для экстренных случаев

| Роль | Контакт | Время эскалации |
|------|---------|----------------|
| Дежурный (основной) | [Контакт вашей команды] | Немедленно |
| Дежурный (резервный) | [Резервный контакт] | Через 15 минут |
| Руководитель платформенной команды | [Контакт руководителя] | Через 30 минут |

---

## Полезные команды

```bash
# Полная проверка здоровья кластера
./scripts/verify-consul-startup.sh <namespace>

# Собрать диагностические логи
kubectl logs -n <namespace> -l app=consul --tail=200 > consul-logs.txt

# Экспорт конфигурации кластера
kubectl get statefulset consul -n <namespace> -o yaml > consul-config.yaml

# Мониторить события в реальном времени
kubectl get events -n <namespace> --watch --sort-by='.lastTimestamp'
```

## Связанная документация

- [Руководство по устранению неполадок](../troubleshooting/consul-startup-issues.md)
- [Сводка реализации](../../CONSUL_STARTUP_RELIABILITY_IMPLEMENTATION.md)
- [Отчет об исходной ошибке](../../BUGFIX_CONSUL_REJOIN_AGE.md)
