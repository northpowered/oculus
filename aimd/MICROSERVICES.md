# Oculus Microservices Architecture

Oculus components are deployed in **microservice mode** for better scalability, performance, and resource utilization. Each component is split into independent microservices that can be scaled independently.

## Architecture Overview

### Service Discovery with Consul

All Oculus microservices use **Consul** for service discovery and ring coordination. Consul provides:
- Distributed key-value store for ring management
- Service discovery and health checking
- Consistent reads for coordination

### Component Microservices

#### Mimir (Metrics)

Mimir is split into 6 microservices:

1. **Distributor** (Deployment, 3 replicas)
   - Receives metrics via remote write API
   - Routes to ingesters
   - Scales with write load

2. **Ingester** (StatefulSet, 3 replicas)
   - Writes metrics to storage
   - Maintains in-memory state
   - Scales for retention capacity

3. **Querier** (Deployment, 3 replicas)
   - Handles query requests
   - Reads from ingesters and store gateway
   - Scales with query load

4. **Query Frontend** (Deployment, 2 replicas)
   - Query optimization and caching
   - Splits large queries
   - Main entry point for queries

5. **Store Gateway** (StatefulSet, 3 replicas)
   - Reads from object storage
   - Serves historical data
   - Scales for storage size

6. **Compactor** (StatefulSet, 1 replica)
   - Compacts and deduplicates data
   - Manages retention
   - Single instance for consistency

#### Loki (Logs)

Loki is split into 5 microservices:

1. **Distributor** (Deployment, 3 replicas)
   - Receives log streams
   - Routes to ingesters
   - Scales with write load

2. **Ingester** (StatefulSet, 3 replicas)
   - Writes logs to storage
   - Maintains in-memory state
   - Scales for retention capacity

3. **Querier** (Deployment, 3 replicas)
   - Handles log queries
   - Reads from ingesters and storage
   - Scales with query load

4. **Query Frontend** (Deployment, 2 replicas)
   - Query optimization
   - Main entry point for queries

5. **Compactor** (StatefulSet, 1 replica)
   - Compacts index and chunks
   - Manages retention
   - Single instance for consistency

#### Tempo (Traces)

Tempo is split into 4 microservices:

1. **Distributor** (Deployment, 3 replicas)
   - Receives traces (OTLP, Jaeger, Zipkin)
   - Routes to ingesters
   - Scales with ingestion rate

2. **Ingester** (StatefulSet, 3 replicas)
   - Writes traces to storage
   - Maintains in-memory state
   - Scales for retention capacity

3. **Querier** (Deployment, 3 replicas)
   - Handles trace queries
   - Reads from ingesters and storage
   - Scales with query load

4. **Compactor** (StatefulSet, 1 replica)
   - Compacts trace data
   - Manages retention
   - Single instance for consistency

## Deployment

### Prerequisites

- Consul must be deployed first (for service discovery)
- S3-compatible storage configured
- Kubernetes cluster with sufficient resources

### Quick Deploy

```bash
# Deploy everything in microservices mode
./scripts/deploy-microservices.sh
```

### Manual Deployment

```bash
# 1. Deploy Consul
kubectl apply -k k8s/consul/

# 2. Wait for Consul to be ready
kubectl wait --for=condition=ready pod -l app=consul -n oculus --timeout=300s

# 3. Deploy Mimir microservices
kubectl apply -k k8s/mimir/ -f k8s/mimir/microservices-kustomization.yaml

# 4. Deploy Loki microservices
kubectl apply -k k8s/loki/ -f k8s/loki/microservices-kustomization.yaml

# 5. Deploy Tempo microservices
kubectl apply -k k8s/tempo/ -f k8s/tempo/microservices-kustomization.yaml

# 6. Deploy Grafana
kubectl apply -k k8s/grafana/
```

## Service Endpoints

### Main Services (Route to Query Frontends)

- **Mimir**: `mimir:8080` → routes to `mimir-query-frontend`
- **Loki**: `loki:3100` → routes to `loki-query-frontend`
- **Tempo**: `tempo:3200` → routes to `tempo-distributor` (for ingestion) and `tempo-querier` (for queries)

### Component-Specific Services

#### Mimir
- `mimir-distributor:8080` - Write metrics
- `mimir-query-frontend:8080` - Query metrics (recommended)
- `mimir-querier:8080` - Direct query access
- `mimir-ingester:8080` - Internal
- `mimir-store-gateway:8080` - Internal
- `mimir-compactor:8080` - Internal

#### Loki
- `loki-distributor:3100` - Write logs
- `loki-query-frontend:3100` - Query logs (recommended)
- `loki-querier:3100` - Direct query access
- `loki-ingester:3100` - Internal
- `loki-compactor:3100` - Internal

