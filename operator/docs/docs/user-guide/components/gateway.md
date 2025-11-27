# Gateway

The Oculus Gateway provides a unified entry point for all telemetry data, built on Traefik.

## Overview

The Gateway acts as a reverse proxy and router, handling all incoming telemetry data and routing it to the appropriate backend (Mimir, Loki, or Tempo). It provides mTLS, multi-tenancy enforcement, and load balancing.

### Key Features

- **Unified Endpoint**: Single entry point for metrics, logs, and traces
- **Intelligent Routing**: Routes to appropriate backend based on path
- **mTLS Support**: Mutual TLS for secure communication
- **Multi-tenancy**: Validates and enforces tenant headers
- **Load Balancing**: Distributes traffic across backend replicas
- **High Availability**: Multiple replicas with automatic failover

## Configuration

### Basic Configuration

```yaml
spec:
  gateway:
    enabled: true
    replicas: 2
    version: "v3.0"
```

### Production Configuration with mTLS

```yaml
spec:
  gateway:
    enabled: true
    replicas: 3
    version: "v3.0"
    
    resources:
      requests:
        cpu: 200m
        memory: 256Mi
      limits:
        cpu: 1000m
        memory: 512Mi
    
    mtls:
      enabled: true
      clientCertSecret: gateway-client-certs
      caCertSecret: gateway-ca
    
    ingress:
      enabled: true
      className: nginx
      host: gateway.example.com
      tls:
        enabled: true
        secretName: gateway-tls
      annotations:
        nginx.ingress.kubernetes.io/backend-protocol: "HTTPS"
```

## Routing

The Gateway routes requests based on URL paths:

| Path | Backend | Purpose |
|------|---------|---------|
| `/prometheus/*` | Mimir | Metrics ingestion and queries |
| `/loki/*` | Loki | Log ingestion and queries |
| `/tempo/*` | Tempo | Trace ingestion and queries |
| `/api/prom/*` | Mimir | Alternative Prometheus API path |
| `/api/v1/push` | (auto-detect) | Auto-routing based on content |

### Routing Examples

```bash
# Metrics to Mimir
curl -X POST http://gateway.oculus.svc.cluster.local/prometheus/api/v1/push

# Logs to Loki
curl -X POST http://gateway.oculus.svc.cluster.local/loki/api/v1/push

# Traces to Tempo (gRPC)
# Connect to gateway.oculus.svc.cluster.local:4317

# Query Mimir
curl -G http://gateway.oculus.svc.cluster.local/prometheus/api/v1/query
```

## Multi-tenancy

The Gateway enforces multi-tenancy using HTTP headers:

### Tenant Header

Default header: `X-Scope-OrgID`

```bash
# Send data for tenant "production"
curl -X POST http://gateway.oculus.svc.cluster.local/prometheus/api/v1/push \
  -H "X-Scope-OrgID: production" \
  -d @metrics.json
```

### Configuration

```yaml
spec:
  multitenancy:
    enabled: true
    tenantHeader: X-Scope-OrgID
    defaultTenant: default
    authEnabled: true
```

!!! warning "Tenant Validation"
    When `authEnabled: true`, the Gateway validates that the tenant exists
    before accepting data.

## mTLS Configuration

### Generate Certificates

```bash
# Generate CA certificate
openssl req -x509 -newkey rsa:4096 -days 365 -nodes \
  -keyout ca-key.pem -out ca-cert.pem \
  -subj "/CN=Oculus CA"

# Generate server certificate
openssl req -newkey rsa:4096 -nodes \
  -keyout server-key.pem -out server-req.pem \
  -subj "/CN=gateway.oculus.svc.cluster.local"

openssl x509 -req -in server-req.pem -days 365 \
  -CA ca-cert.pem -CAkey ca-key.pem -CAcreateserial \
  -out server-cert.pem

# Generate client certificate
openssl req -newkey rsa:4096 -nodes \
  -keyout client-key.pem -out client-req.pem \
  -subj "/CN=Oculus Client"

openssl x509 -req -in client-req.pem -days 365 \
  -CA ca-cert.pem -CAkey ca-key.pem -CAcreateserial \
  -out client-cert.pem
```

### Create Kubernetes Secrets

```bash
# CA certificate
kubectl create secret generic gateway-ca \
  -n oculus \
  --from-file=ca.crt=ca-cert.pem

# Client certificates
kubectl create secret tls gateway-client-certs \
  -n oculus \
  --cert=client-cert.pem \
  --key=client-key.pem
```

### Enable mTLS

```yaml
spec:
  gateway:
    mtls:
      enabled: true
      clientCertSecret: gateway-client-certs
      caCertSecret: gateway-ca
```

### Use Client Certificates

