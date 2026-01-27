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


