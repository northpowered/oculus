---
title: MinIO
---

# MinIO

MinIO — это S3-совместимое объектное хранилище для локальной разработки и тестирования.

## Обзор

!!! warning "Предупреждение"
    MinIO рекомендуется только для разработки и тестирования.
    Для production используйте AWS S3 или другое managed решение.

MinIO обеспечивает:

- **S3 API совместимость** — работает со всеми компонентами Oculus
- **Простота настройки** — быстрый старт для разработки
- **Web интерфейс** — управление бакетами через браузер

## Конфигурация

```yaml
spec:
  minio:
    enabled: true
    replicas: 1
    version: "RELEASE.2024-01-16T16-07-38Z"
```

## Персистентность

Для сохранения данных между перезапусками:

```yaml
spec:
  minio:
    persistence:
      enabled: true
      size: "50Gi"
      storageClass: "standard"
```

## Автоматическое создание бакетов

```yaml
spec:
  minio:
    autoCreateBuckets: true
```

Будут созданы бакеты для всех включённых компонентов.

## Доступ к консоли

```bash
kubectl port-forward -n oculus svc/minio 9001:9001
```

Откройте http://localhost:9001
- Логин: `minioadmin`
- Пароль: `minioadmin`


