# Oculus Gateway

## Overview

The Oculus Gateway is a Traefik-based API gateway that provides a unified entrypoint for all observability data flowing into the Oculus platform. It acts as a reverse proxy and load balancer, routing metrics, logs, and traces to the appropriate backend components (Mimir, Loki, and Tempo).

### Key Features

- **Unified Entrypoint**: Single point of entry for all observability data
- **Intelligent Routing**: Component-aware routing with path-based rules
- **mTLS Support**: Mutual TLS authentication for secure agent communication
- **Horizontal Scaling**: Auto-scaling with Horizontal Pod Autoscaler (HPA)
- **Rate Limiting**: Protect backends from overload
- **CORS Support**: Enable cross-origin requests for web applications
- **Metrics Exposure**: Prometheus metrics for monitoring gateway performance
- **Health Checks**: Backend health monitoring and automatic failover

## Architecture

The gateway sits at the edge of the Oculus platform and serves as the central ingestion point:

```
External Clients/Agents
         ↓
    Oculus Gateway (Traefik)
         ↓
    ┌────┴────┬────────┬────────┐
    ↓         ↓        ↓        ↓
  Mimir     Loki    Tempo   Grafana
```

### Component Responsibilities

1. **TLS Termination**: Handles TLS/mTLS for external connections
2. **Request Routing**: Routes requests based on path prefix to appropriate backends
3. **Load Balancing**: Distributes traffic across backend replicas
4. **Middleware Processing**: Applies compression, rate limiting, CORS, and authentication
5. **Health Monitoring**: Tracks backend health and removes unhealthy endpoints

### Integration Points

- **Mimir**: Routes `/api/v1/push` (write) and `/prometheus/*` (query) to Mimir
- **Loki**: Routes `/loki/api/v1/push` (write) and `/loki/*` (query) to Loki
- **Tempo**: Routes `/tempo/api/push` (write) and `/tempo/*` (query) to Tempo
- **Alloy Agents**: Primary clients using gateway for data ingestion

## Configuration

### Basic Configuration

Minimal configuration to enable the gateway:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-basic
spec:
  storage:
    s3:
      endpoint: http://minio.oculus.svc.cluster.local:9000
      bucketName: oculus-data
  gateway:
    enabled: true
    replicas: 3
```

### Advanced Configuration

Complete configuration with all available options:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-advanced
spec:
  storage:
    s3:
      endpoint: s3.amazonaws.com
      bucketName: oculus-prod
  gateway:
    # Basic settings
    enabled: true
    replicas: 5
    version: "3.0"
    
    # Resource allocation
    resources:
      requests:
        cpu: 1000m
        memory: 1Gi
      limits:
        cpu: 4000m
        memory: 2Gi
    
    # Horizontal Pod Autoscaler
    hpa:
      enabled: true
      minReplicas: 5
      maxReplicas: 20
      targetCpuUtilization: 60
      targetMemoryUtilization: 70
    
    # Ingress configuration
    ingress:
      enabled: true
      className: nginx
      host: oculus.company.com
      tls:
        enabled: true
        secretName: oculus-tls
      annotations:
        cert-manager.io/cluster-issuer: letsencrypt-prod
        nginx.ingress.kubernetes.io/ssl-redirect: "true"
    
    # mTLS configuration
    mtls:
      enabled: true
      caSecretName: oculus-ca
      serverCertSecretName: oculus-server-cert
      clientAuth: RequireAndVerifyClientCert
    
    # Routing configuration
    routing:
      enableCompression: true
      enableAccessLog: true
      stripPrefixMiddleware: true
      rateLimit:
        enabled: true
        average: 1000
        burst: 500
        period: 1s
      cors:
        enabled: true
        allowOrigins:
          - https://grafana.company.com
        allowMethods:
          - GET
          - POST
        allowHeaders:
          - Content-Type
          - Authorization
          - X-Scope-OrgID
        allowCredentials: true
        maxAge: 3600
      timeouts:
        read: 30s
        write: 30s
        idle: 120s
    
    # Service configuration
    service:
      type: LoadBalancer
      externalTrafficPolicy: Local
      annotations:
        service.beta.kubernetes.io/aws-load-balancer-type: nlb
    
    # Health check configuration
    healthCheck:
      enabled: true
      path: /health
      interval: 10s
      timeout: 5s
```

## Configuration Reference

### Gateway Specification

#### Basic Options

- **`enabled`** (boolean, default: `true`)  
  Enable or disable the gateway component. When disabled, no gateway resources are created.

- **`replicas`** (integer, default: `3`)  
  Number of gateway pod replicas. Minimum recommended: 3 for high availability.

- **`version`** (string, default: `"3.0"`)  
  Traefik version to use. Must be a valid Traefik container image tag.

#### Resources

Configure CPU and memory resources for gateway pods:

```yaml
resources:
  requests:
    cpu: 500m      # Minimum CPU allocation
    memory: 512Mi  # Minimum memory allocation
  limits:
    cpu: 2000m     # Maximum CPU allocation
    memory: 1Gi    # Maximum memory allocation
```

