# Grafana Mimir

Grafana Mimir is a scalable, long-term storage solution for Prometheus metrics.

## Overview

Mimir provides horizontally scalable, highly available Prometheus-compatible metrics storage with multi-tenancy support. It's designed to handle millions of active series and long-term retention.

### Key Features

- **Prometheus Compatible**: Drop-in replacement for Prometheus remote write
- **Horizontal Scaling**: Scale ingestion and queries independently
- **Long-term Storage**: Store metrics for years in object storage
- **High Cardinality**: Handle millions of active series
- **Multi-tenant**: Native tenant isolation
- **Query Performance**: Fast queries even on large datasets

## Configuration

### Basic Configuration

```yaml
spec:
  mimir:
    enabled: true
    replicas: 3
    version: "2.15.0"
```

### Production Configuration

```yaml
spec:
  mimir:
    enabled: true
    replicas: 5
    version: "2.15.0"
    
    resources:
      requests:
        cpu: 1000m
        memory: 2Gi
      limits:
        cpu: 4000m
        memory: 8Gi
    
    hpa:
      enabled: true
      minReplicas: 5
      maxReplicas: 15
      targetCpuUtilization: 70
      targetMemoryUtilization: 80
```

## Resource Requirements

### Sizing Guidelines

| Deployment Size | Active Series | Samples/sec | CPU/replica | Memory/replica | Replicas |
|-----------------|---------------|-------------|-------------|----------------|----------|
| Small | <1M | <100K | 500m | 1Gi | 1-2 |
| Medium | 1M-10M | 100K-1M | 1-2 cores | 2-4Gi | 3-5 |
| Large | >10M | >1M | 2-4 cores | 4-8Gi | 5-15 |

### Storage Requirements

Mimir stores data in two locations:

1. **Memory Cache**: Recent data for fast queries
2. **Object Storage (S3)**: Long-term data blocks

Typical storage usage:
- **1M active series**: ~10GB/day in S3
- **10M active series**: ~100GB/day in S3

## Sending Metrics to Mimir

### Using Prometheus Remote Write

Configure Prometheus to write to Oculus Gateway:

```yaml
# prometheus.yml
remote_write:
  - url: http://gateway.oculus.svc.cluster.local/prometheus/api/v1/push
    headers:
      X-Scope-OrgID: default  # Tenant ID
```

### Using Grafana Alloy

```alloy
prometheus.remote_write "oculus" {
  endpoint {
    url = "http://gateway.oculus.svc.cluster.local/prometheus/api/v1/push"
    
    headers = {
      "X-Scope-OrgID" = "default",
    }
  }
}
```

### Using curl

```bash
# Example metric push
curl -X POST http://gateway.oculus.svc.cluster.local/prometheus/api/v1/push \
  -H "Content-Type: application/x-protobuf" \
  -H "X-Scope-OrgID: default" \
  --data-binary @metrics.pb
```

## Querying Metrics

### Using Grafana

Mimir datasource is automatically configured in Grafana:

1. Open Grafana
2. Go to **Explore**
3. Select **Mimir** datasource
4. Enter PromQL query

### PromQL Examples

```promql
# CPU usage
rate(cpu_usage_seconds_total[5m])

# Memory usage by pod
container_memory_usage_bytes{pod=~".*"}

# Request rate
rate(http_requests_total[5m])

# Error rate
rate(http_requests_total{status="500"}[5m])
```

### Using API

```bash
# Query metrics
curl -G http://gateway.oculus.svc.cluster.local/prometheus/api/v1/query \
  -H "X-Scope-OrgID: default" \
  --data-urlencode 'query=up'

# Query range
curl -G http://gateway.oculus.svc.cluster.local/prometheus/api/v1/query_range \
  -H "X-Scope-OrgID: default" \
  --data-urlencode 'query=rate(http_requests_total[5m])' \
  --data-urlencode 'start=2024-01-01T00:00:00Z' \
  --data-urlencode 'end=2024-01-01T01:00:00Z' \
  --data-urlencode 'step=15s'
```

## Performance Tuning

### Horizontal Pod Autoscaling

Enable HPA for automatic scaling based on load:

```yaml
spec:
  mimir:
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 10
      targetCpuUtilization: 70
      targetMemoryUtilization: 80
```

### Cardinality Management

Monitor and control metric cardinality:

