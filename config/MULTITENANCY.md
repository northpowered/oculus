# Multitenancy in Oculus

Oculus supports multitenancy across all components (Mimir, Loki, and Tempo), allowing multiple tenants to share the same infrastructure while maintaining data isolation.

## Overview

Multitenancy is enabled by default in Oculus. Each tenant's data is isolated from other tenants, and tenants are identified by a tenant ID passed in HTTP headers.

## Tenant Identification

### Header Name
All components use the `X-Scope-OrgID` header to identify tenants.

### Default Tenant
When no tenant header is provided, the default tenant ID `default` is used.

## Component-Specific Behavior

### Mimir (Metrics)

- **Multitenancy**: Enabled
- **Authentication**: Header-based (`X-Scope-OrgID`)
- **Isolation**: Metrics are stored per tenant in S3
- **Limits**: Applied per tenant based on configuration

**Usage**:
```bash
# Query metrics for a specific tenant
curl -H "X-Scope-OrgID: tenant1" http://mimir:8080/api/v1/query?query=up

# Write metrics for a specific tenant
curl -X POST -H "X-Scope-OrgID: tenant1" \
  http://mimir:8080/api/v1/push \
  -d @metrics.json
```

### Loki (Logs)

- **Multitenancy**: Enabled
- **Authentication**: Header-based (`X-Scope-OrgID`)
- **Isolation**: Logs are stored per tenant in S3
- **Limits**: Applied per tenant based on configuration

**Usage**:
```bash
# Query logs for a specific tenant
curl -G -H "X-Scope-OrgID: tenant1" \
  http://loki:3100/loki/api/v1/query_range \
  --data-urlencode 'query={job="myapp"}'

# Push logs for a specific tenant
curl -X POST -H "X-Scope-OrgID: tenant1" \
  http://loki:3100/loki/api/v1/push \
  -H "Content-Type: application/json" \
  -d @logs.json
```

### Tempo (Traces)

- **Multitenancy**: Enabled
- **Authentication**: Header-based (`X-Scope-OrgID`)
- **Isolation**: Traces are stored per tenant in S3
- **Tenant ID**: Extracted from `X-Scope-OrgID` header

**Usage**:
```bash
# Send traces for a specific tenant (OTLP)
curl -X POST -H "X-Scope-OrgID: tenant1" \
  http://tempo:4318/v1/traces \
  -H "Content-Type: application/x-protobuf" \
  --data-binary @traces.pb

# Query traces for a specific tenant
curl -H "X-Scope-OrgID: tenant1" \
  http://tempo:3200/api/traces/{traceID}
```

## Grafana Alloy Agent Configuration

When using Grafana Alloy to send data to Oculus, configure the tenant header:

```river
// In your Alloy configuration
prometheus.remote_write "mimir" {
  endpoint {
    url = "http://mimir:8080/api/v1/push"
    headers = {
      "X-Scope-OrgID" = "tenant1"
    }
  }
}

loki.write "loki" {
  endpoint {
    url = "http://loki:3100/loki/api/v1/push"
    headers = {
      "X-Scope-OrgID" = "tenant1"
    }
  }
}

otelcol.exporter.otlp "tempo" {
  client {
    endpoint = "tempo:4317"
    headers = {
      "X-Scope-OrgID" = "tenant1"
    }
  }
}
```

## Tenant Management

### Creating Tenants

Tenants are created automatically when data is first sent with a tenant ID. No explicit tenant creation is required.

### Tenant Limits

Each tenant has resource limits configured in the central configuration file (`config/oculus-config.yaml`):

- **Mimir**: Limits per tenant (series, metrics, queries, etc.)
- **Loki**: Limits per tenant (ingestion rate, streams, query limits, etc.)
- **Tempo**: Shared limits (traces are isolated by tenant ID)

### Tenant Isolation

- **Storage**: Each tenant's data is stored separately in S3
- **Queries**: Queries are automatically scoped to the tenant making the request
- **Limits**: Resource limits are enforced per tenant
- **Access**: Tenants cannot access other tenants' data

## Security Considerations

### Authentication

Currently, Oculus uses header-based authentication. For production deployments, consider:

1. **API Gateway**: Use an API gateway (e.g., Kong, Istio) to validate tenant headers
2. **Authentication Service**: Implement an authentication service to validate tenant access
3. **TLS**: Enable TLS for all component communications
4. **Network Policies**: Use Kubernetes NetworkPolicies to restrict access

### Best Practices

1. **Validate Tenant IDs**: Ensure tenant IDs are validated before accepting data
2. **Rate Limiting**: Configure appropriate rate limits per tenant
3. **Monitoring**: Monitor tenant usage and resource consumption
4. **Audit Logging**: Log all tenant access for security auditing
5. **Tenant Naming**: Use consistent, validated tenant ID formats

## Configuration

Multitenancy settings are configured in the central configuration file:

```yaml
multitenancy:
  enabled: true
  tenant_header: "X-Scope-OrgID"
  default_tenant: "default"
  auth_enabled: true
  auth_mode: "header"
```

To disable multitenancy, set `enabled: false` in the central config and regenerate component configs.

## Troubleshooting

### Tenant Not Found

If you receive errors about tenant not found:
- Ensure the `X-Scope-OrgID` header is set correctly
- Check that the tenant ID matches the expected format
- Verify that data has been sent for that tenant at least once

### Access Denied

If you receive access denied errors:
- Verify the tenant header is included in the request
- Check authentication configuration
- Ensure the tenant ID is valid

### Data Isolation Issues

If you see data from other tenants:
- Verify multitenancy is enabled in all components
- Check that tenant headers are being passed correctly
- Review component logs for tenant ID extraction

## Migration from Single-Tenant

To migrate from single-tenant to multitenant:

1. Update central configuration to enable multitenancy
2. Regenerate component ConfigMaps
3. Restart components
4. Update all clients to include tenant headers
5. Existing data will be associated with the default tenant

## Examples

### Multi-Tenant Dashboard in Grafana

Configure Grafana datasources with tenant headers:

```yaml
datasources:
  - name: Mimir-tenant1
    type: prometheus
    url: http://mimir:8080
    jsonData:
      httpHeaderName1: "X-Scope-OrgID"
      httpHeaderValue1: "tenant1"
  
  - name: Mimir-tenant2
    type: prometheus
    url: http://mimir:8080
    jsonData:
      httpHeaderName1: "X-Scope-OrgID"
      httpHeaderValue1: "tenant2"
```

### Prometheus Remote Write with Tenant

```yaml
remote_write:
  - url: http://mimir:8080/api/v1/push
    headers:
      X-Scope-OrgID: "tenant1"
```