#### Tempo
- `tempo-distributor:4317` - Write traces (OTLP gRPC)
- `tempo-distributor:4318` - Write traces (OTLP HTTP)
- `tempo-distributor:14268` - Write traces (Jaeger Thrift)
- `tempo-distributor:14250` - Write traces (Jaeger gRPC)
- `tempo-distributor:9411` - Write traces (Zipkin)
- `tempo-querier:3200` - Query traces

## Scaling

### Horizontal Scaling

Scale individual microservices based on load:

```bash
# Scale Mimir distributors (for high write load)
kubectl scale deployment mimir-distributor -n oculus --replicas=5

# Scale Mimir queriers (for high query load)
kubectl scale deployment mimir-querier -n oculus --replicas=5

# Scale Loki distributors
kubectl scale deployment loki-distributor -n oculus --replicas=5

# Scale Tempo distributors
kubectl scale deployment tempo-distributor -n oculus --replicas=5
```

### Vertical Scaling

Update resource requests/limits in Deployment/StatefulSet files:

```bash
# Edit deployment
kubectl edit deployment mimir-distributor -n oculus
```

### Scaling Guidelines

- **Distributors**: Scale based on write throughput
- **Queriers**: Scale based on query load
- **Query Frontends**: Scale for query optimization (2-3 usually sufficient)
- **Ingesters**: Scale based on retention and memory (StatefulSet)
- **Store Gateways**: Scale based on storage size (StatefulSet)
- **Compactors**: Usually 1 instance (StatefulSet)

## Consul Integration

### Configuration

All components use Consul for ring coordination:

```yaml
ring:
  kvstore:
    store: consul
    consul:
      host: consul.oculus.svc.cluster.local:8500
      http_client_timeout: 20s
      consistent_reads: true
```

### Consul UI

Access Consul UI to view services and rings:

```bash
kubectl port-forward -n oculus svc/consul-ui 8500:8500
```

Open http://localhost:8500

### Monitoring Consul

```bash
# Check Consul cluster status
kubectl exec -n oculus consul-0 -- consul members

# Check services
kubectl exec -n oculus consul-0 -- consul catalog services

# Check key-value store
kubectl exec -n oculus consul-0 -- consul kv get -recurse
```

## Benefits of Microservice Mode

1. **Independent Scaling**: Scale each component based on its specific load
2. **Resource Optimization**: Allocate resources where needed
3. **Fault Isolation**: Failure in one microservice doesn't affect others
4. **Performance**: Optimized resource allocation per function
5. **Flexibility**: Deploy only needed components

## Migration from Monolithic Mode

To migrate from monolithic (`target: all`) to microservice mode:

1. **Backup configuration**: Save current ConfigMaps
2. **Deploy Consul**: Required for microservice mode
3. **Deploy microservices**: Use microservices manifests
4. **Update Grafana datasources**: Point to query-frontend services
5. **Verify**: Check all microservices are running
6. **Remove old deployments**: Delete monolithic StatefulSets

## Troubleshooting

### Microservice Not Starting

```bash
# Check specific microservice logs
kubectl logs -n oculus -l app=mimir,component=distributor

# Check all microservices
kubectl get pods -n oculus -l app=mimir
```

### Consul Connection Issues

```bash
# Test Consul connectivity
kubectl run -it --rm test --image=curlimages/curl --restart=Never -- \
  curl http://consul.oculus.svc.cluster.local:8500/v1/status/leader

# Check Consul logs
kubectl logs -n oculus consul-0
```

### Ring Coordination Issues

```bash
# Check ring status in Consul
kubectl exec -n oculus consul-0 -- consul kv get -recurse | grep ring

# Check component logs for ring errors
kubectl logs -n oculus -l app=mimir,component=ingester | grep -i ring
```

## Performance Tuning

### Distributor Tuning

- Increase replicas for high write throughput
- Adjust `ingestion_rate` limits
- Monitor distributor metrics

### Querier Tuning

- Increase replicas for high query load
- Adjust `max_query_parallelism`
- Enable query result caching

### Ingester Tuning

- Scale based on memory usage
- Adjust `max_chunk_age` for write patterns
- Monitor ingester metrics

## Best Practices

1. **Start Small**: Begin with default replicas, scale as needed
2. **Monitor**: Use Prometheus to monitor each microservice
3. **Consul Health**: Monitor Consul cluster health
4. **Resource Limits**: Set appropriate limits for each microservice
5. **Gradual Scaling**: Scale gradually and monitor impact

## References

- [Mimir Microservices](https://grafana.com/docs/mimir/latest/operators-guide/architecture/components/)
- [Loki Microservices](https://grafana.com/docs/loki/latest/operations/microservices-mode/)
- [Tempo Architecture](https://grafana.com/docs/tempo/latest/architecture/)
- [Consul Documentation](https://www.consul.io/docs)

