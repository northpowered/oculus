# Oculus - Universal Observability Platform

> Pre-alfa version! Documentation was vibecoded!

Oculus is universal observability platform based on the Grafana stack, designed for easy deployment on Kubernetes clusters. It provides comprehensive observability capabilities for metrics, logs, and traces.

## Architecture Overview

Oculus integrates the following components:

- **Oculus Gateway**: Traefik-based API gateway providing unified entrypoint for all observability data
- **Grafana Mimir**: Scalable, long-term storage for Prometheus metrics
- **Grafana Loki**: Horizontally scalable log aggregation system
- **Grafana Tempo**: Distributed tracing backend
- **Grafana**: Visualization and alerting platform
- **Grafana Alloy**: Universal agent for collecting observability data from remote clusters and VMs
- **Consul**: Service discovery and coordination for microservices

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    Remote Clusters / VMs                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │ Grafana Alloy│  │ Grafana Alloy│  │ Grafana Alloy│         │
│  │   (Cluster 1)│  │   (Cluster 2)│  │     (VM)     │         │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘         │
│         │                 │                 │                  │
│         └─────────────────┴─────────────────┘                  │
│                          │                                      │
└──────────────────────────┼──────────────────────────────────────┘
                           │
                           │ (mTLS Connection)
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Oculus Kubernetes Cluster                     │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │                  Oculus Gateway                         │    │
│  │            (Traefik API Gateway)                        │    │
│  │  - TLS/mTLS Termination                                 │    │
│  │  - Intelligent Routing                                  │    │
│  │  - Rate Limiting & CORS                                 │    │
│  └────────────────────┬────────────────────────────────────┘    │
│                       │                                          │
│       ┌───────────────┼───────────────┬──────────────────┐      │
│       │               │               │                  │      │
│       ▼               ▼               ▼                  ▼      │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐   │
│  │  Mimir   │  │   Loki   │  │  Tempo   │  │   Grafana    │   │
│  │(Metrics) │  │  (Logs)  │  │ (Traces) │  │(Dashboards)  │   │
│  │Microsvcs │  │Microsvcs │  │Microsvcs │  │              │   │
│  └────┬─────┘  └────┬──────┘  └────┬─────┘  └──────────────┘   │
│       │            │               │                             │
│       └────────────┴───────────────┘                             │
│                    │                                              │
│                    ▼                                              │
│            ┌──────────────┐                                       │
│            │    Consul    │                                       │
│            │(Service Disc)│                                       │
│            └──────────────┘                                       │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

## Components

### Oculus Gateway
- **Purpose**: API gateway providing unified entrypoint for all observability data
- **Technology**: Traefik reverse proxy
- **Features**:
  - Unified ingestion point for metrics, logs, and traces
  - mTLS support for secure agent authentication
  - Intelligent routing to appropriate backends
  - Horizontal scaling with HPA
  - Rate limiting and CORS support
  - Prometheus metrics exposure
- **Documentation**: See [Gateway Documentation](operator/GATEWAY.md) for details

### Grafana Mimir
- **Purpose**: Long-term metrics storage and querying
- **Mode**: Microservices (distributor, ingester, querier, query-frontend, store-gateway, compactor)
- **Features**: 
  - Prometheus-compatible API
  - Horizontal scalability
  - Multi-tenancy support
  - High availability

### Grafana Loki
- **Purpose**: Log aggregation and querying
- **Mode**: Microservices (distributor, ingester, querier, query-frontend, compactor)
- **Features**:
  - Label-based indexing
  - Prometheus-compatible query language (LogQL)
  - Horizontal scalability
  - Multi-tenancy support

### Grafana Tempo
- **Purpose**: Distributed tracing backend
- **Mode**: Microservices (distributor, ingester, querier, compactor)
- **Features**:
  - OpenTelemetry, Jaeger, and Zipkin support
  - Object storage backend
  - High scalability
  - Cost-effective storage

### Grafana
- **Purpose**: Visualization, dashboards, and alerting
- **Features**:
  - Unified view of metrics, logs, and traces
  - Rich visualization options
  - Alerting engine
  - Multi-tenancy

### Consul
- **Purpose**: Service discovery and coordination
- **Features**:
  - Distributed key-value store
  - Service discovery
  - Health checking
  - Ring coordination for microservices

### Grafana Alloy
- **Purpose**: Universal agent for remote data collection
- **Features**:
  - Collects metrics, logs, and traces
  - Lightweight and efficient
  - Supports multiple data sources
  - Remote write to Mimir, Loki, and Tempo

## Quick Start

### Prerequisites

- Kubernetes cluster (v1.24+)
- kubectl configured
- S3-compatible object storage (AWS S3, MinIO, etc.) OR deploy MinIO locally for testing
- Ingress controller (optional, for external access)

### Deployment

#### Option 1: Microservices Mode with Consul (Recommended for Production)

For best scalability and performance:

```bash
./scripts/deploy-microservices.sh
```

