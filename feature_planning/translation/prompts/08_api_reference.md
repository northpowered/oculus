# Stage 8: Translate API Reference

## Objective

Translate the API reference documentation for OculusPlatform and Tenant CRDs.

## Files to Translate

| Source (English) | Target (Russian) |
|------------------|------------------|
| `docs/api-reference/index.md` | `docs/ru/api-reference/index.md` |
| `docs/api-reference/oculusplatform.md` | `docs/ru/api-reference/oculusplatform.md` |
| `docs/api-reference/tenant.md` | `docs/ru/api-reference/tenant.md` |

## Prerequisites

- Stages 1-7 completed

## Key Terms

| English | Russian |
|---------|---------|
| API Reference | Справочник API |
| Specification | Спецификация |
| Field | Поле |
| Type | Тип |
| Default | По умолчанию |
| Required | Обязательно |
| Description | Описание |
| Example | Пример |
| Status | Статус |

## Translation Rules

### Keep in English

- All field names (`enabled`, `replicas`, `bucketName`, etc.)
- All type names (`boolean`, `string`, `integer`, `object`)
- API group and version (`oculus.io/v1`)
- Resource kind names (`OculusPlatform`, `Tenant`)
- All YAML examples

### Translate

- Property table headers
- Field descriptions
- Section titles
- Examples titles and descriptions

---

## File 1: docs/ru/api-reference/index.md

### Translation Template

```markdown
---
title: Справочник API
---

# Справочник API

Полный справочник Custom Resource Definitions (CRD) Oculus.

## Пользовательские ресурсы

| Ресурс | API Group | Версия | Описание |
|--------|-----------|--------|----------|
| OculusPlatform | oculus.io | v1 | Конфигурация платформы |
| Tenant | oculus.io | v1 | Конфигурация тенанта |

## Общие паттерны

### Именование полей

Поля CRD используют camelCase в YAML:
- `bucketName`, не `bucket_name`
- `forcePathStyle`, не `force_path_style`

### Конфигурация ресурсов

Все компоненты поддерживают стандартную конфигурацию ресурсов:

```yaml
resources:
  requests:
    cpu: "100m"
    memory: "256Mi"
  limits:
    cpu: "1"
    memory: "1Gi"
```

### Конфигурация HPA

Все компоненты поддерживают HPA:

```yaml
hpa:
  enabled: true
  minReplicas: 2
  maxReplicas: 10
  targetCpuUtilization: 70
```

## Документация ресурсов

- [OculusPlatform](oculusplatform.md) — основной ресурс платформы
- [Tenant](tenant.md) — ресурс тенанта
```

---

## File 2: docs/ru/api-reference/oculusplatform.md

### Translation Template

```markdown
---
title: OculusPlatform
---

# OculusPlatform

Ресурс `OculusPlatform` определяет полную конфигурацию платформы наблюдаемости.

## Определение ресурса

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: my-platform
spec:
  # конфигурация
status:
  # статус
```

## Спецификация

### spec.namespace

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | Нет |
| По умолчанию | `"oculus"` |
| Ограничения | 1-63 символа |

Kubernetes namespace для развёртывания компонентов платформы.

**Пример:**
```yaml
spec:
  namespace: observability
```

---

### spec.useDynamicGeneration

| Свойство | Значение |
|----------|----------|
| Тип | `boolean` |
| Обязательно | Нет |
| По умолчанию | `true` |

Использовать динамическую генерацию манифестов из CRD спецификации.

---

### spec.multitenancy

Конфигурация мультитенантности.

#### spec.multitenancy.enabled

| Свойство | Значение |
|----------|----------|
| Тип | `boolean` |
| По умолчанию | `true` |

Включить поддержку мультитенантности.

#### spec.multitenancy.tenantHeader

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| По умолчанию | `"X-Scope-OrgID"` |

Имя HTTP заголовка для идентификации тенанта.

---

### spec.storage

Конфигурация хранилища платформы.

#### spec.storage.s3.endpoint

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | **Да** |

URL S3 endpoint.

**Примеры:**
```yaml
# AWS S3
endpoint: https://s3.amazonaws.com

# MinIO
endpoint: http://minio.minio.svc.cluster.local:9000
```

#### spec.storage.s3.region

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| По умолчанию | `"us-east-1"` |

Регион S3.

#### spec.storage.s3.bucketName

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | Нет |

Имя бакета по умолчанию для всех компонентов.

#### spec.storage.s3.forcePathStyle

| Свойство | Значение |
|----------|----------|
| Тип | `boolean` |
| По умолчанию | `false` |

Использовать path-style адресацию. Требуется для MinIO.

---

### spec.mimir

Конфигурация Mimir.

#### spec.mimir.enabled

| Свойство | Значение |
|----------|----------|
| Тип | `boolean` |
| По умолчанию | `true` |

#### spec.mimir.replicas

| Свойство | Значение |
|----------|----------|
| Тип | `integer` |
| По умолчанию | `3` |
| Минимум | `1` |
| Максимум | `10` |

[Continue for other components: loki, tempo, grafana, gateway, minio, consul...]

---

## Статус

### status.phase

Возможные значения:

| Значение | Описание |
|----------|----------|
| `Pending` | Ресурс создан, развёртывание начинается |
| `Deploying` | Компоненты развёртываются |
| `Running` | Все компоненты работают |
| `Degraded` | Некоторые компоненты неработоспособны |
| `Error` | Ошибка развёртывания |

### status.components

Словарь статусов компонентов.

### status.message

Человекочитаемое сообщение о статусе.

---

## Примеры

### Минимальный пример

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: minimal
spec:
  storage:
    s3:
      endpoint: http://minio.minio.svc.cluster.local:9000
```

### Production пример

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: production
spec:
  namespace: observability
  
  multitenancy:
    enabled: true
    authEnabled: true
  
  storage:
    s3:
      endpoint: https://s3.amazonaws.com
      region: us-west-2
      components:
        mimir:
          bucket: prod-mimir-data
        loki:
          bucket: prod-loki-data
        tempo:
          bucket: prod-tempo-data
  
  mimir:
    enabled: true
    replicas: 5
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 10
```
```

---

## File 3: docs/ru/api-reference/tenant.md

### Translation Template

```markdown
---
title: Tenant
---

# Tenant

Ресурс `Tenant` определяет тенанта в мультитенантной платформе.

## Определение ресурса

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: my-tenant
spec:
  tenantId: my-tenant
```

## Спецификация

### spec.tenantId

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | **Да** |
| Ограничения | 1-63 символа, alphanumeric, `-`, `_` |

Уникальный идентификатор тенанта.

### spec.description

| Свойство | Значение |
|----------|----------|
| Тип | `string` |
| Обязательно | Нет |

Описание тенанта.

### spec.limits

| Свойство | Значение |
|----------|----------|
| Тип | `object` |
| Обязательно | Нет |

Лимиты ресурсов для тенанта.

## Статус

### status.phase

| Значение | Описание |
|----------|----------|
| `Pending` | Тенант создаётся |
| `Active` | Тенант активен |
| `Error` | Ошибка |

## Пример

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: team-a
  namespace: oculus
spec:
  tenantId: team-a
  description: "Тенант команды A"
  limits:
    maxSeries: 1000000
```
```

---

## Quality Checklist

- [ ] All field names in English
- [ ] All type names in English
- [ ] All YAML examples unchanged
- [ ] Property tables translated (headers only)
- [ ] Descriptions translated
- [ ] Internal links work

## Next Stage

Proceed to `09_review_and_qa.md` for final review.