```promql
# Check active series count
sum(mimir_ingester_active_series)

# Series by metric name
topk(10, count by (__name__)({__name__!=""}))

# Series by job
topk(10, count by (job)({__name__!=""}))
```

!!! warning "High Cardinality"
    High cardinality (>10M series) can impact performance and cost.
    Use label limits and metric relabeling to control cardinality.

### Query Optimization

1. **Use recording rules**: Pre-compute expensive queries
2. **Limit time range**: Query shorter time ranges
3. **Use aggregation**: Aggregate before querying when possible
4. **Cache results**: Enable query caching in Grafana

## Data Retention

Mimir stores data in blocks with configurable retention:

- **Default retention**: Determined by S3 bucket lifecycle policies
- **Block size**: 2 hours of data per block
- **Compaction**: Automatic background compaction

Configure retention in S3:

```yaml
spec:
  storage:
    s3:
      components:
        mimir:
          bucket: metrics
          # Use S3 lifecycle policies for retention
```

## Monitoring Mimir

### Key Metrics

Monitor these metrics in Grafana:

```promql
# Ingestion rate
rate(mimir_distributor_samples_in_total[5m])

# Query latency
histogram_quantile(0.99, rate(mimir_query_frontend_duration_seconds_bucket[5m]))

# Active series
mimir_ingester_active_series

# Memory usage
container_memory_usage_bytes{pod=~"mimir-.*"}

# CPU usage
rate(container_cpu_usage_seconds_total{pod=~"mimir-.*"}[5m])
```

### Health Checks

```bash
# Check Mimir health
curl http://mimir.oculus.svc.cluster.local:8080/ready

# Check metrics
curl http://mimir.oculus.svc.cluster.local:8080/metrics
```

## Troubleshooting

### High Memory Usage

**Symptoms**: Mimir pods running out of memory

**Solutions**:
1. Increase memory limits
2. Reduce active series (cardinality)
3. Enable HPA for more replicas
4. Tune cache settings

### Slow Queries

**Symptoms**: Grafana queries timing out

**Solutions**:
1. Reduce query time range
2. Use recording rules
3. Add more query replicas
4. Optimize PromQL queries

### Ingestion Lag

**Symptoms**: Metrics delayed or dropped

**Solutions**:
1. Scale up replicas
2. Increase CPU/memory resources
3. Check network connectivity
4. Verify S3 write performance

### Missing Metrics

**Symptoms**: Expected metrics not appearing

**Solutions**:
1. Check Prometheus remote write configuration
2. Verify tenant header (X-Scope-OrgID)
3. Check Mimir logs for errors
4. Verify network connectivity

```bash
# Check Mimir logs
kubectl logs -n oculus -l app=mimir --tail=100

# Check ingestion stats
curl http://mimir.oculus.svc.cluster.local:8080/ingester/ring
```

## Best Practices

### Labels

1. **Keep cardinality low**: Avoid high-cardinality labels (UUIDs, timestamps)
2. **Use meaningful names**: Clear, descriptive label names
3. **Consistent naming**: Follow Prometheus naming conventions
4. **Limit label count**: Keep to <10 labels per metric

### Metric Design

1. **Use counters**: For continuously increasing values
2. **Use gauges**: For values that can go up and down
3. **Use histograms**: For distributions and percentiles
4. **Avoid metrics explosion**: Don't create metrics per user/request

### Performance

1. **Enable HPA**: Let Kubernetes scale automatically
2. **Monitor cardinality**: Regular cardinality audits
3. **Use recording rules**: Pre-compute common queries
4. **Tune retention**: Balance cost and data needs

## Advanced Configuration

### Custom Storage Backend

```yaml
spec:
  storage:
    s3:
      components:
        mimir:
          bucket: custom-metrics-bucket
          endpoint: s3.custom-region.amazonaws.com
          region: custom-region
```

### High Availability

```yaml
spec:
  mimir:
    replicas: 5  # Odd number for quorum
    resources:
      requests:
        cpu: 2000m
        memory: 4Gi
    hpa:
      enabled: true
      minReplicas: 5
      maxReplicas: 20
```

## Next Steps

- :material-text-box: [Configure Loki](loki.md) for logs
- :material-graphql: [Configure Tempo](tempo.md) for traces
- :material-chart-areaspline: [View metrics in Grafana](grafana.md)
- :material-database: [Storage configuration](../storage.md)