This will:
- Deploy Consul for service discovery
- Deploy all components in microservice mode
- Configure components to use Consul

#### Option 2: With External S3 (Production)

1. **Configure S3 credentials**:
   Update S3 credentials in:
   - `k8s/mimir/secret.yaml`
   - `k8s/loki/secret.yaml`
   - `k8s/tempo/secret.yaml`

2. **Configure S3 endpoints**:
   Update S3 endpoints in ConfigMaps

3. **Deploy components**:
   ```bash
   ./scripts/deploy.sh
   ```

#### Option 3: With MinIO (Local Testing)

For local testing with MinIO as S3 storage:

```bash
./scripts/deploy-with-minio.sh
```

**Access MinIO Console**:
```bash
kubectl port-forward -n minio svc/minio 9001:9001
```
Open http://localhost:9001 (credentials: minioadmin/minioadmin)

5. **Access Grafana**:
   ```bash
   kubectl port-forward -n oculus svc/grafana 3000:3000
   ```
   Open http://localhost:3000
   - Default credentials: admin/admin (change on first login)

## Configuration

### Central Configuration

Oculus uses a centralized configuration approach. All platform settings are managed in a single file:

- **Main Config**: `config/oculus-config.yaml` - Contains all platform-wide settings
- **Component Configs**: Generated from central config using `scripts/generate-configs.sh`

To update configuration:
1. Edit `config/oculus-config.yaml`
2. Run `./scripts/generate-configs.sh` to regenerate component ConfigMaps
3. Apply updated ConfigMaps to the cluster

See `config/README.md` for detailed configuration documentation.

### Multitenancy

Oculus supports multitenancy across all components. Tenants are identified by the `X-Scope-OrgID` header.

- **Default Tenant**: `default` (used when no header is provided)
- **Isolation**: Complete data isolation between tenants
- **Limits**: Resource limits applied per tenant

See `config/MULTITENANCY.md` for detailed multitenancy documentation.

### Microservices Architecture

Oculus components run in microservice mode for better scalability:

- **Mimir**: 6 microservices (distributor, ingester, querier, query-frontend, store-gateway, compactor)
- **Loki**: 5 microservices (distributor, ingester, querier, query-frontend, compactor)
- **Tempo**: 4 microservices (distributor, ingester, querier, compactor)

All microservices use Consul for service discovery and ring coordination.

See `aimd/MICROSERVICES.md` for detailed microservices documentation.

### Remote Cluster Setup

To send observability data from remote clusters or VMs:

1. Install Grafana Alloy on the remote system
2. Use the provided configuration templates in `agents/alloy/`
3. Configure endpoints to point to your Oculus cluster
4. **Set tenant header**: Include `X-Scope-OrgID` header in agent configuration
5. Deploy the agent configuration

See `agents/README.md` for detailed instructions.

## Architecture Decisions

- **Microservices Architecture**: Each component is split into independent microservices for better scalability
- **Consul Integration**: Consul provides service discovery and ring coordination
- **S3-First Storage**: All persistent data is stored in S3-compatible object storage (no PVCs for data)
- **MinIO Support**: Optional MinIO deployment for local testing and development
- **Multitenancy**: Enabled by default across all components with tenant isolation
- **Centralized Configuration**: Single configuration file (`config/oculus-config.yaml`) for all platform settings
- **StatefulSets**: Used for components requiring state (ingesters, store-gateways, compactors)
- **Deployments**: Used for stateless components (distributors, queriers, query-frontends)
- **ConfigMaps & Secrets**: Configuration and sensitive data management
- **Service Discovery**: Consul for microservice coordination
- **Resource Management**: Resource requests/limits for production workloads
- **High Availability**: Multi-replica deployments with anti-affinity rules

## Monitoring

The platform includes:
- Self-monitoring dashboards
- Health checks and readiness probes
- Resource usage monitoring
- Alert rules for critical components

## Scaling

### Microservice Scaling

Scale individual microservices based on load:

```bash
# Scale Mimir distributors for write throughput
kubectl scale deployment mimir-distributor -n oculus --replicas=5

# Scale Mimir queriers for query load
kubectl scale deployment mimir-querier -n oculus --replicas=5
```

### Component Scaling

- **Mimir**: Scale distributors, queriers, and query-frontends independently
- **Loki**: Scale distributors, queriers, and query-frontends independently
- **Tempo**: Scale distributors and queriers independently
- **Grafana**: Stateless, scale horizontally
- **Consul**: Scale to odd number (3, 5, 7) for quorum

## Security

- Network policies for component isolation
- RBAC for Kubernetes resources
- TLS/SSL for external communications
- Secrets management for sensitive data
- Multitenancy with tenant isolation

## Backup and Disaster Recovery

- Persistent volumes for Consul data
- S3 object storage for all observability data
- Regular backups of configuration
- Multi-region deployment support (future)

## License

Apache License 2.0

## Contributing

Contributions are welcome! Please read our contributing guidelines before submitting PRs.

## Support

For issues and questions, please open an issue in the repository.
