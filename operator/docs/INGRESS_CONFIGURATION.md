# Ingress Configuration Guide

## Overview

The Oculus operator can automatically create and manage Kubernetes Ingress resources for external access to:
- **Gateway**: For external agent connections (Alloy, Prometheus, etc.) and API access
- **Grafana**: For web UI access via browser

## Prerequisites

Before configuring ingress:

1. **Ingress Controller Installed**: Your cluster must have an ingress controller installed:
   - NGINX Ingress Controller (recommended)
   - Traefik Ingress Controller
   - Other compatible controllers

2. **TLS Certificates**: If using TLS (recommended), create TLS secrets before deploying:
   ```bash
   kubectl create secret tls gateway-tls \
     --cert=path/to/cert.pem \
     --key=path/to/key.pem \
     -n oculus
   ```

3. **DNS Configuration**: Ensure DNS points to your ingress controller's external IP

## Gateway Ingress Configuration

### Basic Configuration

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-platform
  namespace: oculus
spec:
  gateway:
    enabled: true
    ingress:
      enabled: true                      # Enable ingress
      host: gateway.oculus.example.com   # Hostname (required)
      className: nginx                   # Ingress class (default: nginx)
```

### With TLS

```yaml
spec:
  gateway:
    ingress:
      enabled: true
      host: gateway.oculus.example.com
      className: nginx
      tls:
        enabled: true                    # Enable TLS
        secretName: gateway-tls-secret   # TLS secret name
```

### With Custom Annotations (NGINX)

```yaml
spec:
  gateway:
    ingress:
      enabled: true
      host: gateway.oculus.example.com
      className: nginx
      annotations:
        nginx.ingress.kubernetes.io/proxy-body-size: "100m"
        nginx.ingress.kubernetes.io/proxy-read-timeout: "300"
        nginx.ingress.kubernetes.io/proxy-send-timeout: "300"
        cert-manager.io/cluster-issuer: "letsencrypt-prod"
```

### With Path Prefix

```yaml
spec:
  gateway:
    ingress:
      enabled: true
      host: oculus.example.com
      pathPrefix: /api                   # Gateway at /api/*
      className: nginx
```

## Grafana Ingress Configuration

### Basic Configuration (Root Path)

```yaml
spec:
  grafana:
    enabled: true
    ingress:
      enabled: true
      host: grafana.oculus.example.com
      className: nginx
      tls:
        enabled: true
        secretName: grafana-tls-secret
```

### Subpath Deployment

Deploy Grafana under a path prefix (e.g., `https://oculus.example.com/grafana`):

```yaml
spec:
  grafana:
    ingress:
      enabled: true
      host: oculus.example.com
      pathPrefix: /grafana              # Grafana at /grafana/*
      className: nginx
      tls:
        enabled: true
        secretName: oculus-tls
```

**Important**: When using `pathPrefix`, the operator automatically configures Grafana with:
- `root_url = https://oculus.example.com/grafana`
- `serve_from_sub_path = true`

For NGINX ingress, path rewriting annotations are added automatically.

## Configuration Parameters

### Common Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `enabled` | bool | `false` | Enable ingress creation |
| `host` | string | - | Hostname for ingress (required if enabled) |
| `className` | string | `"nginx"` | Ingress class name |
| `pathPrefix` | string | `""` | Optional path prefix (must start with `/`, no trailing `/`) |
| `pathType` | string | `"Prefix"` | Path type: `Prefix`, `Exact`, or `ImplementationSpecific` |
| `annotations` | object | `{}` | Custom annotations |
| `labels` | object | `{}` | Custom labels |

### TLS Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `tls.enabled` | bool | `true` | Enable TLS |
| `tls.secretName` | string | - | Name of TLS secret |

## Ingress Controller Specific Configuration

### NGINX Ingress Controller

**Recommended Annotations for Gateway**:
```yaml
annotations:
  # Large payloads for metrics ingestion
  nginx.ingress.kubernetes.io/proxy-body-size: "100m"
  
  # Long timeouts for queries
  nginx.ingress.kubernetes.io/proxy-read-timeout: "300"
  nginx.ingress.kubernetes.io/proxy-send-timeout: "300"
  
  # WebSocket support
  nginx.ingress.kubernetes.io/websocket-services: "oculus-gateway"
  
  # SSL redirect
  nginx.ingress.kubernetes.io/ssl-redirect: "true"
  
  # cert-manager (optional)
  cert-manager.io/cluster-issuer: "letsencrypt-prod"
```

**Subpath Path Rewriting** (Grafana):
The operator automatically adds these for NGINX + subpath:
```yaml
annotations:
  nginx.ingress.kubernetes.io/rewrite-target: "/$2"
  nginx.ingress.kubernetes.io/configuration-snippet: |
    rewrite ^(/grafana)$ $1/ redirect;
```

### Traefik Ingress Controller

```yaml
spec:
  gateway:
    ingress:
      enabled: true
      host: gateway.example.com
      className: traefik
      annotations:
        traefik.ingress.kubernetes.io/router.entrypoints: "websecure"
        traefik.ingress.kubernetes.io/router.tls: "true"
```

For subpath with Traefik, you may need to create middleware resources separately.

## Complete Example

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-platform
  namespace: oculus
spec:
  storage:
    s3:
      endpoint: "http://minio.oculus.svc:9000"
      bucketName: "oculus"
      accessKeyId: "minioadmin"
      secretAccessKey: "minioadmin"
  
  # Gateway with ingress
  gateway:
    enabled: true
    replicas: 3
    ingress:
      enabled: true
      host: gateway.oculus.example.com
      className: nginx
      tls:
        enabled: true
        secretName: gateway-tls
      annotations:
        nginx.ingress.kubernetes.io/proxy-body-size: "100m"
        nginx.ingress.kubernetes.io/proxy-read-timeout: "300"
        cert-manager.io/cluster-issuer: "letsencrypt-prod"
      labels:
        monitoring: "enabled"
        environment: "production"
  
  # Grafana with subpath ingress
  grafana:
    enabled: true
    replicas: 2
    ingress:
      enabled: true
      host: oculus.example.com
      pathPrefix: /grafana
      className: nginx
      tls:
        enabled: true
        secretName: oculus-tls
      annotations:
        cert-manager.io/cluster-issuer: "letsencrypt-prod"
      labels:
        monitoring: "enabled"
```

## Best Practices

1. **Use TLS**: Always enable TLS in production
2. **cert-manager**: Use cert-manager for automatic certificate management
3. **Separate Hosts**: Use separate hosts for gateway and grafana in production
4. **Path Prefixes**: Only use path prefixes if sharing hostnames is required
5. **Timeouts**: Configure appropriate timeouts for gateway (long-running queries)
6. **Body Size**: Increase body size limits for bulk metric ingestion
7. **Labels**: Add labels for monitoring and organization

## Testing Ingress

After applying the configuration:

```bash
# Check ingress resources
kubectl get ingress -n oculus

# Describe ingress
kubectl describe ingress oculus-gateway-ingress -n oculus

# Test access (after DNS is configured)
curl -k https://gateway.oculus.example.com/ready
curl -k https://oculus.example.com/grafana/
```

## See Also

- [Ingress Troubleshooting Guide](INGRESS_TROUBLESHOOTING.md)
- [Kubernetes Ingress Documentation](https://kubernetes.io/docs/concepts/services-networking/ingress/)
- [NGINX Ingress Controller](https://kubernetes.github.io/ingress-nginx/)
- [Traefik Documentation](https://doc.traefik.io/traefik/)