```bash
# With curl
curl --cert client-cert.pem --key client-key.pem \
  --cacert ca-cert.pem \
  https://gateway.example.com/prometheus/api/v1/push

# With Prometheus remote_write
remote_write:
  - url: https://gateway.example.com/prometheus/api/v1/push
    tls_config:
      ca_file: /path/to/ca-cert.pem
      cert_file: /path/to/client-cert.pem
      key_file: /path/to/client-key.pem
```

## Ingress Configuration

### Basic Ingress

```yaml
spec:
  gateway:
    ingress:
      enabled: true
      className: nginx
      host: gateway.example.com
```

### Ingress with TLS

```yaml
spec:
  gateway:
    ingress:
      enabled: true
      className: nginx
      host: gateway.example.com
      pathPrefix: ""
      pathType: Prefix
      tls:
        enabled: true
        secretName: gateway-tls
      annotations:
        cert-manager.io/cluster-issuer: letsencrypt-prod
```

### Custom Path Prefix

```yaml
spec:
  gateway:
    ingress:
      enabled: true
      className: nginx
      host: example.com
      pathPrefix: /oculus
```

Access endpoints at:
- https://example.com/oculus/prometheus/...
- https://example.com/oculus/loki/...
- https://example.com/oculus/tempo/...

## Load Balancing

The Gateway automatically load balances across backend replicas:

```yaml
spec:
  gateway:
    replicas: 3  # Multiple gateway replicas
  
  mimir:
    replicas: 5  # Load balanced by gateway
```

### Health Checks

Gateway performs health checks on backends:
- **Readiness checks**: Only routes to ready pods
- **Liveness checks**: Removes unhealthy pods
- **Automatic failover**: Reroutes on failure

## Monitoring

### Gateway Metrics

```promql
# Request rate
rate(traefik_service_requests_total[5m])

# Request duration
histogram_quantile(0.99, 
  rate(traefik_service_request_duration_seconds_bucket[5m])
)

# Error rate
rate(traefik_service_requests_total{code=~"5.."}[5m])

# Backend status
traefik_service_server_up
```

### Gateway Logs

```bash
# View gateway logs
kubectl logs -n oculus -l app=gateway --tail=100

# Follow logs
kubectl logs -n oculus -l app=gateway -f
```

## Troubleshooting

### Connection Refused

**Check gateway status**:
```bash
kubectl get pods -n oculus -l app=gateway
kubectl describe pod -n oculus -l app=gateway
```

**Check service**:
```bash
kubectl get svc -n oculus gateway
```

### mTLS Errors

**Verify certificates**:
```bash
# Check certificate expiration
kubectl get secret -n oculus gateway-client-certs -o json | \
  jq -r '.data."tls.crt"' | base64 -d | \
  openssl x509 -noout -dates
```

**Test without mTLS**:
```bash
# Temporarily disable mTLS for testing
kubectl edit oculusplatform <name>
# Set mtls.enabled: false
```

### Routing Issues

**Check Traefik configuration**:
```bash
# View Traefik dashboard (if enabled)
kubectl port-forward -n oculus svc/gateway 8080:8080
# Open http://localhost:8080/dashboard/
```

### High Latency

**Check backend health**:
```bash
# Check if backends are responding slowly
kubectl top pods -n oculus
```

**Scale gateway**:
```yaml
spec:
  gateway:
    replicas: 5  # Increase replicas
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 10
```

## Best Practices

### Security

1. **Enable mTLS**: Always use mTLS in production
2. **Rotate certificates**: Regular certificate rotation
3. **Use secrets**: Never hardcode credentials
4. **Network policies**: Restrict traffic to gateway

### High Availability

1. **Multiple replicas**: Run at least 2-3 replicas
2. **Pod anti-affinity**: Spread across nodes
3. **Health checks**: Ensure proper health check configuration
4. **Resource limits**: Set appropriate limits

### Performance

1. **Connection pooling**: Reuse connections to backends
2. **Timeout configuration**: Set appropriate timeouts
3. **Rate limiting**: Implement rate limiting if needed
4. **Caching**: Enable caching for queries

## Advanced Configuration

### Custom Annotations

```yaml
spec:
  gateway:
    ingress:
      annotations:
        nginx.ingress.kubernetes.io/rate-limit: "100"
        nginx.ingress.kubernetes.io/proxy-body-size: "100m"
        nginx.ingress.kubernetes.io/proxy-read-timeout: "300"
```

### Multiple Ingress Paths

```yaml
spec:
  gateway:
    ingress:
      enabled: true
      className: nginx
      host: gateway.example.com
      annotations:
        nginx.ingress.kubernetes.io/rewrite-target: /$2
```

## Next Steps

- :material-chart-line: [Send metrics to Mimir](mimir.md)
- :material-text-box: [Send logs to Loki](loki.md)
- :material-graphql: [Send traces to Tempo](tempo.md)
- :material-account-multiple: [Configure multi-tenancy](../multitenancy.md)

