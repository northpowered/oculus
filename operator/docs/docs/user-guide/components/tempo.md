# Grafana Tempo

Grafana Tempo is a distributed tracing backend that provides cost-effective trace storage.

## Overview

Tempo is designed to be easy to operate and cost-effective at scale. It only requires object storage and integrates seamlessly with Grafana for trace visualization.

### Key Features

- **Easy to Operate**: Minimal configuration required
- **Cost-Effective**: Only requires object storage
- **High Volume**: Handles massive trace volumes
- **Deep Integration**: Seamless integration with Grafana, Loki, and Mimir
- **Multiple Protocols**: Supports OTLP, Jaeger, Zipkin
- **TraceQL**: Powerful query language for traces

## Configuration

### Basic Configuration

```yaml
spec:
  tempo:
    enabled: true
    replicas: 2
    version: "2.3.0"
```

### Production Configuration

```yaml
spec:
  tempo:
    enabled: true
    replicas: 3
    version: "2.3.0"
    
    resources:
      requests:
        cpu: 500m
        memory: 1Gi
      limits:
        cpu: 2000m
        memory: 4Gi
```

## Resource Requirements

### Sizing Guidelines

| Deployment Size | Traces/day | Spans/sec | CPU/replica | Memory/replica | Replicas |
|-----------------|------------|-----------|-------------|----------------|----------|
| Small | <1M | <100 | 200m | 512Mi | 1-2 |
| Medium | 1-10M | 100-1K | 500m | 1Gi | 2-3 |
| Large | >10M | >1K | 1-2 cores | 2-4Gi | 3-5 |

### Storage Requirements

- **Compression**: Traces are highly compressible
- **1M traces/day**: ~5-10GB/day in S3
- **Retention**: Typically 7-30 days (traces are ephemeral)

## Sending Traces to Tempo

### Using OpenTelemetry Collector

```yaml
# otel-collector-config.yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

exporters:
  otlp:
    endpoint: gateway.oculus.svc.cluster.local:4317
    headers:
      x-scope-orgid: default

service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [otlp]
```

### Using Jaeger

```yaml
# Jaeger remote storage
SPAN_STORAGE_TYPE=grpc-plugin
GRPC_STORAGE_PLUGIN_SERVER=gateway.oculus.svc.cluster.local:4317
GRPC_STORAGE_PLUGIN_TLS_ENABLED=false
```

### Using Application Instrumentation

=== "Python (OpenTelemetry)"

    ```python
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    
    # Configure exporter
    exporter = OTLPSpanExporter(
        endpoint="gateway.oculus.svc.cluster.local:4317",
        headers=(("x-scope-orgid", "default"),)
    )
    
    # Setup tracer
    provider = TracerProvider()
    processor = BatchSpanProcessor(exporter)
    provider.add_span_processor(processor)
    trace.set_tracer_provider(provider)
    
    # Use tracer
    tracer = trace.get_tracer(__name__)
    with tracer.start_as_current_span("operation"):
        # Your code here
        pass
    ```

=== "Go (OpenTelemetry)"

    ```go
    import (
        "go.opentelemetry.io/otel"
        "go.opentelemetry.io/otel/exporters/otlp/otlptrace/otlptracegrpc"
        sdktrace "go.opentelemetry.io/otel/sdk/trace"
    )
    
    func initTracer() {
        exporter, _ := otlptracegrpc.New(
            context.Background(),
            otlptracegrpc.WithEndpoint("gateway.oculus.svc.cluster.local:4317"),
            otlptracegrpc.WithInsecure(),
            otlptracegrpc.WithHeaders(map[string]string{
                "x-scope-orgid": "default",
            }),
        )
        
        tp := sdktrace.NewTracerProvider(
            sdktrace.WithBatcher(exporter),
        )
        otel.SetTracerProvider(tp)
    }
    ```

=== "Node.js (OpenTelemetry)"

    ```javascript
    const { OTLPTraceExporter } = require('@opentelemetry/exporter-trace-otlp-grpc');
    const { NodeTracerProvider } = require('@opentelemetry/sdk-trace-node');
    const { BatchSpanProcessor } = require('@opentelemetry/sdk-trace-base');
    
    const exporter = new OTLPTraceExporter({
      url: 'gateway.oculus.svc.cluster.local:4317',
      headers: {
        'x-scope-orgid': 'default'
      }
    });
    
    const provider = new NodeTracerProvider();
    provider.addSpanProcessor(new BatchSpanProcessor(exporter));
    provider.register();
    ```

## Querying Traces

### Using Grafana

1. Open Grafana
2. Go to **Explore**
3. Select **Tempo** datasource
4. Search by:
   - Trace ID
   - Service name
   - Operation name
   - Tags

### TraceQL Examples

