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


