# Поддержка NodeSelector

## Обзор

Оператор Oculus теперь поддерживает гибкое размещение pod'ов через конфигурацию `nodeSelector`, позволяя вам контролировать, на каких узлах Kubernetes работают ваши компоненты.

## Возможности

- **Глобальный NodeSelector**: Применение nodeSelector ко всем компонентам Oculus
- **Переопределение для компонента**: Переопределение глобальных настроек для конкретных компонентов
- **Интеллектуальное слияние**: Селекторы для конкретных компонентов сливаются с глобальными селекторами
- **Все компоненты поддерживаются**: Работает со всеми 8 компонентами Oculus

## Конфигурация

### Глобальный NodeSelector

Применить nodeSelector ко всем компонентам:

```yaml
apiVersion: oculus.io/v1alpha1
kind: OculusPlatform
metadata:
  name: oculus-platform
spec:
  namespace: oculus-prod
  nodeSelector:
    workload-type: observability
    zone: us-east-1a
  mimir:
    replicas: 3
  loki:
    replicas: 3
```

Все компоненты будут запланированы на узлах с `workload-type=observability` и `zone=us-east-1a`.

### Переопределение для компонента

Переопределить nodeSelector для конкретных компонентов:

```yaml
apiVersion: oculus.io/v1alpha1
kind: OculusPlatform
metadata:
  name: oculus-platform
spec:
  namespace: oculus-prod
  nodeSelector:
    workload-type: observability
  mimir:
    replicas: 3
    nodeSelector:
      workload-type: metrics
      node.kubernetes.io/instance-type: m5.xlarge
  loki:
    replicas: 3
```

**Результат**:
- Pod'ы Mimir: `workload-type=metrics`, `node.kubernetes.io/instance-type=m5.xlarge`
- Pod'ы Loki: `workload-type=observability`

## Примеры использования

1. **Оптимизация ресурсов**: Размещение компонентов на соответствующих типах узлов
   - Метрики (Mimir) на узлах, оптимизированных по памяти
   - Хранилище (MinIO) на узлах с SSD
   
2. **Поддержка мультитенантности**: Изоляция различных экземпляров Oculus на определенных пулах узлов

3. **Оптимизация затрат**: Использование spot instance для конкретных компонентов

4. **Соответствие требованиям**: Обеспечение работы компонентов в конкретных зонах/регионах

## Детали реализации

- **Статус**: ✅ Завершено и протестировано
- **Дата**: 12 января 2026
- **Компоненты**: Все 8 компонентов (Mimir, Loki, Tempo, Grafana, Gateway, MinIO, Consul, Alloy)
- **Документация**: `NODESELECTOR_IMPLEMENTATION_SUMMARY.md`

## Пример

См. `examples/crd/oculus-with-nodeselector.yaml` для полного примера.
