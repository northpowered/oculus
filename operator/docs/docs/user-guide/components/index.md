# Components Overview

Oculus deploys and manages a complete observability stack based on the Grafana ecosystem.

## Architecture

The Oculus platform consists of several interconnected components working together to provide comprehensive observability:

```mermaid
graph TD
    A[Applications & Services] -->|Metrics| B[Alloy/Prometheus Agent]
    A -->|Logs| B
    A -->|Traces| B
    
    B -->|HTTP/gRPC| C[Gateway<br/>Traefik]
    
    C -->|Metrics| D[Mimir<br/>Metrics Storage]
    C -->|Logs| E[Loki<br/>Log Aggregation]
    C -->|Traces| F[Tempo<br/>Trace Storage]
    
    D --> G[MinIO/S3<br/>Object Storage]
    E --> G
    F --> G
    
    H[Consul<br/>Service Coordination] -.Coordination.-> D
    H -.Coordination.-> E
    H -.Coordination.-> F
    
    I[Grafana<br/>Visualization] -->|Query| D
    I -->|Query| E
    I -->|Query| F
    
    style C fill:#f9f,stroke:#333,stroke-width:2px
    style D fill:#bbf,stroke:#333,stroke-width:2px
    style E fill:#bfb,stroke:#333,stroke-width:2px
    style F fill:#fbf,stroke:#333,stroke-width:2px
    style I fill:#fbb,stroke:#333,stroke-width:2px
```

## Core Components

### Gateway (Traefik)

**Purpose**: Unified entry point for all telemetry data

- **Routes**: Manages routing to Mimir, Loki, and Tempo
- **Security**: Implements mTLS for secure communication
- **Multi-tenancy**: Handles tenant header validation and routing
- **Load Balancing**: Distributes traffic across backend replicas

**When to use**: Always enabled as the primary ingestion endpoint

[Learn more about Gateway →](gateway.md)

### Mimir

**Purpose**: Scalable, long-term metrics storage (Prometheus-compatible)

- **Metrics Storage**: Stores and queries Prometheus metrics
- **Horizontal Scaling**: Scales independently for ingestion and queries
- **Long-term Storage**: Retains metrics in S3 for years
- **High Cardinality**: Handles millions of active series

**When to use**: For storing and querying application metrics, infrastructure metrics, and custom metrics

[Learn more about Mimir →](mimir.md)

### Loki

**Purpose**: Log aggregation and querying system

- **Log Storage**: Indexes and stores logs with labels
- **Cost-Effective**: Indexes only metadata, not log content
- **LogQL**: Powerful query language for log exploration
- **Multi-tenant**: Native support for tenant isolation

**When to use**: For centralized logging across all applications and infrastructure

[Learn more about Loki →](loki.md)

### Tempo

**Purpose**: Distributed tracing backend

- **Trace Storage**: Stores complete request traces
- **Service Graphs**: Visualizes service dependencies
- **Correlation**: Links traces with metrics and logs
- **Scalable**: Handles high trace volumes

**When to use**: For understanding request flows, latency analysis, and debugging distributed systems

[Learn more about Tempo →](tempo.md)

### Grafana

**Purpose**: Visualization and dashboarding

- **Unified UI**: Single interface for metrics, logs, and traces
- **Pre-configured**: Automatically connected to all datasources
- **Dashboards**: Create custom dashboards and alerts
- **Explore**: Ad-hoc querying and investigation

**When to use**: Always enabled for visualization and analysis

[Learn more about Grafana →](grafana.md)

## Supporting Components

### Consul

**Purpose**: Service coordination and configuration

- **Service Discovery**: Dynamic service registration
- **Configuration**: Distributed configuration management
- **Coordination**: Coordinates multi-replica deployments

**When to use**: Always enabled for proper component coordination

### MinIO (Optional)

**Purpose**: S3-compatible object storage

- **Development**: Provides local S3 storage for testing
- **On-Premise**: Alternative to cloud object storage
- **Auto-bucket Creation**: Automatically creates required buckets

**When to use**: For development, testing, or on-premise deployments

[Learn more about MinIO →](minio.md)

## Data Flow

### Metrics Flow

```mermaid
sequenceDiagram
    participant Agent as Prometheus Agent
    participant GW as Gateway
    participant Mimir
    participant S3 as MinIO/S3
    participant Grafana

    Agent->>GW: POST /prometheus/api/v1/push
    GW->>Mimir: Forward metrics
    Mimir->>S3: Store blocks
    Grafana->>Mimir: Query metrics
    Mimir->>S3: Read blocks
    Mimir->>Grafana: Return results
```

### Logs Flow

