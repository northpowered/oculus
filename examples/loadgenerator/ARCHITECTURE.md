# Load Generator Architecture

## Overview

The Load Generator is designed to simulate a realistic microservice for testing the Oculus observability platform. It demonstrates the full telemetry stack: metrics, logs, and distributed traces.

## Components

### 1. FastAPI Application

**Purpose**: Provides HTTP endpoints that simulate common microservice operations.

**Key Features**:
- Asynchronous request handling for better performance
- Multiple endpoints simulating different operations
- Realistic latency patterns with occasional slow requests
- Simulated error scenarios (timeouts, payment failures)
- Business logic simulation (validation, inventory, payment processing)

**Endpoints**:
```
GET  /              - Service information
GET  /health        - Health check
GET  /metrics       - Prometheus metrics
GET  /api/users     - List users
POST /api/users     - Create user
GET  /api/orders    - List orders
POST /api/orders    - Create order
GET  /api/products  - List products
```

### 2. Observability Stack

#### Metrics (Prometheus)

**Library**: `prometheus_client`

**Exposed Metrics**:
- `http_requests_total`: Counter tracking all HTTP requests by method, endpoint, and status
- `http_request_duration_seconds`: Histogram of request latencies with configurable buckets
- `db_query_duration_seconds`: Histogram of simulated database query times
- `active_connections`: Gauge showing current active connections
- `business_metrics_orders_total`: Counter for business-level tracking

**Collection Method**: Prometheus scraping via `/metrics` endpoint

#### Logs (Loki)

**Library**: `structlog`

**Log Format**: Structured JSON logs for easy parsing and querying

**Log Fields**:
- `timestamp`: ISO 8601 timestamp
- `level`: Log level (info, warning, error)
- `event`: Log message/event name
- `trace_id`: OpenTelemetry trace ID (for correlation)
- `span_id`: OpenTelemetry span ID (for correlation)
- Additional context fields (user_id, order_id, etc.)

**Collection Method**: Kubernetes pod log collection by Alloy

#### Traces (Tempo)

**Library**: `opentelemetry-sdk`, `opentelemetry-instrumentation-fastapi`

**Trace Structure**:
```
HTTP Request Span (root)
├── Validation Span
├── Database Query Span
│   └── Slow Query Indicator (attribute)
├── Cache Check Span
│   └── Cache Hit/Miss (attribute)
└── Payment Processing Span
    └── Payment Status (attribute)
```

**Propagation**: W3C Trace Context standard

**Export**: OTLP gRPC to Alloy agent

### 3. Workload Generator

**Purpose**: Creates background load to simulate real traffic patterns

**Behavior**:
- Runs as an async task within the FastAPI application
- Makes requests to various endpoints with weighted distribution
- Simulates concurrent operations
- Configurable request frequency
- Tracks success/failure rates

**Request Distribution**:
- 30% - List users
- 10% - Create user
- 25% - List orders
- 15% - Create order (most complex operation)
- 20% - List products

## Data Flow

```
┌─────────────────────────────────────────────┐
│         FastAPI Application                 │
│                                             │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐ │
│  │ Endpoint │  │ Metrics  │  │  Traces  │ │
│  │ Handlers │  │ Exporter │  │ Exporter │ │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘ │
│       │             │              │       │
│  ┌────▼──────────────▼──────────────▼────┐ │
│  │         Middleware Layer              │ │
│  │  - Request timing                     │ │
│  │  - Metric recording                   │ │
│  │  - Trace context                      │ │
│  │  - Structured logging                 │ │
│  └───────────────────────────────────────┘ │
└─────────────────────────────────────────────┘
         │              │              │
         │              │              │
    ┌────▼────┐    ┌────▼────┐   ┌────▼────┐
    │  stdout │    │ :9090   │   │  :4317  │
    │  (logs) │    │(metrics)│   │ (OTLP)  │
    └────┬────┘    └────┬────┘   └────┬────┘
         │              │              │
         └──────────────┴──────────────┘
                        │
                        ▼
              ┌──────────────────┐
              │  Grafana Alloy   │
              │     Agent        │
              └─────────┬────────┘
                        │
                        ▼
              ┌──────────────────┐
              │ Oculus Gateway   │
              └─────────┬────────┘
                        │
         ┌──────────────┼──────────────┐
         │              │              │
    ┌────▼────┐    ┌────▼────┐   ┌────▼────┐
    │  Loki   │    │  Mimir  │   │  Tempo  │
    └─────────┘    └─────────┘   └─────────┘
```

## Grafana Alloy Agent

### Purpose

The Alloy agent acts as a telemetry collector and forwarder, implementing the OpenTelemetry Collector pattern.

### Configuration (River)

The agent uses Grafana's River configuration language for declarative telemetry pipelines.

#### Metrics Pipeline

```river
discovery.kubernetes "pods" → discovery.relabel "metrics" → prometheus.scrape → prometheus.remote_write "gateway"
```

