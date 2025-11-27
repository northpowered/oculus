# Multitenancy

Multi-tenant isolation for secure data separation between teams, environments, or customers.

## Overview

Oculus provides native multi-tenancy support, allowing multiple tenants to share the same observability platform while keeping their data completely isolated. Each tenant has its own logical data space within Mimir, Loki, and Tempo.

### Key Features

- **Data Isolation**: Complete separation of metrics, logs, and traces
- **Resource Limits**: Per-tenant ingestion and storage limits
- **Header-based Routing**: Automatic tenant identification
- **Central Management**: Manage tenants via Kubernetes CRDs
- **Audit Trail**: Track tenant access and usage

## Enabling Multitenancy

Enable multitenancy in your OculusPlatform configuration:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: platform
  namespace: default
spec:
  namespace: oculus
  
  multitenancy:
    # Enable multitenancy
    enabled: true
    
    # HTTP header for tenant identification
    tenantHeader: X-Scope-OrgID
    
    # Default tenant (when header not provided)
    defaultTenant: default
    
    # Validate tenant exists before accepting data
    authEnabled: true
  
  # ... rest of configuration
```

## Creating Tenants

Tenants are managed using the `Tenant` Custom Resource:

### Basic Tenant

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: production
  namespace: default
spec:
  tenantId: production
  description: Production environment tenant
```

### Tenant with Limits

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: development
  namespace: default
spec:
  tenantId: dev
  description: Development environment tenant
  
  limits:
    # Max ingestion rate (samples/sec)
    ingestionRate: 10000
    
    # Max active series
    maxSeries: 50000
  
  labels:
    environment: development
    team: platform
  
  annotations:
    contact: dev-team@example.com
```

### Create Multiple Tenants

```bash
kubectl apply -f - <<EOF
---
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: production
spec:
  tenantId: production
  description: Production workloads
  limits:
    ingestionRate: 100000
    maxSeries: 500000
  labels:
    priority: critical
---
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: staging
spec:
  tenantId: staging
  description: Staging environment
  limits:
    ingestionRate: 20000
    maxSeries: 100000
  labels:
    priority: medium
---
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: development
spec:
  tenantId: dev
  description: Development environment
  limits:
    ingestionRate: 5000
    maxSeries: 20000
  labels:
    priority: low
EOF
```

## Sending Data with Tenants

All data must include the tenant header (default: `X-Scope-OrgID`):

### Prometheus Remote Write

```yaml
# prometheus.yml
remote_write:
  - url: http://gateway.oculus.svc.cluster.local/prometheus/api/v1/push
    headers:
      X-Scope-OrgID: production
```

### Grafana Alloy

```alloy
prometheus.remote_write "oculus" {
  endpoint {
    url = "http://gateway.oculus.svc.cluster.local/prometheus/api/v1/push"
    headers = {
      "X-Scope-OrgID" = "production",
    }
  }
}

loki.write "oculus" {
  endpoint {
    url = "http://gateway.oculus.svc.cluster.local/loki/api/v1/push"
    headers = {
      "X-Scope-OrgID" = "production",
    }
  }
}
```

### Using curl

```bash
# Send metrics
curl -X POST http://gateway.oculus.svc.cluster.local/prometheus/api/v1/push \
  -H "Content-Type: application/x-protobuf" \
  -H "X-Scope-OrgID: production" \
  --data-binary @metrics.pb

# Send logs
curl -X POST http://gateway.oculus.svc.cluster.local/loki/api/v1/push \
  -H "Content-Type: application/json" \
  -H "X-Scope-OrgID: production" \
  -d '{"streams": [...]}'
```

### OpenTelemetry

```yaml
# otel-collector-config.yaml
exporters:
  otlp:
    endpoint: gateway.oculus.svc.cluster.local:4317
    headers:
      x-scope-orgid: production
```

## Querying Tenant Data

### In Grafana

Grafana automatically uses the tenant context:

1. Configure datasource with tenant header
2. All queries automatically filtered to that tenant
3. Users only see their tenant's data

### Datasource Configuration

```yaml
# Grafana datasource config
apiVersion: 1
datasources:
  - name: Mimir (Production)
    type: prometheus
    url: http://mimir.oculus.svc.cluster.local:8080/prometheus
    jsonData:
      httpHeaderName1: X-Scope-OrgID
    secureJsonData:
      httpHeaderValue1: production
```

### API Queries

```bash
# Query metrics for production tenant
curl -G http://gateway.oculus.svc.cluster.local/prometheus/api/v1/query \
  -H "X-Scope-OrgID: production" \
  --data-urlencode 'query=up'

# Query logs for staging tenant
curl -G http://gateway.oculus.svc.cluster.local/loki/api/v1/query \
  -H "X-Scope-OrgID: staging" \
  --data-urlencode 'query={job="api"}'
```

## Tenant Management

### List Tenants

```bash
kubectl get tenants
```

Expected output:
```
NAME          TENANT-ID    DESCRIPTION
production    production   Production workloads
staging       staging      Staging environment
development   dev          Development environment
```

### View Tenant Details

```bash
kubectl describe tenant production
```

### Update Tenant

```bash
# Edit tenant
kubectl edit tenant production

# Or apply updated YAML
kubectl apply -f tenant-production.yaml
```

### Delete Tenant

```bash
kubectl delete tenant production
```

!!! warning "Data Retention"
    Deleting a tenant does not delete its data from storage.
    Data remains in S3 until cleaned up manually or via lifecycle policies.

## Tenant Limits

Configure limits to control resource usage:

### Ingestion Rate Limit

```yaml
spec:
  limits:
    ingestionRate: 50000  # samples/sec
