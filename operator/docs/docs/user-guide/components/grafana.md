# Grafana

Grafana provides visualization and dashboarding for all your observability data.

## Overview

Grafana is automatically deployed and configured with datasources for Mimir, Loki, and Tempo, providing a unified interface for metrics, logs, and traces.

### Key Features

- **Pre-configured Datasources**: Automatic configuration for all Oculus components
- **Unified Interface**: Single pane of glass for all observability data
- **Dashboards**: Create and share custom dashboards
- **Alerting**: Set up alerts based on metrics and logs
- **Explore**: Ad-hoc querying and investigation
- **Correlations**: Jump between metrics, logs, and traces

## Configuration

### Basic Configuration

```yaml
spec:
  grafana:
    enabled: true
    replicas: 1
    version: "10.2.0"
```

### Production Configuration

```yaml
spec:
  grafana:
    enabled: true
    replicas: 2
    version: "10.2.0"
    
    resources:
      requests:
        cpu: 200m
        memory: 256Mi
      limits:
        cpu: 1000m
        memory: 1Gi
    
    ingress:
      enabled: true
      className: nginx
      host: grafana.example.com
      pathPrefix: ""
      tls:
        enabled: true
        secretName: grafana-tls
      annotations:
        cert-manager.io/cluster-issuer: letsencrypt-prod
```

## Accessing Grafana

### Via Port Forward

```bash
kubectl port-forward -n oculus svc/grafana 3000:3000
```

