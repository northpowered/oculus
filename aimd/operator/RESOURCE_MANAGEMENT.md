# Resource and HPA Management in Oculus Operator

The Oculus operator manages resource requests/limits and Horizontal Pod Autoscalers (HPA) for all Oculus component microservices through the `OculusPlatform` CRD specification.

## Resource Configuration

### Resource Structure

Resources are configured per component and apply to all microservices of that component:

```yaml
spec:
  mimir:
    resources:
      requests:
        cpu: "200m"
        memory: "512Mi"
      limits:
        cpu: "1000m"
        memory: "2Gi"
```

### Resource Fields

- **`requests`**: Resource requests (guaranteed resources)
  - `cpu`: CPU request (e.g., `"200m"`, `"1"`)
  - `memory`: Memory request (e.g., `"512Mi"`, `"2Gi"`)
- **`limits`**: Resource limits (maximum resources)
  - `cpu`: CPU limit (e.g., `"1000m"`, `"2"`)
  - `memory`: Memory limit (e.g., `"2Gi"`, `"4Gi"`)

### Component Microservices

Resources configured for a component apply to all its microservices:

**Mimir**:
- `mimir-distributor` (Deployment)
- `mimir-ingester` (StatefulSet)
- `mimir-querier` (Deployment)
- `mimir-query-frontend` (Deployment)
- `mimir-store-gateway` (StatefulSet)
- `mimir-compactor` (StatefulSet)

**Loki**:
- `loki-distributor` (Deployment)
- `loki-ingester` (StatefulSet)
- `loki-querier` (Deployment)
- `loki-query-frontend` (Deployment)
- `loki-compactor` (StatefulSet)

**Tempo**:
- `tempo-distributor` (Deployment)
- `tempo-ingester` (StatefulSet)
- `tempo-querier` (Deployment)
- `tempo-compactor` (StatefulSet)

**Grafana**:
- `grafana` (Deployment)

**Consul**:
- `consul` (StatefulSet)

**MinIO**:
- `minio` (StatefulSet)

## HPA Configuration

### HPA Structure

Horizontal Pod Autoscalers can be enabled per component:

```yaml
spec:
  mimir:
    hpa:
      enabled: true
      minReplicas: 2
      maxReplicas: 10
      targetCpuUtilization: 70
      targetMemoryUtilization: 80
```

### HPA Fields

- **`enabled`**: Enable HPA for this component (default: `false`)
- **`minReplicas`**: Minimum number of replicas (default: `1`)
- **`maxReplicas`**: Maximum number of replicas (default: `10`, max: `100`)
- **`targetCpuUtilization`**: Target CPU utilization percentage (1-100)
- **`targetMemoryUtilization`**: Target memory utilization percentage (1-100)

### HPA Behavior

The operator configures HPA with intelligent scaling behavior:

**Scale Down**:
- Stabilization window: 5 minutes
- Policy: Scale down by 50% per minute

**Scale Up**:
- Stabilization window: 0 (immediate)
- Policies:
  - Scale up by 100% per 15 seconds
  - Scale up by 4 pods per 15 seconds
- Select policy: `Max` (use the more aggressive policy)

### HPA Scope

When HPA is enabled for a component, it creates HPAs for all **Deployments** of that component. StatefulSets are not managed by HPA (they use fixed replicas).

**Mimir HPAs** (when enabled):
- `mimir-distributor-hpa`
- `mimir-querier-hpa`
- `mimir-query-frontend-hpa`

**Loki HPAs** (when enabled):
- `loki-distributor-hpa`
- `loki-querier-hpa`
- `loki-query-frontend-hpa`

**Tempo HPAs** (when enabled):
- `tempo-distributor-hpa`
- `tempo-querier-hpa`

**Grafana HPA** (when enabled):
- `grafana-hpa`

## Example Configuration

