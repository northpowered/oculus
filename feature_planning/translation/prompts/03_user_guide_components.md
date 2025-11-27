# Stage 3: Translate User Guide Component Pages

## Objective

Translate all component documentation pages: index overview and individual component pages for Mimir, Loki, Tempo, Grafana, Gateway, and MinIO.

## Files to Translate

| Source (English) | Target (Russian) |
|------------------|------------------|
| `docs/user-guide/components/index.md` | `docs/ru/user-guide/components/index.md` |
| `docs/user-guide/components/mimir.md` | `docs/ru/user-guide/components/mimir.md` |
| `docs/user-guide/components/loki.md` | `docs/ru/user-guide/components/loki.md` |
| `docs/user-guide/components/tempo.md` | `docs/ru/user-guide/components/tempo.md` |
| `docs/user-guide/components/grafana.md` | `docs/ru/user-guide/components/grafana.md` |
| `docs/user-guide/components/gateway.md` | `docs/ru/user-guide/components/gateway.md` |
| `docs/user-guide/components/minio.md` | `docs/ru/user-guide/components/minio.md` |

## Prerequisites

- Stages 1-2 completed
- Review `TERMINOLOGY.md` for standard translations

## Important: Component Names

**Keep all component names in English:**
- Mimir (NOT "Мимир")
- Loki (NOT "Локи")
- Tempo (NOT "Темпо")
- Grafana (NOT "Графана")
- Gateway / Oculus Gateway
- MinIO

## Translation Guidelines

### Key Terms for This Stage

| English | Russian |
|---------|---------|
| Component | Компонент |
| Metrics | Метрики |
| Logs | Логи |
| Traces | Трейсы |
| Long-term storage | Долгосрочное хранилище |
| Querying | Запросы / Выполнение запросов |
| Scalability | Масштабируемость |
| Microservices | Микросервисы |
| Distributor | Distributor (keep English) |
| Ingester | Ingester (keep English) |
| Querier | Querier (keep English) |
| Compactor | Compactor (keep English) |

### Microservice Names

**Keep ALL microservice names in English:**
- distributor
- ingester
- querier
- query-frontend
- compactor
- store-gateway

---

## File 1: docs/ru/user-guide/components/index.md

### Translation Template

```markdown
---
title: Компоненты
---

# Компоненты Oculus

Oculus включает несколько компонентов для сбора, хранения и визуализации данных наблюдаемости.

## Обзор компонентов

| Компонент | Назначение | Данные |
|-----------|------------|--------|
| Mimir | Хранилище метрик | Prometheus метрики |
| Loki | Хранилище логов | Логи приложений |
| Tempo | Хранилище трейсов | Распределённые трейсы |
| Grafana | Визуализация | Дашборды и алерты |
| Gateway | API шлюз | Входящий трафик |
| MinIO | S3 хранилище | Объекты данных |

## Архитектура взаимодействия

```mermaid
graph LR
    A[Alloy Agent] --> B[Gateway]
    B --> C[Mimir]
    B --> D[Loki]
    B --> E[Tempo]
    C --> F[Grafana]
    D --> F
    E --> F
```

## Выбор компонентов

### Для метрик

Используйте **Mimir** для:
- Долгосрочного хранения Prometheus метрик
- Высоконагруженных систем
- Мультитенантных окружений

### Для логов

Используйте **Loki** для:
- Агрегации логов приложений
- Поиска по меткам
- Корреляции с метриками

### Для трейсов

Используйте **Tempo** для:
- Распределённой трассировки
- Анализа производительности
- Поиска узких мест

## Документация по компонентам

- [Mimir](mimir.md) — масштабируемое хранилище метрик
- [Loki](loki.md) — система агрегации логов
- [Tempo](tempo.md) — бэкенд распределённой трассировки
- [Grafana](grafana.md) — визуализация и дашборды
- [Gateway](gateway.md) — API шлюз на базе Traefik
- [MinIO](minio.md) — S3-совместимое хранилище
```

---

## File 2: docs/ru/user-guide/components/mimir.md

### Section Templates

#### Introduction

**Russian:**
```markdown
---
title: Mimir
---

# Grafana Mimir

Grafana Mimir — это масштабируемое решение для долгосрочного хранения Prometheus метрик.

## Обзор

Mimir обеспечивает:

- **Долгосрочное хранение** — хранение метрик годами
- **Высокую доступность** — репликация данных
- **Горизонтальное масштабирование** — добавление реплик по мере роста
- **Мультитенантность** — изоляция данных между тенантами
```

#### Configuration Section

**Russian:**
```markdown
## Конфигурация

### Базовая конфигурация

```yaml
spec:
  mimir:
    enabled: true
    replicas: 3
    version: "2.15.0"
```

### Настройка ресурсов

```yaml
spec:
  mimir:
    resources:
      requests:
        cpu: "500m"
        memory: "1Gi"
      limits:
        cpu: "2"
        memory: "4Gi"
```
```

#### Microservices Section

**Russian:**
```markdown
## Микросервисы

Mimir работает в режиме микросервисов:

| Микросервис | Назначение |
|-------------|------------|
| distributor | Приём входящих метрик |
| ingester | Запись в долгосрочное хранилище |
| querier | Выполнение запросов |
| query-frontend | Кэширование и распределение запросов |
| store-gateway | Доступ к данным в S3 |
| compactor | Сжатие и дедупликация блоков |
```