**Recommendations**:
- Development: requests `500m/512Mi`, limits `1000m/1Gi`
- Production: requests `1000m/1Gi`, limits `4000m/2Gi`
- High-traffic: requests `2000m/2Gi`, limits `8000m/4Gi`

#### HPA (Horizontal Pod Autoscaler)

Automatic scaling based on resource utilization:

```yaml
hpa:
  enabled: true
  minReplicas: 3        # Minimum number of pods
  maxReplicas: 10       # Maximum number of pods
  targetCpuUtilization: 70        # Target CPU percentage
  targetMemoryUtilization: 80     # Target memory percentage
```

**Best Practices**:
- Set `minReplicas` to at least 3 for high availability
- Keep `targetCpuUtilization` between 60-80%
- Monitor scaling events to tune thresholds

#### Ingress

Expose gateway through Kubernetes Ingress:

```yaml
ingress:
  enabled: true
  className: nginx              # Ingress controller class
  host: oculus.company.com      # Hostname for ingress
  tls:
    enabled: true
    secretName: oculus-tls      # TLS certificate secret
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
```

**Note**: Ingress is optional. You can also expose the gateway via LoadBalancer service.

#### mTLS (Mutual TLS)

Secure agent communication with mutual TLS authentication:

```yaml
mtls:
  enabled: true
  caSecretName: oculus-ca                    # CA certificate secret
  serverCertSecretName: oculus-server-cert   # Server certificate secret
  clientAuth: RequireAndVerifyClientCert     # Client auth mode
```

**Client Auth Modes**:
- `NoClientCert`: No client certificate required (TLS only)
- `RequestClientCert`: Request but don't verify client certificate
- `RequireAnyClientCert`: Require any client certificate
- `VerifyClientCertIfGiven`: Verify if provided
- `RequireAndVerifyClientCert`: Require and verify (recommended for production)

See [mTLS Setup Guide](GATEWAY_MTLS_SETUP.md) for detailed setup instructions.

#### Routing

Configure request routing and middleware:

```yaml
routing:
  enableCompression: true      # Enable gzip compression
  enableAccessLog: true        # Enable access logging
  stripPrefixMiddleware: true  # Strip path prefix before forwarding
  
  rateLimit:
    enabled: true
    average: 1000    # Average requests per period
    burst: 500       # Burst capacity
    period: 1s       # Time period
  
  cors:
    enabled: true
    allowOrigins:
      - https://grafana.company.com
    allowMethods:
      - GET
      - POST
    allowHeaders:
      - Content-Type
      - Authorization
    allowCredentials: true
    maxAge: 3600
  
  timeouts:
    read: 30s       # Read timeout
    write: 30s      # Write timeout
    idle: 120s      # Idle timeout
```

#### Service

Configure Kubernetes Service for the gateway:

```yaml
service:
  type: LoadBalancer               # Service type (LoadBalancer, NodePort, ClusterIP)
  externalTrafficPolicy: Local     # Traffic policy
  annotations:
    service.beta.kubernetes.io/aws-load-balancer-type: nlb
```

**Service Types**:
- **LoadBalancer**: Recommended for production, provides external IP
- **NodePort**: Exposes on node IP, useful for on-premises
- **ClusterIP**: Internal only, use with Ingress

#### Health Check

Configure backend health checking:

```yaml
healthCheck:
  enabled: true
  path: /health      # Health check path
  interval: 10s      # Check interval
  timeout: 5s        # Check timeout
```

## Usage Examples

### Example 1: Basic Setup

Minimal configuration for development/testing:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-dev
spec:
  storage:
    s3:
      endpoint: http://minio.oculus.svc.cluster.local:9000
      bucketName: oculus-dev
  gateway:
    enabled: true
    replicas: 2
```

### Example 2: Production Setup

Production-ready configuration with HPA and monitoring:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-prod
spec:
  storage:
    s3:
      endpoint: s3.amazonaws.com
      bucketName: oculus-production
  gateway:
    enabled: true
    replicas: 5
    resources:
      requests:
        cpu: 1000m
        memory: 1Gi
      limits:
        cpu: 4000m
        memory: 2Gi
    hpa:
      enabled: true
      minReplicas: 5
      maxReplicas: 20
      targetCpuUtilization: 60
    routing:
      enableCompression: true
      enableAccessLog: true
      rateLimit:
        enabled: true
        average: 2000
        burst: 1000
    service:
      type: LoadBalancer
      externalTrafficPolicy: Local
```

### Example 3: mTLS Setup

Secure configuration with mutual TLS:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-secure
spec:
  storage:
    s3:
      endpoint: s3.amazonaws.com
      bucketName: oculus-secure
  gateway:
    enabled: true
    replicas: 3
    mtls:
      enabled: true
      caSecretName: oculus-ca
      serverCertSecretName: oculus-server-cert
      clientAuth: RequireAndVerifyClientCert
    ingress:
      enabled: true
      className: nginx
      host: oculus-secure.company.com
      tls:
        enabled: true
        secretName: oculus-tls
