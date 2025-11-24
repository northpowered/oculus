# Oculus Architecture Documentation

## Overview

Oculus is designed as a cloud-native, horizontally scalable observability platform that can handle observability data from multiple Kubernetes clusters and virtual machines. The architecture follows best practices for production deployments with high availability, scalability, and maintainability in mind.

## Design Principles

1. **Cloud-Native**: Built for Kubernetes with native integration
2. **Scalability**: Horizontal scaling for all components
3. **High Availability**: Multi-replica deployments with anti-affinity
4. **Flexibility**: Supports multiple data sources and formats
5. **Cost-Effective**: Efficient storage and resource utilization
6. **Security**: Network isolation, RBAC, and secrets management

## Component Architecture

### 1. Grafana Mimir (Metrics)

**Architecture Pattern**: Microservices with separate read/write paths

**Components**:
- **Distributor**: Receives metrics via remote write API
- **Ingester**: Writes metrics to storage
- **Querier**: Handles queries
- **Query Frontend**: Query optimization and caching
- **Store Gateway**: Reads from object storage
- **Compactor**: Compacts and deduplicates data

**Storage**: 
- Object storage (S3-compatible) for long-term retention
- Local storage for recent data

**Scaling Strategy**:
- Scale distributors for write throughput
- Scale queriers for read throughput
- Scale ingesters for retention capacity

### 2. Grafana Loki (Logs)

**Architecture Pattern**: Microservices with separate read/write paths

**Components**:
- **Distributor**: Receives log streams
- **Ingester**: Writes logs to storage
- **Querier**: Handles log queries
- **Query Frontend**: Query optimization
- **Compactor**: Compacts index and chunks

**Storage**:
- Object storage for log chunks
- Index storage (BoltDB or object storage)

**Scaling Strategy**:
- Scale distributors for write throughput
- Scale queriers for query load
- Scale ingesters for retention

### 3. Grafana Tempo (Traces)

**Architecture Pattern**: Microservices with separate ingestion/query paths

**Components**:
- **Distributor**: Receives traces
- **Ingester**: Writes traces to storage
- **Querier**: Handles trace queries
- **Query Frontend**: Query optimization
- **Compactor**: Compacts trace data

**Storage**:
- Object storage for trace data
- Local storage for recent traces

**Scaling Strategy**:
- Scale distributors for ingestion rate
- Scale queriers for query load
- Scale ingesters for retention

### 4. Oculus Gateway (API Gateway)

**Architecture Pattern**: Stateless reverse proxy

**Technology**: Traefik v3.0

**Components**:
- **Traefik Proxy**: L7 load balancer and reverse proxy
- **TLS Termination**: Handles TLS/mTLS for external connections
- **Dynamic Routing**: Component-aware routing based on path prefixes
- **Middleware Stack**: Compression, rate limiting, CORS, authentication

**Routing Logic**:
- `/api/v1/push` → Mimir Distributor (metrics write)
- `/prometheus/*` → Mimir Query Frontend (metrics query)
- `/loki/api/v1/push` → Loki Distributor (logs write)
- `/loki/*` → Loki Query Frontend (logs query)
- `/tempo/api/push` → Tempo Distributor (traces write)
- `/tempo/*` → Tempo Query Frontend (traces query)

**Scaling Strategy**:
- Horizontal scaling via HPA
- Stateless design allows unlimited scaling
- Pod anti-affinity for high availability
- CPU-based autoscaling (target: 60-70%)

**Security Features**:
- Mutual TLS (mTLS) for agent authentication
- Certificate-based client verification
- Rate limiting per client
- CORS policy enforcement

**Data Flow**:
```
External Clients/Agents → Gateway (mTLS) → Backend Services
```

### 5. Grafana (Visualization)

**Architecture Pattern**: Stateless application

**Components**:
- **Grafana Server**: Stateless web application
- **Database**: PostgreSQL or SQLite for configuration

**Scaling Strategy**:
- Horizontal scaling via multiple replicas
- Shared database for configuration

### 5. Grafana Alloy (Agent)

**Architecture Pattern**: Single binary agent

**Deployment**:
- Deployed on remote clusters/VMs
- Lightweight and resource-efficient
- Supports multiple data sources

**Data Flow**:
- Collects metrics, logs, and traces
- Processes and forwards to Oculus cluster
- Supports filtering and relabeling

## Data Flow

### Metrics Flow
```
Remote Cluster → Grafana Alloy → Mimir Distributor → Mimir Ingester → Object Storage
                                                                    ↓
Grafana → Mimir Querier ← Mimir Query Frontend ← Object Storage
```

### Logs Flow
```
Remote Cluster → Grafana Alloy → Loki Distributor → Loki Ingester → Object Storage
                                                                   ↓
Grafana → Loki Querier ← Loki Query Frontend ← Object Storage
```

### Traces Flow
```
Remote Cluster → Grafana Alloy → Tempo Distributor → Tempo Ingester → Object Storage
                                                                     ↓
Grafana → Tempo Querier ← Tempo Query Frontend ← Object Storage
```

## Network Architecture

### Internal Communication
- Components communicate via Kubernetes services
- Service mesh ready (can be integrated)
- Network policies for isolation

### External Communication
- Ingress for Grafana UI access
- LoadBalancer/NodePort for agent connections
- TLS termination at ingress

## Storage Architecture

### Persistent Volumes
- StatefulSets use PVCs for local storage
- StorageClass for dynamic provisioning
- Backup strategies for critical data

### Object Storage
- S3-compatible storage for long-term retention
- Configurable retention policies
- Cost-effective storage tiers

## High Availability

### Component Replication
- Minimum 3 replicas for critical components
- Anti-affinity rules for pod distribution
- Readiness and liveness probes

### Data Redundancy
- Replication in object storage
- Multi-zone deployments (future)

## Security Architecture

### Network Security
- Network policies for component isolation
- Ingress with TLS
- Internal service-to-service communication

### Authentication & Authorization
- Grafana authentication (LDAP, OAuth, etc.)
- Kubernetes RBAC
- Service account permissions

### Secrets Management
- Kubernetes Secrets
- External secrets operator support (optional)

## Monitoring & Observability

### Self-Monitoring
- Components expose Prometheus metrics
- Health check endpoints
- Log aggregation for troubleshooting

### Alerting
- Grafana alerting rules
- Alertmanager integration
- Critical component monitoring

## Resource Management

### Resource Requests/Limits
- CPU and memory limits per component
- Resource quotas per namespace
- Horizontal Pod Autoscaling (HPA) ready

### Cost Optimization
- Efficient resource allocation
- Storage tiering
- Data retention policies

## Deployment Strategy

### Namespace Organization
- Single namespace: `oculus`
- Component-specific labels
- Resource organization

### Configuration Management
- ConfigMaps for configuration
- Secrets for sensitive data
- Environment-specific overrides

### Upgrade Strategy
- Rolling updates
- Version compatibility checks
- Rollback procedures

## Disaster Recovery

### Backup Strategy
- Configuration backups
- Object storage replication
- Point-in-time recovery (future)

### Recovery Procedures
- Component restart procedures
- Data recovery from backups
- Failover strategies

## Future Enhancements

- Multi-region deployment
- Advanced caching strategies
- Query federation
- Enhanced security features
- Cost optimization tools

