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

## Поддерживаемые хранилища {#supported-storage}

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

