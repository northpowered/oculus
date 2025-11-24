# Oculus Gateway Architecture

## Overview

The Oculus Gateway is a Traefik-based reverse proxy that serves as the unified entrypoint for all external traffic to the Oculus observability platform. It provides intelligent routing, load balancing, TLS termination, and mTLS support for secure agent connections.

## System Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         External World                          │
│  ┌──────────────┐              ┌─────────────────────┐          │
│  │ Alloy Agents │              │  Grafana / Clients  │          │
│  └──────┬───────┘              └──────────┬──────────┘          │
│         │ mTLS                             │ TLS                 │
└─────────┼──────────────────────────────────┼─────────────────────┘
          │                                  │
          │                                  │
┌─────────┼──────────────────────────────────┼─────────────────────┐
│         │         Kubernetes Cluster       │                     │
│         │                                  │                     │
│  ┌──────▼──────────────────────────────────▼──────────────┐     │
│  │              Kubernetes Ingress                         │     │
│  │         (nginx/traefik/other ingress controller)        │     │
│  └──────┬──────────────────────────────────┬──────────────┘     │
│         │                                  │                     │
│  ┌──────▼──────────────────────────────────▼──────────────┐     │
│  │             Oculus Gateway Service                      │     │
│  │                  (LoadBalancer)                         │     │
│  └──────┬──────────────────────────────────────────────────┘     │
│         │                                                        │
│  ┌──────▼─────────────────────────────────────────────────┐     │
│  │           Oculus Gateway Deployment                     │     │
│  │            (Traefik Pods - HPA enabled)                 │     │
│  │  ┌────────┐  ┌────────┐  ┌────────┐                    │     │
│  │  │  Pod 1 │  │  Pod 2 │  │  Pod 3 │                    │     │
│  │  └────────┘  └────────┘  └────────┘                    │     │
│  └──────┬─────────────────────────────────────────────────┘     │
│         │                                                        │
│         │ Dynamic Routing & Load Balancing                      │
│         │                                                        │
│  ┌──────┴──────────┬───────────────┬──────────────┐            │
│  │                 │               │               │            │
│  ▼                 ▼               ▼               ▼            │
│ ┌─────────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐    │
│ │   Mimir     │ │   Loki   │ │  Tempo   │ │   Grafana    │    │
│ │ (Services)  │ │(Services)│ │(Services)│ │  (Service)   │    │
│ └─────────────┘ └──────────┘ └──────────┘ └──────────────┘    │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## Component Design

### 1. Gateway Pods (Traefik)

Each gateway pod consists of:

```
┌──────────────────────────────────────────────┐
│          Oculus Gateway Pod                  │
│                                              │
│  ┌────────────────────────────────────────┐ │
│  │        Traefik Container               │ │
│  │                                        │ │
│  │  ┌──────────────────────────────────┐ │ │
│  │  │      EntryPoints                 │ │ │
│  │  │  - :8080  (web)                  │ │ │
│  │  │  - :8443  (websecure)            │ │ │
│  │  │  - :9090  (metrics)              │ │ │
│  │  └──────────────────────────────────┘ │ │
│  │                                        │ │
│  │  ┌──────────────────────────────────┐ │ │
│  │  │      Routers                     │ │ │
│  │  │  - mimir-write                   │ │ │
│  │  │  - mimir-query                   │ │ │
│  │  │  - loki-write                    │ │ │
│  │  │  - loki-query                    │ │ │
│  │  │  - tempo-write                   │ │ │
│  │  │  - tempo-query                   │ │ │
│  │  └──────────────────────────────────┘ │ │
│  │                                        │ │
│  │  ┌──────────────────────────────────┐ │ │
│  │  │      Middlewares                 │ │ │
│  │  │  - tenant-header                 │ │ │
│  │  │  - compression                   │ │ │
│  │  │  - rate-limit (optional)         │ │ │
│  │  │  - auth (optional)               │ │ │
│  │  └──────────────────────────────────┘ │ │
│  │                                        │ │
│  │  ┌──────────────────────────────────┐ │ │
│  │  │      Services (Backends)         │ │ │
│  │  │  - mimir-distributor             │ │ │
│  │  │  - mimir-query-frontend          │ │ │
│  │  │  - loki-distributor              │ │ │
│  │  │  - loki-query-frontend           │ │ │
│  │  │  - tempo-distributor             │ │ │
│  │  │  - tempo-query-frontend          │ │ │
│  │  └──────────────────────────────────┘ │ │
│  │                                        │ │
│  └────────────────────────────────────────┘ │
│                                              │
│  Volumes:                                    │
│  - static-config  (ConfigMap)                │
│  - dynamic-config (ConfigMap)                │
│  - tls-certs      (Secret)                   │
│  - mtls-ca        (Secret, optional)         │
│                                              │
└──────────────────────────────────────────────┘
```

### 2. Configuration Management

#### Static Configuration (Immutable)
Loaded at startup via ConfigMap:
- EntryPoint definitions
- Provider configuration
- Metrics configuration
- Logging configuration
- TLS options

