# Grafana Loki

Grafana Loki is a log aggregation system designed to store and query logs efficiently.

## Overview

Loki is inspired by Prometheus but designed for logs. It indexes only metadata (labels) rather than full-text content, making it highly cost-effective and performant.

### Key Features

- **Cost-Effective**: Only indexes metadata, not log content
- **Prometheus-like Labels**: Uses familiar label-based indexing
- **LogQL**: Powerful query language for log exploration
- **Multi-tenant**: Native tenant isolation support
- **Horizontal Scaling**: Scale ingestion and queries independently
- **S3 Storage**: Stores compressed logs in object storage

## Configuration

### Basic Configuration

```yaml
spec:
  loki:
    enabled: true
    replicas: 3
    version: "2.9.0"
```

### Production Configuration

```yaml
spec:
  loki:
    enabled: true
    replicas: 5
    version: "2.9.0"
    
    resources:
      requests:
        cpu: 500m
        memory: 1Gi
      limits:
        cpu: 2000m
        memory: 4Gi
    
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 10
      targetCpuUtilization: 70
      targetMemoryUtilization: 80
```

## Resource Requirements

### Sizing Guidelines

| Deployment Size | Log Volume/day | Ingestion Rate | CPU/replica | Memory/replica | Replicas |
|-----------------|----------------|----------------|-------------|----------------|----------|
| Small | <10GB | <1MB/s | 300m | 512Mi | 1-2 |
| Medium | 10-100GB | 1-10MB/s | 500m-1 core | 1-2Gi | 3-5 |
| Large | >100GB | >10MB/s | 1-2 cores | 2-4Gi | 5-10 |

### Storage Requirements

- **Compression**: Loki compresses logs 10:1 on average
- **10GB/day raw logs**: ~1GB/day in S3
- **100GB/day raw logs**: ~10GB/day in S3

## Sending Logs to Loki

### Using Promtail

```yaml
# promtail-config.yaml
server:
  http_listen_port: 9080

positions:
  filename: /tmp/positions.yaml

clients:
  - url: http://gateway.oculus.svc.cluster.local/loki/api/v1/push
    tenant_id: default

scrape_configs:
  - job_name: system
    static_configs:
      - targets:
          - localhost
        labels:
          job: varlogs
          __path__: /var/log/*.log
```

### Using Grafana Alloy

```alloy
loki.write "oculus" {
  endpoint {
    url = "http://gateway.oculus.svc.cluster.local/loki/api/v1/push"
    
    headers = {
      "X-Scope-OrgID" = "default",
    }
  }
}

loki.source.file "logs" {
  targets = [
    {__path__ = "/var/log/*.log", job = "varlogs"},
  ]
  forward_to = [loki.write.oculus.receiver]
}
```

### Using Docker

```yaml
# docker-compose.yml
version: "3"
services:
  app:
    logging:
      driver: loki
      options:
        loki-url: "http://gateway.oculus.svc.cluster.local/loki/api/v1/push"
        loki-tenant-id: "default"
```

### Using curl

```bash
curl -X POST http://gateway.oculus.svc.cluster.local/loki/api/v1/push \
  -H "Content-Type: application/json" \
  -H "X-Scope-OrgID: default" \
  -d '{
    "streams": [
      {
        "stream": {
          "job": "test",
          "level": "info"
        },
        "values": [
          ["'$(date +%s)000000000'", "Test log message"]
        ]
      }
    ]
  }'
```

## Querying Logs

### Using Grafana

1. Open Grafana
2. Go to **Explore**
3. Select **Loki** datasource
4. Enter LogQL query

### LogQL Examples

```logql
# All logs for a job
{job="varlogs"}

# Logs with specific level
{job="varlogs"} |= "error"

# Logs NOT containing a string
{job="varlogs"} != "debug"

# Regex filter
{job="varlogs"} |~ "error|warn"

# JSON parsing
{job="api"} | json | level="error"

# Rate of log lines
rate({job="varlogs"}[5m])

# Count by level
sum by (level) (rate({job="api"} | json [5m]))
```

### Using API

```bash
# Query logs
curl -G http://gateway.oculus.svc.cluster.local/loki/api/v1/query \
  -H "X-Scope-OrgID: default" \
  --data-urlencode 'query={job="varlogs"}' \
  --data-urlencode 'limit=100'

# Query range
curl -G http://gateway.oculus.svc.cluster.local/loki/api/v1/query_range \
  -H "X-Scope-OrgID: default" \
  --data-urlencode 'query=rate({job="varlogs"}[5m])' \
  --data-urlencode 'start=2024-01-01T00:00:00Z' \
  --data-urlencode 'end=2024-01-01T01:00:00Z'
```

## Performance Tuning

### Label Strategy

!!! tip "Label Best Practices"
    - Use labels for **indexing**, not for unique values
    - Keep label cardinality low (<100 values per label)
    - Good labels: `environment`, `app`, `level`
    - Bad labels: `request_id`, `user_id`, `timestamp`