```traceql
# Find traces by service
{ service.name = "api" }

# Find slow traces
{ duration > 1s }

# Find error traces
{ status = error }

# Complex query
{ service.name = "api" && duration > 500ms && status = error }

# By tag
{ http.status_code = 500 }
```

### Using API

```bash
# Search traces by TraceQL
curl -G http://gateway.oculus.svc.cluster.local/tempo/api/search \
  -H "X-Scope-OrgID: default" \
  --data-urlencode 'q={ service.name = "api" }'

# Get trace by ID
curl http://gateway.oculus.svc.cluster.local/tempo/api/traces/<trace-id> \
  -H "X-Scope-OrgID: default"
```

## Trace-Metrics-Logs Correlation

### Correlate with Logs

```logql
# Find logs for a trace
{job="api"} | json | trace_id="abc123"
```

### Correlate with Metrics

```promql
# Find metrics for a trace
http_requests_total{trace_id="abc123"}
```

### In Grafana

1. Click on a trace span
2. Select **Logs for this span**
3. See related logs automatically

## Performance Tuning

### Sampling

Control ingestion volume with sampling:

```yaml
# In OpenTelemetry Collector
processors:
  probabilistic_sampler:
    sampling_percentage: 10  # Sample 10% of traces

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [probabilistic_sampler]
      exporters: [otlp]
```

### Tail-based Sampling

```yaml
processors:
  tail_sampling:
    decision_wait: 10s
    policies:
      - name: errors
        type: status_code
        status_code: {status_codes: [ERROR]}
      - name: slow
        type: latency
        latency: {threshold_ms: 1000}
```

## Data Retention

Configure retention via S3 lifecycle policies:

```yaml
spec:
  storage:
    s3:
      components:
        tempo:
          bucket: traces
          # Set retention in S3 bucket lifecycle rules
```

Typical retention:
- **Development**: 7 days
- **Production**: 14-30 days
- **Long-term**: Usually not retained (use metrics/logs)

!!! info "Trace Retention"
    Traces are typically retained for shorter periods than metrics or logs
    due to their volume and ephemeral nature.

## Monitoring Tempo

### Key Metrics

```promql
# Ingestion rate
rate(tempo_distributor_spans_received_total[5m])

# Ingestion bytes
rate(tempo_distributor_bytes_received_total[5m])

# Query latency
histogram_quantile(0.99, rate(tempo_query_frontend_duration_seconds_bucket[5m]))

# Traces in storage
tempo_ingester_traces
```

### Health Checks

```bash
# Check health
curl http://tempo.oculus.svc.cluster.local:3200/ready

# Check metrics
curl http://tempo.oculus.svc.cluster.local:3200/metrics
```

## Troubleshooting

### Missing Traces

**Symptoms**: Expected traces not appearing

**Solutions**:
1. Verify instrumentation is working
2. Check sampling configuration
3. Verify tenant header
4. Check Tempo logs

```bash
# Check Tempo logs
kubectl logs -n oculus -l app=tempo --tail=100
```

### High Storage Usage

**Symptoms**: S3 storage growing rapidly

**Solutions**:
1. Increase sampling rate (send fewer traces)
2. Reduce retention period
3. Implement tail-based sampling
4. Remove unnecessary spans

### Slow Queries

**Symptoms**: Trace searches timing out

**Solutions**:
1. Narrow search criteria
2. Use specific service names
3. Limit time range
4. Add more replicas

## Best Practices

### Instrumentation

1. **Instrument at boundaries**: HTTP, gRPC, database calls
2. **Add context**: Include service name, environment
3. **Use semantic conventions**: Follow OpenTelemetry standards
4. **Include errors**: Always record error information

```python
# Good span attributes
with tracer.start_as_current_span("http_request") as span:
    span.set_attribute("http.method", "GET")
    span.set_attribute("http.url", "/api/users")
    span.set_attribute("http.status_code", 200)
    span.set_attribute("service.name", "api")
```

### Sampling Strategy

1. **Always sample errors**: Never drop error traces
2. **Sample by latency**: Keep slow traces
3. **Probabilistic sampling**: For high volume
4. **Tail-based sampling**: Best for production

### Query Patterns

```traceql
# Start specific
{ service.name = "api" && duration > 1s }

# Avoid broad searches
{}  # Too broad, will be slow
```

## Advanced Configuration

### Custom Storage Backend

```yaml
spec:
  storage:
    s3:
      components:
        tempo:
          bucket: custom-traces-bucket
          endpoint: s3.custom-region.amazonaws.com
          region: custom-region
```

### High Availability

```yaml
spec:
  tempo:
    replicas: 3
    resources:
      requests:
        cpu: 1000m
        memory: 2Gi
```

## Next Steps

- :material-chart-line: [Configure Mimir](mimir.md) for metrics correlation
- :material-text-box: [Configure Loki](loki.md) for logs correlation
- :material-chart-areaspline: [View traces in Grafana](grafana.md)
- :material-database: [Storage configuration](../storage.md)

