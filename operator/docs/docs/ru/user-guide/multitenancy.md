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

## Создание тенанта {#creating-tenants}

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

## Лимиты для тенантов {#tenant-limits}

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