#### Scaling Section

**Russian:**
```markdown
## Масштабирование

### Рекомендации по масштабированию

| Нагрузка | distributor | ingester | querier |
|----------|-------------|----------|---------|
| Малая (<100k series) | 2 | 3 | 2 |
| Средняя (<1M series) | 3 | 5 | 3 |
| Высокая (>1M series) | 5+ | 10+ | 5+ |

### Настройка HPA

```yaml
spec:
  mimir:
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 10
      targetCpuUtilization: 70
```
```

---

## File 3: docs/ru/user-guide/components/loki.md

### Key Sections

```markdown
---
title: Loki
---

# Grafana Loki

Grafana Loki — это горизонтально масштабируемая система агрегации логов.

## Обзор

Loki отличается от традиционных систем логирования:

- **Индексация только по меткам** — не индексирует содержимое логов
- **Экономичность** — низкие требования к хранилищу
- **Интеграция с Grafana** — единый интерфейс для метрик и логов
- **LogQL** — мощный язык запросов

## Конфигурация

```yaml
spec:
  loki:
    enabled: true
    replicas: 3
    version: "2.9.0"
```

## Микросервисы

| Микросервис | Назначение |
|-------------|------------|
| distributor | Приём входящих логов |
| ingester | Запись чанков логов |
| querier | Выполнение LogQL запросов |
| query-frontend | Кэширование запросов |
| compactor | Сжатие индексов |
```

---

## File 4: docs/ru/user-guide/components/tempo.md

### Key Sections

```markdown
---
title: Tempo
---

# Grafana Tempo

Grafana Tempo — это масштабируемый бэкенд для распределённой трассировки.

## Обзор

Tempo обеспечивает:

- **Поддержку множества форматов** — OpenTelemetry, Jaeger, Zipkin
- **Экономичное хранение** — только объектное хранилище
- **Интеграция с Grafana** — корреляция с метриками и логами
- **Высокая масштабируемость** — обработка миллионов спанов

## Конфигурация

```yaml
spec:
  tempo:
    enabled: true
    replicas: 3
    version: "2.3.0"
```

## Поддерживаемые протоколы

| Протокол | Порт | Описание |
|----------|------|----------|
| OTLP gRPC | 4317 | OpenTelemetry gRPC |
| OTLP HTTP | 4318 | OpenTelemetry HTTP |
| Jaeger | 14268 | Jaeger Thrift |
| Zipkin | 9411 | Zipkin JSON |
```

---

## File 5: docs/ru/user-guide/components/grafana.md

### Key Sections

```markdown
---
title: Grafana
---

# Grafana

Grafana — это платформа для визуализации и мониторинга.

## Обзор

В составе Oculus Grafana предоставляет:

- **Единый интерфейс** — метрики, логи и трейсы в одном месте
- **Предустановленные источники данных** — Mimir, Loki, Tempo настроены автоматически
- **Дашборды** — готовые панели мониторинга
- **Алертинг** — оповещения на основе данных

## Конфигурация

```yaml
spec:
  grafana:
    enabled: true
    replicas: 2
    version: "10.2.0"
```

## Доступ к интерфейсу

### Port Forward

```bash
kubectl port-forward -n oculus svc/grafana 3000:3000
```

Откройте http://localhost:3000

### Через Ingress

```yaml
spec:
  grafana:
    ingress:
      enabled: true
      host: grafana.example.com
      className: nginx
      tls:
        enabled: true
        secretName: grafana-tls
```
```

---

## File 6: docs/ru/user-guide/components/gateway.md

### Key Sections

```markdown
---
title: Gateway
---

# Oculus Gateway

Oculus Gateway — это API шлюз на базе Traefik для маршрутизации входящего трафика.

## Обзор

Gateway обеспечивает:

- **Единая точка входа** — все данные через один эндпоинт
- **mTLS** — взаимная аутентификация для агентов
- **Маршрутизация** — автоматическое направление к нужным компонентам
- **Rate Limiting** — ограничение частоты запросов
- **Метрики** — Prometheus метрики шлюза

## Конфигурация

```yaml
spec:
  gateway:
    enabled: true
    replicas: 3
    version: "3.0"
```

## mTLS Конфигурация

Для безопасного подключения Alloy агентов:

```yaml
spec:
  gateway:
    mtls:
      enabled: true
      caSecretName: oculus-ca
      serverCertSecretName: oculus-server-cert
      clientAuth: RequireAndVerifyClientCert
```

## Ingress Конфигурация

```yaml
spec:
  gateway:
    ingress:
      enabled: true
      host: oculus.example.com
      className: nginx
```
```

---

## File 7: docs/ru/user-guide/components/minio.md

### Key Sections

```markdown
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
```

---

## Quality Checklist

After translating all files:

- [ ] All component names in English (Mimir, Loki, etc.)
- [ ] All microservice names in English (distributor, ingester, etc.)
- [ ] All YAML examples unchanged
- [ ] Field names in English
- [ ] Admonitions have Russian titles
- [ ] Diagrams render correctly
- [ ] Internal links work

## Validation

```bash
cd operator/docs
mkdocs build --strict
mkdocs serve
```

Check each component page renders correctly.

## Next Stage

Proceed to `04_user_guide_advanced.md` for advanced user topics.