```

Behavior when limit exceeded:
- New data is rejected with HTTP 429 (Too Many Requests)
- Error logged in component logs
- Metric counter incremented

### Series Limit

```yaml
spec:
  limits:
    maxSeries: 200000  # active series
```

Behavior when limit exceeded:
- New series rejected
- Existing series continue to work
- Alert should be configured to notify

### Monitoring Limits

```promql
# Check ingestion rate by tenant
rate(mimir_distributor_samples_in_total{tenant="production"}[5m])

# Check active series by tenant
mimir_ingester_active_series{tenant="production"}

# Check if limits are being hit
rate(mimir_distributor_samples_discarded_total{reason="rate_limited"}[5m])
```

## Authentication

When `authEnabled: true`, the Gateway validates tenants:

```yaml
spec:
  multitenancy:
    enabled: true
    authEnabled: true  # Validate tenant exists
```

Behavior:
- **Valid tenant**: Data accepted
- **Invalid tenant**: HTTP 401 (Unauthorized)
- **Missing header**: Uses `defaultTenant`

### Without Authentication

```yaml
spec:
  multitenancy:
    enabled: true
    authEnabled: false  # Don't validate tenant
```

Behavior:
- All tenant IDs accepted
- Useful for dynamic tenant creation
- Less secure

## Use Cases

### Environment Separation

```yaml
# Production tenant
spec:
  tenantId: production
  limits:
    ingestionRate: 100000
    maxSeries: 500000

# Staging tenant
spec:
  tenantId: staging
  limits:
    ingestionRate: 20000
    maxSeries: 100000

# Development tenant
spec:
  tenantId: dev
  limits:
    ingestionRate: 5000
    maxSeries: 20000
```

### Team Isolation

```yaml
# Platform team
spec:
  tenantId: team-platform
  description: Platform team tenant
  labels:
    team: platform
    cost-center: engineering

# Application team
spec:
  tenantId: team-app
  description: Application team tenant
  labels:
    team: application
    cost-center: product
```

### Customer Multi-tenancy

```yaml
# Customer A
spec:
  tenantId: customer-acme
  description: Acme Corp customer tenant
  limits:
    ingestionRate: 50000
    maxSeries: 200000
  labels:
    customer: acme-corp
    plan: enterprise

# Customer B
spec:
  tenantId: customer-widgets
  description: Widgets Inc customer tenant
  limits:
    ingestionRate: 10000
    maxSeries: 50000
  labels:
    customer: widgets-inc
    plan: standard
```

## Best Practices

### Naming

1. **Use descriptive IDs**: `production`, `team-platform`, not `tenant1`
2. **Consistent format**: Choose a naming convention
3. **Avoid special characters**: Stick to alphanumeric and hyphens
4. **Document purpose**: Use descriptions and labels

### Limits

1. **Start conservative**: Begin with lower limits
2. **Monitor usage**: Track actual consumption
3. **Adjust gradually**: Increase based on need
4. **Alert on limits**: Get notified when approaching limits

### Security

1. **Enable auth**: Use `authEnabled: true` in production
2. **Rotate headers**: Consider rotating tenant IDs periodically
3. **Audit access**: Log tenant access patterns
4. **Least privilege**: Grant minimal necessary access

## Troubleshooting

### Data Not Appearing

**Check tenant header**:
```bash
# Verify header is being sent
curl -v http://gateway.oculus.svc.cluster.local/prometheus/api/v1/push \
  -H "X-Scope-OrgID: production"
```

**Check tenant exists**:
```bash
kubectl get tenant production
```

### 401 Unauthorized

**Verify tenant exists**:
```bash
kubectl get tenants | grep <tenant-id>
```

**Check auth configuration**:
```bash
kubectl get oculusplatform -o yaml | grep -A 5 multitenancy
```

### Hitting Rate Limits

**Check current rate**:
```promql
rate(mimir_distributor_samples_in_total{tenant="production"}[5m])
```

**Increase limit**:
```bash
kubectl edit tenant production
# Increase limits.ingestionRate
```

### Tenant Not Found After Creation

**Check tenant status**:
```bash
kubectl describe tenant production
```

**Check operator logs**:
```bash
kubectl logs -n oculus-system -l app=oculus-operator | grep -i tenant
```

## Monitoring

### Tenant Metrics

```promql
# Ingestion rate by tenant
sum by (tenant) (rate(mimir_distributor_samples_in_total[5m]))

# Active series by tenant
sum by (tenant) (mimir_ingester_active_series)

# Storage usage by tenant
sum by (tenant) (mimir_ingester_tsdb_storage_blocks_bytes)

# Query latency by tenant
histogram_quantile(0.99, 
  sum by (tenant, le) (
    rate(mimir_query_frontend_duration_seconds_bucket[5m])
  )
)
```

### Tenant Dashboard

Create a Grafana dashboard to monitor all tenants:

```json
{
  "panels": [
    {
      "title": "Ingestion Rate by Tenant",
      "targets": [{
        "expr": "sum by (tenant) (rate(mimir_distributor_samples_in_total[5m]))"
      }]
    },
    {
      "title": "Active Series by Tenant",
      "targets": [{
        "expr": "sum by (tenant) (mimir_ingester_active_series)"
      }]
    }
  ]
}
```

## Next Steps

- :material-cog: [Configuration Guide](configuration.md) - Configure platform
- :material-gate: [Gateway Configuration](components/gateway.md) - Gateway setup
- :material-database: [Storage Guide](storage.md) - Storage configuration
- :material-help-circle: [Troubleshooting](troubleshooting.md) - Common issues