```yaml
# Good labeling
{
  job="api",
  environment="production",
  level="error"
}

# Bad labeling (high cardinality)
{
  request_id="uuid-123",  # DON'T DO THIS
  user_id="12345"         # DON'T DO THIS
}
```

### Query Optimization

1. **Use specific labels**: Narrow down with labels first
2. **Limit time range**: Query shorter time periods
3. **Use filters**: Apply line filters early in query
4. **Avoid regex**: Use literal strings when possible

```logql
# Good: Specific labels + filters
{job="api", environment="prod"} |= "error" | json

# Bad: Too broad, slow
{} |~ "error.*"
```

### Horizontal Pod Autoscaling

```yaml
spec:
  loki:
    hpa:
      enabled: true
      minReplicas: 3
      maxReplicas: 10
      targetCpuUtilization: 70
```

## Data Retention

Configure retention via S3 lifecycle policies:

```yaml
spec:
  storage:
    s3:
      components:
        loki:
          bucket: logs
          # Set retention in S3 bucket lifecycle rules
```

Typical retention periods:
- **Development**: 7-30 days
- **Production**: 30-90 days
- **Compliance**: 1-7 years

## Monitoring Loki

### Key Metrics

```promql
# Ingestion rate
rate(loki_distributor_lines_received_total[5m])

# Ingestion bytes
rate(loki_distributor_bytes_received_total[5m])

# Query latency
histogram_quantile(0.99, rate(loki_request_duration_seconds_bucket[5m]))

# Active streams
loki_ingester_streams

# Memory usage
container_memory_usage_bytes{pod=~"loki-.*"}
```

### Health Checks

```bash
# Check health
curl http://loki.oculus.svc.cluster.local:3100/ready

# Check metrics
curl http://loki.oculus.svc.cluster.local:3100/metrics
```

## Troubleshooting

### High Memory Usage

**Symptoms**: Loki pods running out of memory

**Solutions**:
1. Reduce stream cardinality (fewer unique label combinations)
2. Increase memory limits
3. Scale horizontally with more replicas
4. Flush logs to S3 more frequently

### Slow Queries

**Symptoms**: Grafana queries timing out

**Solutions**:
1. Use more specific labels
2. Reduce time range
3. Avoid expensive regex operations
4. Add query replicas

### Missing Logs

**Symptoms**: Expected logs not appearing

**Solutions**:
1. Check log shipper configuration
2. Verify tenant header (X-Scope-OrgID)
3. Check Loki logs for errors
4. Verify network connectivity

```bash
# Check Loki logs
kubectl logs -n oculus -l app=loki --tail=100

# Check ingestion stats
curl http://loki.oculus.svc.cluster.local:3100/metrics | grep loki_distributor
```

### Out of Order Logs

**Symptoms**: Logs rejected with "out of order" errors

**Solutions**:
1. Ensure log timestamps are monotonic
2. Buffer logs before sending
3. Use proper timestamp format
4. Check for clock skew

## Best Practices

### Log Structure

1. **Use structured logging**: JSON format preferred
2. **Include context**: Add relevant fields
3. **Consistent levels**: Use standard levels (debug, info, warn, error)
4. **Avoid PII**: Don't log sensitive information

```json
// Good structured log
{
  "timestamp": "2024-01-01T12:00:00Z",
  "level": "error",
  "message": "Failed to process request",
  "service": "api",
  "error": "connection timeout",
  "duration_ms": 5000
}
```

### Label Design

```yaml
# Good: Low cardinality labels
labels:
  job: "api"
  environment: "production"
  region: "us-east-1"
  level: "error"

# Bad: High cardinality labels
labels:
  request_id: "uuid-123"    # Too many unique values
  user_id: "12345"          # Too many unique values
```

### Query Patterns

```logql
# Start specific, then filter
{job="api", environment="prod"} 
  |= "error" 
  | json 
  | duration > 1s

# Use aggregations for metrics
sum by (level) (
  rate({job="api"}[5m])
)
```

## Advanced Configuration

### Custom Storage Backend

```yaml
spec:
  storage:
    s3:
      components:
        loki:
          bucket: custom-logs-bucket
          endpoint: s3.custom-region.amazonaws.com
          region: custom-region
```

### High Availability

```yaml
spec:
  loki:
    replicas: 5
    resources:
      requests:
        cpu: 1000m
        memory: 2Gi
    hpa:
      enabled: true
      minReplicas: 5
      maxReplicas: 15
```

## Next Steps

- :material-chart-line: [Configure Mimir](mimir.md) for metrics
- :material-graphql: [Configure Tempo](tempo.md) for traces
- :material-chart-areaspline: [View logs in Grafana](grafana.md)
- :material-database: [Storage configuration](../storage.md)

