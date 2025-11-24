# Microservices Architecture Summary

## Overview

Oculus has been restructured to use **microservice mode** for all components, providing better scalability, performance, and resource utilization. All microservices use **Consul** for service discovery and ring coordination.

## What Changed

### Before (Monolithic Mode)
- Single StatefulSet per component running `target: all`
- All components in one pod
- Memberlist for service discovery
- Limited scaling flexibility

### After (Microservice Mode)
- Separate Deployments/StatefulSets for each microservice
- Each component runs a specific target (distributor, ingester, querier, etc.)
- Consul for service discovery and ring coordination
- Independent scaling per microservice

## Component Breakdown

### Mimir Microservices (6 components)

| Component | Type | Replicas | Purpose | Scaling |
|-----------|------|----------|---------|---------|
| Distributor | Deployment | 3 | Receives metrics | Scale for write load |
| Ingester | StatefulSet | 3 | Writes to storage | Scale for retention |
| Querier | Deployment | 3 | Handles queries | Scale for query load |
| Query Frontend | Deployment | 2 | Query optimization | Scale for optimization |
| Store Gateway | StatefulSet | 3 | Reads from S3 | Scale for storage size |
| Compactor | StatefulSet | 1 | Compacts data | Single instance |

### Loki Microservices (5 components)

| Component | Type | Replicas | Purpose | Scaling |
|-----------|------|----------|---------|---------|
| Distributor | Deployment | 3 | Receives logs | Scale for write load |
| Ingester | StatefulSet | 3 | Writes to storage | Scale for retention |
| Querier | Deployment | 3 | Handles queries | Scale for query load |
| Query Frontend | Deployment | 2 | Query optimization | Scale for optimization |
| Compactor | StatefulSet | 1 | Compacts data | Single instance |

### Tempo Microservices (4 components)

| Component | Type | Replicas | Purpose | Scaling |
|-----------|------|----------|---------|---------|
| Distributor | Deployment | 3 | Receives traces | Scale for ingestion |
| Ingester | StatefulSet | 3 | Writes to storage | Scale for retention |
| Querier | Deployment | 3 | Handles queries | Scale for query load |
| Compactor | StatefulSet | 1 | Compacts data | Single instance |

## Consul Integration

### Purpose
- **Service Discovery**: Components discover each other
- **Ring Coordination**: Distributed ring management for sharding
- **Key-Value Store**: Shared configuration and state

### Configuration
All components use Consul KV store:
```yaml
ring:
  kvstore:
    store: consul
    consul:
      host: consul.oculus.svc.cluster.local:8500
      http_client_timeout: 20s
      consistent_reads: true
```

### Deployment
Consul runs as a 3-node StatefulSet for high availability:
```bash
kubectl apply -k k8s/consul/
```

## Deployment Options

### Option 1: Microservices Mode (Recommended)
```bash
./scripts/deploy-microservices.sh
```
- Deploys Consul first
- Deploys all components in microservice mode
- Best for production

### Option 2: Monolithic Mode (Legacy)
```bash
./scripts/deploy.sh
```
- Uses old `target: all` mode
- Memberlist for service discovery
- Simpler but less scalable

## Service Endpoints

### Write Endpoints (Agents)
- **Metrics**: `mimir-distributor:8080` or `mimir:8080`
- **Logs**: `loki-distributor:3100` or `loki:3100`
- **Traces**: `tempo-distributor:4317` or `tempo:4317`

### Query Endpoints (Grafana)
- **Metrics**: `mimir-query-frontend:8080` or `mimir:8080`
- **Logs**: `loki-query-frontend:3100` or `loki:3100`
- **Traces**: `tempo-querier:3200` or `tempo:3200`

## Benefits

1. **Independent Scaling**: Scale each microservice based on its load
2. **Resource Optimization**: Allocate resources where needed
3. **Fault Isolation**: Failure in one microservice doesn't affect others
4. **Performance**: Optimized resource allocation per function
5. **Flexibility**: Deploy only needed components

## Migration Path

To migrate from monolithic to microservices:

1. Deploy Consul
2. Deploy microservices (they can coexist with monolithic)
3. Update Grafana datasources
4. Verify functionality
5. Remove monolithic deployments

## Monitoring

Monitor each microservice independently:

```bash
# Check Mimir microservices
kubectl get pods -n oculus -l app=mimir

# Check Loki microservices
kubectl get pods -n oculus -l app=loki

# Check Tempo microservices
kubectl get pods -n oculus -l app=tempo

# Check Consul
kubectl get pods -n oculus -l app=consul
```

## Performance Tuning

### High Write Load
- Scale distributors: `kubectl scale deployment mimir-distributor -n oculus --replicas=5`
- Scale ingesters: `kubectl scale statefulset mimir-ingester -n oculus --replicas=5`

### High Query Load
- Scale queriers: `kubectl scale deployment mimir-querier -n oculus --replicas=5`
- Scale query-frontends: `kubectl scale deployment mimir-query-frontend -n oculus --replicas=3`

### Large Storage
- Scale store-gateways: `kubectl scale statefulset mimir-store-gateway -n oculus --replicas=5`

## Files Structure

```
k8s/
├── consul/                    # Consul deployment
│   ├── namespace.yaml
│   ├── rbac.yaml
│   ├── configmap.yaml
│   ├── service.yaml
│   └── statefulset.yaml
├── mimir/                     # Mimir microservices
│   ├── distributor-*.yaml
│   ├── ingester-*.yaml
│   ├── querier-*.yaml
│   ├── query-frontend-*.yaml
│   ├── store-gateway-*.yaml
│   ├── compactor-*.yaml
│   └── microservices-*.yaml
├── loki/                      # Loki microservices
│   ├── distributor-*.yaml
│   ├── ingester-*.yaml
│   ├── querier-*.yaml
│   ├── query-frontend-*.yaml
│   ├── compactor-*.yaml
│   └── microservices-*.yaml
└── tempo/                     # Tempo microservices
    ├── distributor-*.yaml
    ├── ingester-*.yaml
    ├── querier-*.yaml
    ├── compactor-*.yaml
    └── microservices-*.yaml
```

## Next Steps

1. Deploy Consul cluster
2. Deploy microservices using the provided scripts
3. Monitor component health
4. Scale based on actual load
5. Tune resource limits as needed