#### Dynamic Configuration (Hot-Reloadable)
Loaded from ConfigMap and watched for changes:
- HTTP routers
- Services (backends)
- Middlewares
- TLS certificates (references)

### 3. Routing Logic

#### Path-Based Routing

The gateway uses path prefixes to route requests to appropriate backends:

| Path Pattern | Backend Service | Purpose |
|--------------|----------------|---------|
| `/api/v1/push` | mimir-distributor:8080 | Metrics ingestion (Prometheus remote write) |
| `/prometheus/*` | mimir-query-frontend:8080 | Metrics queries (PromQL) |
| `/loki/api/v1/push` | loki-distributor:8080 | Log ingestion |
| `/loki/api/v1/query*` | loki-query-frontend:8080 | Log queries (LogQL) |
| `/api/v2/spans` | tempo-distributor:8080 | Trace ingestion (OTLP) |
| `/v1/traces` | tempo-distributor:8080 | Trace ingestion (OTLP HTTP) |
| `/api/traces/*` | tempo-query-frontend:8080 | Trace queries |
| `/api/search/*` | tempo-query-frontend:8080 | Trace search |

#### Load Balancing Strategy

- **Algorithm**: Round-robin (default)
- **Health Checks**: Active health checks on `/ready` endpoint
- **Interval**: 10 seconds
- **Timeout**: 3 seconds
- **Sticky Sessions**: Not required (stateless backends)

### 4. Security Architecture

#### TLS Termination

```
External Client (TLS)
        ↓
   [Gateway Pod]
  TLS Termination
        ↓
   [Backend Service] (HTTP)
```

- Gateway terminates TLS on port 8443
- Internal communication uses HTTP (within cluster)
- TLS certificates managed via Kubernetes Secrets

#### mTLS for Agent Authentication

```
Alloy Agent
   ↓ (Present Client Certificate)
[Gateway Pod]
   ↓ (Verify against CA)
[Backend Service]
```

**mTLS Flow:**
1. Agent initiates TLS handshake
2. Gateway presents server certificate
3. Gateway requests client certificate
4. Agent presents client certificate
5. Gateway validates certificate against CA
6. If valid, request proceeds to backend

**Client Auth Modes:**
- `NoClientCert`: No client certificate required
- `RequestClientCert`: Request but don't require
- `RequireAnyClientCert`: Require certificate (no validation)
- `VerifyClientCertIfGiven`: Verify if provided
- `RequireAndVerifyClientCert`: Require and validate (recommended)

### 5. Scalability Design

#### Horizontal Pod Autoscaling (HPA)

```yaml
Metrics → HPA Controller → Deployment
                ↓
        Scale Up/Down Gateway Pods
```

**Scaling Triggers:**
- CPU utilization > 70% (default)
- Memory utilization > 80% (default)
- Custom metrics (requests per second)

**Scaling Behavior:**
- Scale up: Add pods quickly (10% or 1 pod every 15s)
- Scale down: Remove pods slowly (10% every 5min)
- Min replicas: 2 (configurable)
- Max replicas: 10 (configurable)

#### Pod Anti-Affinity

Pods are distributed across nodes for high availability:

```yaml
podAntiAffinity:
  preferredDuringSchedulingIgnoredDuringExecution:
    - weight: 100
      podAffinityTerm:
        labelSelector:
          matchLabels:
            app: gateway
        topologyKey: kubernetes.io/hostname
```

### 6. Observability

#### Metrics

Exposed on `:9090/metrics` in Prometheus format:

**Request Metrics:**
- `traefik_service_requests_total`: Total requests by service
- `traefik_service_request_duration_seconds`: Request duration histogram
- `traefik_service_requests_bytes_total`: Request bytes
- `traefik_service_responses_bytes_total`: Response bytes

**Backend Metrics:**
- `traefik_service_server_up`: Backend server health status
- `traefik_service_open_connections`: Active connections

**TLS Metrics:**
- `traefik_tls_certs_not_after`: Certificate expiration time

#### Logging

**Access Logs:**
```json
{
  "time": "2024-11-06T10:30:45Z",
  "remote_addr": "10.244.1.5",
  "request_method": "POST",
  "request_path": "/api/v1/push",
  "request_protocol": "HTTP/1.1",
  "status": 200,
  "duration": 0.023,
  "size": 1024,
  "user_agent": "Alloy/1.0",
  "backend": "mimir-distributor"
}
```

**Application Logs:**
- Level: INFO (default)
- Format: JSON
- Destination: stdout (captured by k8s)

#### Health Checks

**Readiness Probe:**
- Endpoint: `GET /ping`
- Port: 8080
- Initial Delay: 5s
- Period: 10s
- Failure Threshold: 3

**Liveness Probe:**
- Endpoint: `GET /ping`
- Port: 8080
- Initial Delay: 10s
- Period: 30s
- Failure Threshold: 3

### 7. Resource Requirements

#### Per Pod Resources

**Default:**
```yaml
resources:
  requests:
    cpu: 200m
    memory: 256Mi
  limits:
    cpu: 1000m
    memory: 512Mi
```