```mermaid
sequenceDiagram
    participant Agent as Log Agent
    participant GW as Gateway
    participant Loki
    participant S3 as MinIO/S3
    participant Grafana

    Agent->>GW: POST /loki/api/v1/push
    GW->>Loki: Forward logs
    Loki->>S3: Store chunks
    Grafana->>Loki: Query logs
    Loki->>S3: Read chunks
    Loki->>Grafana: Return results
```

### Traces Flow

```mermaid
sequenceDiagram
    participant App as Application
    participant GW as Gateway
    participant Tempo
    participant S3 as MinIO/S3
    participant Grafana

    App->>GW: POST /tempo/api/traces
    GW->>Tempo: Forward traces
    Tempo->>S3: Store traces
    Grafana->>Tempo: Query traces
    Tempo->>S3: Read traces
    Tempo->>Grafana: Return results
```

## Component Comparison

| Component | Data Type | Query Language | Retention | Typical Volume |
|-----------|-----------|----------------|-----------|----------------|
| **Mimir** | Metrics | PromQL | Years | TB/month |
| **Loki** | Logs | LogQL | Months-Years | TB/day |
| **Tempo** | Traces | TraceQL | Days-Weeks | GB-TB/day |

## Scaling Considerations

### When to Scale Each Component

| Component | Scale When | Metric to Watch |
|-----------|-----------|-----------------|
| **Mimir** | High cardinality, query load | Active series, query latency |
| **Loki** | High log volume | Ingestion rate, query performance |
| **Tempo** | High trace volume | Trace ingestion rate |
| **Gateway** | High request rate | Request rate, error rate |
| **Grafana** | Many users | Concurrent users, dashboard load time |

### Resource Recommendations

| Deployment Size | Metrics/day | Logs/day | Recommended Setup |
|-----------------|-------------|----------|-------------------|
| **Small** | <100M | <10GB | 1-2 replicas per component |
| **Medium** | 100M-1B | 10-100GB | 3-5 replicas, HPA enabled |
| **Large** | >1B | >100GB | 5-10 replicas, dedicated nodes |

## Component Dependencies

```mermaid
graph TD
    Consul[Consul<br/>Required]
    Storage[S3 Storage<br/>Required]
    
    Gateway[Gateway<br/>Required]
    Mimir[Mimir<br/>Optional]
    Loki[Loki<br/>Optional]
    Tempo[Tempo<br/>Optional]
    Grafana[Grafana<br/>Optional]
    MinIO[MinIO<br/>Optional]
    
    Consul -.-> Mimir
    Consul -.-> Loki
    Consul -.-> Tempo
    
    Storage --> Mimir
    Storage --> Loki
    Storage --> Tempo
    
    MinIO -.Provides.-> Storage
    
    Gateway --> Mimir
    Gateway --> Loki
    Gateway --> Tempo
    
    Grafana --> Mimir
    Grafana --> Loki
    Grafana --> Tempo
```

## Enabling/Disabling Components

You can selectively enable or disable components based on your needs:

```yaml
spec:
  # Required components
  consul:
    enabled: true  # Always recommended
  
  gateway:
    enabled: true  # Always recommended
  
  # Observability components (enable what you need)
  mimir:
    enabled: true   # Disable if you only need logs
  
  loki:
    enabled: true   # Disable if you only need metrics
  
  tempo:
    enabled: false  # Enable only if you need tracing
  
  grafana:
    enabled: true   # Disable if using external Grafana
  
  # Storage (optional)
  minio:
    enabled: false  # Enable for local testing
```

!!! warning "Minimum Components"
    At minimum, you need:
    
    - **Consul**: For coordination
    - **Gateway**: For ingestion
    - **At least one**: Mimir, Loki, or Tempo
    - **Storage**: S3 or MinIO

## Component Versions

Oculus supports specific versions of each component:

| Component | Tested Versions | Recommended |
|-----------|-----------------|-------------|
| Mimir | 2.12.x - 2.15.x | 2.15.0 |
| Loki | 2.8.x - 2.9.x | 2.9.0 |
| Tempo | 2.2.x - 2.3.x | 2.3.0 |
| Grafana | 9.5.x - 10.2.x | 10.2.0 |
| Consul | 1.15.x - 1.18.x | 1.18.0 |
| MinIO | 2023.x - 2024.x | RELEASE.2024-01-16T16-07-38Z |

## Next Steps

Explore detailed documentation for each component:

- :material-chart-line: [Mimir Configuration](mimir.md)
- :material-text-box: [Loki Configuration](loki.md)
- :material-graphql: [Tempo Configuration](tempo.md)
- :material-chart-areaspline: [Grafana Configuration](grafana.md)
- :material-gate: [Gateway Configuration](gateway.md)
- :material-database: [MinIO Configuration](minio.md)