**Steps**:
1. **Discovery**: Find all pods in target namespace
2. **Relabel**: Filter pods with `prometheus.io/scrape=true` annotation
3. **Scrape**: Collect metrics from discovered endpoints
4. **Remote Write**: Send to Oculus Gateway with tenant header

#### Logs Pipeline

```river
discovery.kubernetes "pods" → discovery.relabel "logs" → loki.source.kubernetes → loki.write "gateway"
```

**Steps**:
1. **Discovery**: Find all pods in target namespace
2. **Relabel**: Add labels (namespace, pod, container, app)
3. **Source**: Read pod logs from Kubernetes
4. **Write**: Send to Oculus Gateway with tenant header

#### Traces Pipeline

```river
otelcol.receiver.otlp → otelcol.exporter.otlp "gateway"
```

**Steps**:
1. **Receiver**: Accept OTLP traces on gRPC (4317) and HTTP (4318)
2. **Exporter**: Forward to Oculus Gateway with tenant header

### RBAC Requirements

The Alloy agent requires the following Kubernetes permissions:

- **ClusterRole Permissions**:
  - `get`, `list`, `watch` on: nodes, services, endpoints, pods
  - `get` on: configmaps
  - `get`, `list`, `watch` on: ingresses (networking.k8s.io)

These permissions enable:
- Pod discovery for metrics scraping
- Pod log collection
- Service discovery
- Node metrics collection (optional)

## Deployment Architecture

### Same Namespace Strategy

Both the load generator and Alloy agent are deployed in the same namespace (`loadgen-test` by default).

**Benefits**:
- Simplified RBAC (single namespace scope for pod discovery)
- Simpler network policies
- Easy to manage and clean up
- Fast communication (no cross-namespace DNS)

**Trade-offs**:
- In production, you might want separate namespaces for better isolation
- For testing purposes, same namespace is optimal

### Multi-Tenancy

The Alloy agent adds the `X-Scope-OrgID` header to all requests sent to the Oculus Gateway. This enables:
- Tenant isolation in Mimir, Loki, and Tempo
- Separate data streams for different teams/applications
- Flexible deployment patterns (single agent, multiple tenants)

## Performance Characteristics

### Resource Usage

**Load Generator**:
- CPU: ~50m idle, ~200m under load
- Memory: ~100Mi idle, ~200Mi under load
- Network: ~10KB/s metrics, ~50KB/s logs, ~20KB/s traces

**Alloy Agent**:
- CPU: ~50m idle, ~150m under load
- Memory: ~80Mi idle, ~150Mi under load
- Network: Proportional to collected telemetry

### Scalability

**Horizontal Scaling**:
- Load generator can be scaled to multiple replicas
- Each replica generates independent telemetry
- Alloy agent can discover and scrape all replicas

**Vertical Scaling**:
- Increase resource limits for higher throughput
- Adjust workload interval for more/less traffic
- Configure scrape intervals for collection frequency

## Security Considerations

### Container Security

- **Non-root user**: Application runs as UID 1000
- **Read-only filesystem**: Can be enabled for load generator
- **Resource limits**: Prevents resource exhaustion
- **Health checks**: Ensures application availability

### Network Security

- **ClusterIP services**: No external exposure by default
- **TLS**: Can be enabled for OTLP connections
- **mTLS**: Supported by Oculus Gateway
- **Network policies**: Can be added to restrict traffic

### RBAC

- **Least privilege**: Alloy agent only has permissions needed for discovery
- **ServiceAccount**: Dedicated service account per deployment
- **ClusterRole**: Minimal permissions scoped to required resources

## Observability of the Observability Stack

The load generator and Alloy agent themselves are observable:

- **Load Generator**: Exposes its own metrics, logs, and traces
- **Alloy Agent**: Exposes internal metrics on `:12345/metrics`
- **Health Checks**: Both components have health endpoints
- **Kubernetes Probes**: Liveness and readiness probes configured

This meta-observability helps troubleshoot collection issues.

## Future Enhancements

### Possible Improvements

1. **More Realistic Data**:
   - Add database dependency (PostgreSQL/MySQL)
   - Add message queue (Kafka/RabbitMQ)
   - Add Redis for caching
   - Add external API calls

2. **Load Profiles**:
   - Support for different load patterns (spike, steady, ramp)
   - Configurable error rates
   - Custom endpoint weights

3. **Advanced Telemetry**:
   - Exemplars linking metrics to traces
   - Span events for detailed trace information
   - Custom metrics from business logic

4. **Testing Features**:
   - Chaos engineering support (inject failures)
   - Performance benchmarking mode
   - Data volume controls

## References

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [OpenTelemetry Python](https://opentelemetry.io/docs/instrumentation/python/)
- [Prometheus Client](https://github.com/prometheus/client_python)
- [Structlog](https://www.structlog.org/)
- [Grafana Alloy](https://grafana.com/docs/alloy/)