Open [http://localhost:3000](http://localhost:3000)

### Via Ingress

Configure ingress for external access:

```yaml
spec:
  grafana:
    ingress:
      enabled: true
      className: nginx
      host: grafana.example.com
      tls:
        enabled: true
        secretName: grafana-tls
```

Access at: https://grafana.example.com

### Default Credentials

- **Username**: `admin`
- **Password**: `admin` (you'll be prompted to change it on first login)

!!! warning "Change Default Password"
    Always change the default password after first login!

## Pre-configured Datasources

Grafana is automatically configured with these datasources:

### Mimir (Prometheus)

- **Name**: `Mimir`
- **Type**: Prometheus
- **URL**: `http://mimir.oculus.svc.cluster.local:8080/prometheus`
- **Use for**: Metrics queries

### Loki

- **Name**: `Loki`
- **Type**: Loki
- **URL**: `http://loki.oculus.svc.cluster.local:3100`
- **Use for**: Log queries

### Tempo

- **Name**: `Tempo`
- **Type**: Tempo
- **URL**: `http://tempo.oculus.svc.cluster.local:3200`
- **Use for**: Trace queries

## Using Grafana

### Explore View

The Explore view is perfect for ad-hoc queries:

1. Click **Explore** icon (compass) in left sidebar
2. Select a datasource
3. Enter your query
4. Click **Run query**

### Creating Dashboards

1. Click **+** → **Dashboard** → **Add visualization**
2. Select datasource
3. Build your query
4. Customize visualization
5. Save dashboard

### Example Queries

=== "Metrics (PromQL)"

    ```promql
    # CPU usage
    rate(container_cpu_usage_seconds_total[5m])
    
    # Memory usage
    container_memory_usage_bytes
    
    # Request rate
    rate(http_requests_total[5m])
    
    # Error rate
    rate(http_requests_total{status=~"5.."}[5m])
    ```

=== "Logs (LogQL)"

    ```logql
    # All logs for job
    {job="api"}
    
    # Error logs
    {job="api"} |= "error"
    
    # JSON parsing
    {job="api"} | json | level="error"
    
    # Log rate
    rate({job="api"}[5m])
    ```

=== "Traces (TraceQL)"

    ```traceql
    # Find slow traces
    { duration > 1s }
    
    # Find errors
    { status = error }
    
    # By service
    { service.name = "api" }
    ```

## Dashboards

### Import Pre-built Dashboards

Grafana has thousands of community dashboards:

1. Go to **Dashboards** → **Import**
2. Enter dashboard ID from [grafana.com/dashboards](https://grafana.com/dashboards)
3. Select datasource
4. Click **Import**

### Recommended Dashboards

- **Kubernetes Cluster Monitoring**: 7249
- **Node Exporter Full**: 1860
- **Loki Dashboard**: 13639
- **Tempo Dashboard**: 16214

### Creating Custom Dashboards

```json
{
  "dashboard": {
    "title": "Application Metrics",
    "panels": [
      {
        "title": "Request Rate",
        "targets": [
          {
            "expr": "rate(http_requests_total[5m])",
            "datasource": "Mimir"
          }
        ],
        "type": "graph"
      }
    ]
  }
}
```

## Alerting

### Create Alert Rule

1. Go to **Alerting** → **Alert rules**
2. Click **New alert rule**
3. Define query and condition
4. Set alert details
5. Configure notifications

### Example Alert

```yaml
# High error rate alert
- name: high_error_rate
  condition: query
  query:
    expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
    datasource: Mimir
  for: 5m
  annotations:
    summary: High error rate detected
    description: Error rate is {{ $value }} per second
```

## Correlations

### Metrics to Logs

From a metrics panel:
1. Click on a data point
2. Select **View logs**
3. Grafana automatically queries Loki with relevant labels

### Logs to Traces

From logs:
1. Look for `trace_id` in log line
2. Click on trace ID
3. View full trace in Tempo

### Traces to Logs

From a trace span:
1. Click **Logs for this span**
2. View related logs automatically

## Configuration

### Ingress with TLS

```yaml
spec:
  grafana:
    ingress:
      enabled: true
      className: nginx
      host: grafana.example.com
      pathPrefix: ""
      pathType: Prefix
      tls:
        enabled: true
        secretName: grafana-tls
      annotations:
        cert-manager.io/cluster-issuer: letsencrypt-prod
        nginx.ingress.kubernetes.io/force-ssl-redirect: "true"
```

### Custom Path Prefix

```yaml
spec:
  grafana:
    ingress:
      enabled: true
      className: nginx
      host: example.com
      pathPrefix: /grafana
      pathType: Prefix
```

Access at: https://example.com/grafana

### Resource Limits

```yaml
spec:
  grafana:
    resources:
      requests:
        cpu: 200m
        memory: 256Mi
      limits:
        cpu: 1000m
        memory: 1Gi
```

## Troubleshooting

### Cannot Access Grafana

**Check pod status**:
```bash
kubectl get pods -n oculus -l app=grafana
kubectl logs -n oculus -l app=grafana
```

**Verify service**:
```bash
kubectl get svc -n oculus grafana
```

### Datasources Not Working

**Test datasource connection**:
1. Go to **Configuration** → **Data sources**
2. Click on datasource
3. Click **Save & test**

**Check URLs**:
- Mimir: `http://mimir.oculus.svc.cluster.local:8080/prometheus`
- Loki: `http://loki.oculus.svc.cluster.local:3100`
- Tempo: `http://tempo.oculus.svc.cluster.local:3200`

### Forgot Password

Reset admin password:
```bash
kubectl exec -n oculus deployment/grafana -- \
  grafana-cli admin reset-admin-password newpassword
```

## Best Practices

### Dashboard Design

1. **Use templates**: Make dashboards reusable with variables
2. **Group related panels**: Organize logically
3. **Add descriptions**: Document what panels show
4. **Use appropriate visualizations**: Choose the right chart type
5. **Set sensible time ranges**: Default to useful ranges

### Performance

1. **Limit query time range**: Avoid querying years of data
2. **Use recording rules**: Pre-compute expensive queries
3. **Cache dashboard**: Enable dashboard caching
4. **Reduce refresh rate**: Don't auto-refresh too frequently

### Organization

1. **Use folders**: Organize dashboards by team/service
2. **Tag dashboards**: Add searchable tags
3. **Version control**: Export and store in Git
4. **Share links**: Use dashboard links for sharing

## Advanced Features

### Variables

Create reusable dashboards with variables:

```
# Query variable
label_values(metric_name, label_name)

# Custom variable
prod, staging, dev

# Use in query
rate(http_requests_total{environment="$environment"}[5m])
```

### Annotations

Add context to graphs:

1. **Deployment annotations**: Mark when deployments occur
2. **Alert annotations**: Show when alerts fired
3. **Custom annotations**: Add your own events

### Plugins

#### Using Plugin Containers (Recommended)

Configure the `plugins` field to automatically install plugins via initContainers. Each plugin gets its own container and volume for isolation:

```yaml
spec:
  grafana:
    enabled: true
    plugins:
      - name: oculus-metrics-datasource
        image: "ghcr.io/oculus/oculus-metrics-plugin:1.0.0"
      - name: oculus-logs-datasource
        image: "ghcr.io/oculus/oculus-logs-plugin:1.0.0"
```

This approach:

- Installs plugins automatically during pod startup
- Isolates each plugin in its own volume
- Ensures consistent plugin versions across replicas
- Works seamlessly with rolling updates
- Allows independent plugin version upgrades

**Plugin Configuration Options**:

| Field | Description | Default |
|-------|-------------|---------|
| `name` | Plugin name (used for volume/container naming) | Required |
| `image` | Container image containing the plugin | Required |
| `pluginPath` | Path in container where plugin is located | `/plugins` |

#### Manual Plugin Installation

For ad-hoc plugin installation:

```bash
kubectl exec -n oculus deployment/grafana -- \
  grafana-cli plugins install <plugin-id>
```

!!! note
    Manual installations are lost when pods restart. Use `plugins` configuration for persistent plugins.

## Next Steps

- :material-chart-line: [Query Mimir](mimir.md) for metrics
- :material-text-box: [Query Loki](loki.md) for logs
- :material-graphql: [Query Tempo](tempo.md) for traces
- :material-book-open: [Grafana Documentation](https://grafana.com/docs/)