**Recommended for Production:**
```yaml
resources:
  requests:
    cpu: 500m
    memory: 512Mi
  limits:
    cpu: 2000m
    memory: 1Gi
```

#### Storage

Gateway is stateless and does not require persistent storage.

## Data Flow

### Write Path (Agent → Gateway → Backend)

```
1. Alloy Agent sends metrics/logs/traces
       ↓
2. Gateway receives on :8443 (TLS/mTLS)
       ↓
3. Gateway validates request (auth, rate limit)
       ↓
4. Gateway applies middlewares (headers, compression)
       ↓
5. Gateway routes to appropriate distributor
       ↓
6. Distributor processes and returns response
       ↓
7. Gateway forwards response to agent
```

**Performance Characteristics:**
- Latency overhead: < 10ms (p50)
- Throughput: > 10k req/s per pod
- Connection reuse: HTTP/2 keep-alive

### Query Path (Grafana → Gateway → Backend)

```
1. Grafana sends query (PromQL/LogQL)
       ↓
2. Gateway receives on :8443 (TLS)
       ↓
3. Gateway validates request
       ↓
4. Gateway routes to query-frontend
       ↓
5. Query-frontend executes query
       ↓
6. Gateway streams response to Grafana
```

**Query Optimization:**
- Compression enabled (gzip)
- Streaming responses for large queries
- Connection pooling to backends

## Network Policies

### Ingress Rules

Allow traffic to gateway from:
- All namespaces (for internal services)
- External (via Ingress/LoadBalancer)

### Egress Rules

Allow traffic from gateway to:
- Mimir services (port 8080, 9095)
- Loki services (port 8080, 9095)
- Tempo services (port 8080, 9095)
- Kubernetes DNS (port 53)

## Failure Modes and Recovery

### Pod Failure

- **Detection**: Kubernetes liveness probe fails
- **Recovery**: Kubernetes restarts pod
- **Impact**: No user impact if replicas > 1

### Backend Failure

- **Detection**: Traefik health check fails
- **Recovery**: Remove backend from load balancer pool
- **Impact**: Reduced capacity, requests routed to healthy backends

### Configuration Error

- **Detection**: Traefik validation fails at startup
- **Recovery**: Pod fails to start, old pods continue serving
- **Impact**: Configuration update blocked until error fixed

### Certificate Expiration

- **Detection**: TLS metrics show certificate expiring soon
- **Recovery**: Update secret with new certificate (hot reload)
- **Impact**: None if renewed before expiration

## Performance Tuning

### Connection Limits

```yaml
# Static config
entryPoints:
  websecure:
    transport:
      respondingTimeouts:
        readTimeout: 60s
        writeTimeout: 60s
        idleTimeout: 180s
      lifeCycle:
        requestAcceptGraceTimeout: 0s
        graceTimeOut: 10s
```

### Backend Connection Pooling

```yaml
# Dynamic config
http:
  serversTransports:
    default:
      maxIdleConnsPerHost: 200
      forwardingTimeouts:
        dialTimeout: 30s
        responseHeaderTimeout: 30s
        idleConnTimeout: 90s
```

### Rate Limiting

```yaml
# Dynamic config
http:
  middlewares:
    rate-limit:
      rateLimit:
        average: 100  # requests per second
        burst: 50     # burst capacity
        period: 1s
```

## Security Hardening

### Pod Security

```yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 65532
  fsGroup: 65532
  seccompProfile:
    type: RuntimeDefault
  capabilities:
    drop:
      - ALL
```

### Network Policies

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: oculus-gateway
spec:
  podSelector:
    matchLabels:
      app: gateway
  policyTypes:
    - Ingress
    - Egress
  ingress:
    - from:
        - namespaceSelector: {}  # Allow from all namespaces
      ports:
        - protocol: TCP
          port: 8080
        - protocol: TCP
          port: 8443
  egress:
    - to:
        - podSelector:
            matchLabels:
              component: mimir
      ports:
        - protocol: TCP
          port: 8080
        - protocol: TCP
          port: 9095
    # Similar rules for loki, tempo
```

## Disaster Recovery

### Backup Requirements

No persistent state, only configuration:
- CRD definitions (version controlled)
- Secrets (TLS certificates)

### Recovery Procedures

1. **Gateway Pod Failure**: Automatic recovery via Kubernetes
2. **Full Deployment Failure**: Operator recreates from CRD
3. **Configuration Loss**: Operator regenerates from CRD
4. **Certificate Loss**: Restore from backup or reissue

## Future Enhancements

1. **Advanced Routing**:
   - Weighted routing for A/B testing
   - Traffic mirroring for testing
   - Circuit breakers for backend protection

2. **Enhanced Security**:
   - OAuth2/OIDC authentication
   - Request signing and verification
   - DDoS protection

3. **Performance**:
   - Response caching
   - Request batching
   - Query result caching

4. **Multi-Region**:
   - Cross-region routing
   - Geographic load balancing
   - Region-aware routing

5. **Observability**:
   - Distributed tracing integration
   - Request correlation IDs
   - Detailed request inspection