### Full Example

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-production
spec:
  namespace: oculus-prod
  mimir:
    enabled: true
    replicas: 3
    version: "2.15.0"
    resources:
      requests:
        cpu: "200m"
        memory: "512Mi"
      limits:
        cpu: "1000m"
        memory: "2Gi"
    hpa:
      enabled: true
      minReplicas: 2
      maxReplicas: 10
      targetCpuUtilization: 70
      targetMemoryUtilization: 80
  loki:
    enabled: true
    replicas: 3
    version: "2.9.0"
    resources:
      requests:
        cpu: "200m"
        memory: "512Mi"
      limits:
        cpu: "1000m"
        memory: "2Gi"
    hpa:
      enabled: true
      minReplicas: 2
      maxReplicas: 10
      targetCpuUtilization: 70
  tempo:
    enabled: true
    replicas: 3
    version: "2.3.0"
    resources:
      requests:
        cpu: "200m"
        memory: "512Mi"
      limits:
        cpu: "1000m"
        memory: "2Gi"
  grafana:
    enabled: true
    replicas: 2
    version: "10.2.0"
    resources:
      requests:
        cpu: "100m"
        memory: "128Mi"
      limits:
        cpu: "500m"
        memory: "512Mi"
```

## Best Practices

### Resource Sizing

1. **Start Conservative**: Begin with lower requests and monitor
2. **Set Limits**: Always set limits to prevent resource exhaustion
3. **Monitor Usage**: Use metrics to adjust resources over time
4. **Component-Specific**: Different components have different resource needs:
   - **Ingesters**: Higher memory (data buffering)
   - **Queriers**: Higher CPU (query processing)
   - **Compactors**: Higher CPU and memory (compaction work)

### HPA Configuration

1. **Enable Selectively**: Enable HPA only for components that need autoscaling
2. **Set Realistic Targets**: 70-80% CPU/memory utilization is a good starting point
3. **Min Replicas**: Set min replicas based on availability requirements
4. **Max Replicas**: Set max replicas based on cluster capacity
5. **StatefulSets**: Remember that StatefulSets (ingesters, compactors) don't use HPA

### Resource Recommendations

**Mimir**:
- Distributor: 200m CPU, 512Mi memory
- Ingester: 500m CPU, 2Gi memory
- Querier: 500m CPU, 1Gi memory
- Query Frontend: 200m CPU, 512Mi memory
- Store Gateway: 200m CPU, 512Mi memory
- Compactor: 500m CPU, 1Gi memory

**Loki**:
- Distributor: 200m CPU, 512Mi memory
- Ingester: 500m CPU, 2Gi memory
- Querier: 500m CPU, 1Gi memory
- Query Frontend: 200m CPU, 512Mi memory
- Compactor: 500m CPU, 1Gi memory

**Tempo**:
- Distributor: 200m CPU, 512Mi memory
- Ingester: 500m CPU, 2Gi memory
- Querier: 500m CPU, 1Gi memory
- Compactor: 500m CPU, 1Gi memory

## Troubleshooting

### Resources Not Applied

```bash
# Check deployment resources
kubectl get deployment mimir-distributor -n oculus -o jsonpath='{.spec.template.spec.containers[0].resources}'

# Check operator logs
kubectl logs -n oculus-operator deployment/oculus-operator | grep resources
```

### HPA Not Scaling

```bash
# Check HPA status
kubectl get hpa -n oculus

# Describe HPA
kubectl describe hpa mimir-distributor -n oculus

# Check HPA events
kubectl get events -n oculus --field-selector involvedObject.name=mimir-distributor
```

### Resource Constraints

```bash
# Check pod resource usage
kubectl top pods -n oculus

# Check node resources
kubectl top nodes

# Check for OOMKilled pods
kubectl get pods -n oculus | grep OOMKilled
```

## Migration

### Adding Resources to Existing Deployment

1. Update CRD:
   ```yaml
   spec:
     mimir:
       resources:
         requests:
           cpu: "200m"
           memory: "512Mi"
         limits:
           cpu: "1000m"
           memory: "2Gi"
   ```

2. Apply:
   ```bash
   kubectl apply -f oculus-platform.yaml
   ```

3. Operator will update all microservices automatically

### Enabling HPA

1. Update CRD:
   ```yaml
   spec:
     mimir:
       hpa:
         enabled: true
         minReplicas: 2
         maxReplicas: 10
         targetCpuUtilization: 70
   ```

2. Apply:
   ```bash
   kubectl apply -f oculus-platform.yaml
   ```

3. Operator will create HPAs for all Deployments

### Disabling HPA

1. Update CRD:
   ```yaml
   spec:
     mimir:
       hpa:
         enabled: false
   ```

2. Apply:
   ```bash
   kubectl apply -f oculus-platform.yaml
   ```

3. Operator will delete existing HPAs

