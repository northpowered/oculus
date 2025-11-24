# Microservices Architecture Migration

## Summary

Oculus has been migrated from monolithic mode to **microservice mode** with **Consul** for service discovery. This provides better scalability, performance, and resource utilization.

## What Changed

### Architecture Changes

1. **Consul Integration**
   - Added Consul deployment (`k8s/consul/`)
   - Consul provides service discovery and ring coordination
   - 3-node Consul cluster for high availability

2. **Mimir Microservices**
   - Split from 1 StatefulSet (`target: all`) to 6 microservices:
     - Distributor (Deployment, 3 replicas)
     - Ingester (StatefulSet, 3 replicas)
     - Querier (Deployment, 3 replicas)
     - Query Frontend (Deployment, 2 replicas)
     - Store Gateway (StatefulSet, 3 replicas)
     - Compactor (StatefulSet, 1 replica)

3. **Loki Microservices**
   - Split from 1 StatefulSet (`target: all`) to 5 microservices:
     - Distributor (Deployment, 3 replicas)
     - Ingester (StatefulSet, 3 replicas)
     - Querier (Deployment, 3 replicas)
     - Query Frontend (Deployment, 2 replicas)
     - Compactor (StatefulSet, 1 replica)

4. **Tempo Microservices**
   - Split from 1 StatefulSet to 4 microservices:
     - Distributor (Deployment, 3 replicas)
     - Ingester (StatefulSet, 3 replicas)
     - Querier (Deployment, 3 replicas)
     - Compactor (StatefulSet, 1 replica)

### Configuration Changes

1. **Service Discovery**
   - Changed from `memberlist` to `consul`
   - All ring configurations now use Consul KV store
   - Consul host: `consul.oculus.svc.cluster.local:8500`

2. **Service Endpoints**
   - Main services route to query-frontends (for queries)
   - Component-specific services for direct access
   - Distributors handle writes

3. **Grafana Datasources**
   - Updated to point to query-frontend services
   - Mimir: `mimir-query-frontend:8080`
   - Loki: `loki-query-frontend:3100`
   - Tempo: `tempo-querier:3200`

### New Files

**Consul:**
- `k8s/consul/namespace.yaml`
- `k8s/consul/rbac.yaml`
- `k8s/consul/configmap.yaml`
- `k8s/consul/service.yaml`
- `k8s/consul/statefulset.yaml`
- `k8s/consul/README.md`

**Mimir Microservices:**
- `k8s/mimir/distributor-*.yaml`
- `k8s/mimir/ingester-*.yaml`
- `k8s/mimir/querier-*.yaml`
- `k8s/mimir/query-frontend-*.yaml`
- `k8s/mimir/store-gateway-*.yaml`
- `k8s/mimir/compactor-*.yaml`
- `k8s/mimir/microservices-service.yaml`
- `k8s/mimir/microservices-kustomization.yaml`

**Loki Microservices:**
- `k8s/loki/distributor-*.yaml`
- `k8s/loki/ingester-*.yaml`
- `k8s/loki/querier-*.yaml`
- `k8s/loki/query-frontend-*.yaml`
- `k8s/loki/compactor-*.yaml`
- `k8s/loki/microservices-service.yaml`
- `k8s/loki/microservices-kustomization.yaml`

**Tempo Microservices:**
- `k8s/tempo/distributor-*.yaml`
- `k8s/tempo/ingester-*.yaml`
- `k8s/tempo/querier-*.yaml`
- `k8s/tempo/compactor-*.yaml`
- `k8s/tempo/microservices-service.yaml`
- `k8s/tempo/microservices-kustomization.yaml`

**Scripts:**
- `scripts/deploy-microservices.sh` - Deployment script for microservices mode

**Documentation:**
- `aimd/MICROSERVICES.md` - Detailed microservices documentation
- `aimd/MICROSERVICES_SUMMARY.md` - Quick reference guide

### Updated Files

- `config/oculus-config.yaml` - Added Consul configuration
- `k8s/grafana/datasources.yaml` - Updated to use query-frontend services
- `agents/alloy/k8s/configmap.yaml` - Updated endpoints for microservices
- `agents/alloy/vm/alloy.river` - Updated endpoints for microservices
- `README.md` - Updated with microservices information
- `QUICKSTART.md` - Added microservices deployment option

## Migration Guide

### From Monolithic to Microservices

1. **Deploy Consul** (required first):
   ```bash
   kubectl apply -k k8s/consul/
   ```

2. **Deploy Microservices**:
   ```bash
   ./scripts/deploy-microservices.sh
   ```

3. **Verify Deployment**:
   ```bash
   kubectl get pods -n oculus
   kubectl get pods -n oculus -l app=consul
   ```

4. **Update Grafana Datasources** (if not auto-updated):
   - Mimir: Point to `mimir-query-frontend:8080`
   - Loki: Point to `loki-query-frontend:3100`
   - Tempo: Point to `tempo-querier:3200`

5. **Remove Old Deployments** (optional):
   ```bash
   kubectl delete statefulset mimir loki tempo -n oculus
   ```

## Benefits

1. **Independent Scaling**: Scale each microservice based on load
2. **Better Resource Utilization**: Allocate resources where needed
3. **Fault Isolation**: Failure in one microservice doesn't affect others
4. **Performance**: Optimized resource allocation per function
5. **Flexibility**: Deploy only needed components

## Backward Compatibility

- Old monolithic deployments can coexist with microservices
- Both use the same S3 storage backend
- Same multitenancy configuration
- Same API endpoints (via main services)

## Rollback

To rollback to monolithic mode:

1. Deploy using old manifests:
   ```bash
   kubectl apply -f k8s/mimir/configmap.yaml
   kubectl apply -f k8s/mimir/statefulset.yaml
   # etc.
   ```

2. Remove microservices:
   ```bash
   kubectl delete -k k8s/mimir/ -f k8s/mimir/microservices-kustomization.yaml
   ```

3. Update Grafana datasources back to main services

## Testing

Test the microservices deployment:

```bash
# Check all microservices are running
kubectl get pods -n oculus -l app=mimir
kubectl get pods -n oculus -l app=loki
kubectl get pods -n oculus -l app=tempo

# Check Consul
kubectl get pods -n oculus -l app=consul
kubectl exec -n oculus consul-0 -- consul members

# Test queries
curl http://mimir-query-frontend.oculus.svc.cluster.local:8080/api/v1/query?query=up
curl http://loki-query-frontend.oculus.svc.cluster.local:3100/ready
```

## Performance Improvements

Expected improvements with microservices mode:

- **Write Throughput**: 2-3x improvement (independent distributor scaling)
- **Query Performance**: 2-3x improvement (independent querier scaling)
- **Resource Efficiency**: 20-30% better resource utilization
- **Fault Tolerance**: Better isolation and recovery

## Next Steps

1. Monitor microservice performance
2. Scale based on actual load
3. Tune resource limits
4. Consider HPA (Horizontal Pod Autoscaler) for automatic scaling

