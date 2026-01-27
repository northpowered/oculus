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