```

### Example 4: Custom Rate Limiting

Fine-tuned rate limiting for high-traffic environments:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-high-traffic
spec:
  storage:
    s3:
      endpoint: s3.amazonaws.com
      bucketName: oculus-traffic
  gateway:
    enabled: true
    replicas: 10
    hpa:
      enabled: true
      minReplicas: 10
      maxReplicas: 50
    routing:
      enableCompression: true
      rateLimit:
        enabled: true
        average: 5000
        burst: 2500
        period: 1s
      timeouts:
        read: 60s
        write: 60s
        idle: 300s
```

## Best Practices

### Security

1. **Enable mTLS for Production**  
   Always use mutual TLS authentication for production deployments to prevent unauthorized access.

2. **Use Strong Client Authentication**  
   Set `clientAuth: RequireAndVerifyClientCert` for maximum security.

3. **Rotate Certificates Regularly**  
   Implement automated certificate rotation (e.g., using cert-manager).

4. **Enable Rate Limiting**  
   Protect backends from abuse and overload with appropriate rate limits.

5. **Restrict CORS Origins**  
   Only allow specific origins rather than using wildcards in production.

### Performance

1. **Enable Compression**  
   Reduce bandwidth usage by enabling gzip compression for responses.

2. **Tune Resource Limits**  
   Monitor actual usage and adjust CPU/memory limits accordingly.

3. **Use HPA for Auto-Scaling**  
   Enable HPA to handle traffic spikes automatically.

4. **Set Appropriate Timeouts**  
   Configure timeouts based on your workload characteristics.

5. **Use Local Traffic Policy**  
   Set `externalTrafficPolicy: Local` for LoadBalancer services to reduce latency.

### High Availability

1. **Run Multiple Replicas**  
   Always run at least 3 replicas for high availability.

2. **Configure Pod Anti-Affinity**  
   Distribute pods across different nodes (handled automatically by operator).

3. **Monitor Gateway Health**  
   Set up alerts for gateway pod failures and high error rates.

4. **Use HPA with Appropriate Minimums**  
   Set `minReplicas` high enough to handle baseline traffic during scale-down.

## Monitoring

### Metrics

The gateway exposes Prometheus metrics on port `9100`:

**Key Metrics**:
- `traefik_entrypoint_requests_total`: Total requests by entrypoint
- `traefik_entrypoint_request_duration_seconds`: Request duration histogram
- `traefik_backend_requests_total`: Backend request count
- `traefik_backend_request_duration_seconds`: Backend request duration
- `traefik_entrypoint_open_connections`: Current open connections

**Access Metrics**:
```bash
kubectl port-forward -n oculus svc/oculus-gateway-metrics 9100:9100
curl http://localhost:9100/metrics
```

### Alerts

Recommended Prometheus alerts:

```yaml
groups:
  - name: gateway
    rules:
      - alert: GatewayDown
        expr: up{job="oculus-gateway"} == 0
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Gateway is down"
      
      - alert: GatewayHighErrorRate
        expr: rate(traefik_entrypoint_requests_total{code=~"5.."}[5m]) > 0.05
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Gateway error rate above 5%"
      
      - alert: GatewayHighLatency
        expr: histogram_quantile(0.99, rate(traefik_entrypoint_request_duration_seconds_bucket[5m])) > 2
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Gateway P99 latency above 2s"
```

### Dashboards

Import the Traefik dashboard from Grafana:
- Dashboard ID: 4475 (Official Traefik Dashboard)
- Or create custom dashboards using gateway metrics

## Troubleshooting

### Quick Checks

```bash
# Check gateway pods
kubectl get pods -n oculus -l component=gateway

# View gateway logs
kubectl logs -n oculus -l component=gateway --tail=100

# Test connectivity
kubectl port-forward -n oculus svc/oculus-gateway 8080:80
curl http://localhost:8080/ping
```

### Common Issues

1. **Gateway pods not starting**: Check ConfigMap validity and image availability
2. **502 Bad Gateway errors**: Verify backend services are healthy
3. **mTLS handshake failures**: Check certificate validity and configuration
4. **High latency**: Review resource limits and backend performance

For detailed troubleshooting, see [Gateway Troubleshooting Guide](GATEWAY_TROUBLESHOOTING.md).

## See Also

- [mTLS Setup Guide](GATEWAY_MTLS_SETUP.md) - Detailed mTLS configuration
- [Troubleshooting Guide](GATEWAY_TROUBLESHOOTING.md) - Common issues and solutions
- [Architecture Documentation](../aimd/ARCHITECTURE.md) - Overall platform architecture
- [Deployment Guide](../aimd/DEPLOYMENT.md) - Deployment instructions
- [Traefik Documentation](https://doc.traefik.io/traefik/) - Official Traefik docs

