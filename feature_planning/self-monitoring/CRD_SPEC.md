# Self-Monitoring CRD Specification

## Overview

This document defines the CRD schema additions for the self-monitoring feature in OculusPlatform.

## Schema Location

Add the `selfMonitoring` section to:
- **File**: `helm/oculus-operator/templates/crd.yaml`
- **Path**: `spec.versions[0].schema.openAPIV3Schema.properties.spec.properties`

Insert after the `minio` section.

## Complete Schema

```yaml
selfMonitoring:
  type: object
  description: "Self-monitoring configuration for automatic observability of Oculus components using Grafana Alloy"
  properties:
    enabled:
      type: boolean
      default: true
      description: "Enable self-monitoring agent. When enabled, a Grafana Alloy agent is deployed to collect metrics and logs from all Oculus components in the namespace."
    
    version:
      type: string
      default: "1.4.0"
      description: "Grafana Alloy image version/tag. Should match a valid Docker tag from grafana/alloy."
    
    replicas:
      type: integer
      minimum: 1
      maximum: 3
      default: 1
      description: "Number of self-monitoring agent replicas. For high availability, use 2 or more."
    
    tenant:
      type: string
      default: "default"
      pattern: '^[a-zA-Z0-9][-a-zA-Z0-9]*[a-zA-Z0-9]$'
      maxLength: 63
      description: "Tenant ID used in X-Scope-OrgID header for multi-tenancy. All metrics and logs will be tagged with this tenant."
    
    logLevel:
      type: string
      enum: ["debug", "info", "warn", "error"]
      default: "info"
      description: "Logging level for the Alloy agent. Use 'debug' for troubleshooting."
    
    scrapeInterval:
      type: string
      default: "30s"
      pattern: '^[0-9]+(ms|s|m|h)$'
      description: "Prometheus scrape interval for metrics collection. Lower values increase resolution but also resource usage."
    
    metrics:
      type: object
      description: "Metrics collection configuration"
      properties:
        enabled:
          type: boolean
          default: true
          description: "Enable Prometheus metrics collection from Oculus components. Metrics are sent to Mimir through the gateway."
    
    logs:
      type: object
      description: "Logs collection configuration"
      properties:
        enabled:
          type: boolean
          default: true
          description: "Enable log collection from Oculus component pods. Logs are sent to Loki through the gateway."
    
    resources:
      type: object
      description: "Resource configuration for self-monitoring agent pods"
      properties:
        requests:
          type: object
          properties:
            cpu:
              type: string
              default: "100m"
              description: "CPU request (e.g., '100m', '0.5')"
            memory:
              type: string
              default: "256Mi"
              description: "Memory request (e.g., '256Mi', '512Mi')"
        limits:
          type: object
          properties:
            cpu:
              type: string
              default: "500m"
              description: "CPU limit (e.g., '500m', '1')"
            memory:
              type: string
              default: "512Mi"
              description: "Memory limit (e.g., '512Mi', '1Gi')"
```

## Default Values Summary

| Field | Default | Description |
|-------|---------|-------------|
| `enabled` | `true` | Self-monitoring enabled by default |
| `version` | `"1.4.0"` | Latest stable Alloy version |
| `replicas` | `1` | Single replica for most use cases |
| `tenant` | `"default"` | Default tenant for multi-tenancy |
| `logLevel` | `"info"` | Standard logging level |
| `scrapeInterval` | `"30s"` | Balance between resolution and load |
| `metrics.enabled` | `true` | Metrics collection on |
| `logs.enabled` | `true` | Logs collection on |
| `resources.requests.cpu` | `"100m"` | Minimal CPU request |
| `resources.requests.memory` | `"256Mi"` | Adequate for most workloads |
| `resources.limits.cpu` | `"500m"` | Allow bursting |
| `resources.limits.memory` | `"512Mi"` | Prevent runaway memory |

## Validation Rules

### Tenant ID Pattern

```regex
^[a-zA-Z0-9][-a-zA-Z0-9]*[a-zA-Z0-9]$
```

- Must start and end with alphanumeric
- Can contain hyphens in the middle
- Maximum 63 characters (Kubernetes label limit)

### Scrape Interval Pattern

```regex
^[0-9]+(ms|s|m|h)$
```

- Must be a number followed by unit
- Valid units: ms, s, m, h
- Examples: `30s`, `1m`, `500ms`

### Log Level Enum

Valid values:
- `debug` - Verbose debugging output
- `info` - Standard operational logs
- `warn` - Warnings and above
- `error` - Errors only

## Example Configurations

### Minimal Configuration (Uses Defaults)

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-minimal
spec:
  namespace: oculus
  selfMonitoring:
    enabled: true
```

### Production Configuration

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-production
spec:
  namespace: oculus
  selfMonitoring:
    enabled: true
    version: "1.4.0"
    replicas: 2
    tenant: "production"
    logLevel: "warn"
    scrapeInterval: "15s"
    metrics:
      enabled: true
    logs:
      enabled: true
    resources:
      requests:
        cpu: "200m"
        memory: "512Mi"
      limits:
        cpu: "1"
        memory: "1Gi"
```

### Metrics Only

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-metrics-only
spec:
  namespace: oculus
  selfMonitoring:
    enabled: true
    tenant: "metrics-only-tenant"
    metrics:
      enabled: true
    logs:
      enabled: false
```

### Logs Only

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-logs-only
spec:
  namespace: oculus
  selfMonitoring:
    enabled: true
    tenant: "logs-only-tenant"
    metrics:
      enabled: false
    logs:
      enabled: true
```

### Disabled Self-Monitoring

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-no-self-monitoring
spec:
  namespace: oculus
  selfMonitoring:
    enabled: false
```

## Integration with Other CRD Sections

### Dependency on Gateway

Self-monitoring sends data through the gateway. The gateway must be enabled for self-monitoring to function:

```yaml
spec:
  gateway:
    enabled: true  # Required for self-monitoring
  selfMonitoring:
    enabled: true
```

If gateway is disabled but self-monitoring is enabled, the operator should:
1. Log a warning
2. Skip self-monitoring deployment
3. Set appropriate status condition

### Tenant Header Relationship

The `tenant` field in self-monitoring relates to:
- `multitenancy.defaultTenant` - The default tenant for the cluster
- Self-monitoring can use a different tenant to separate its data

```yaml
spec:
  multitenancy:
    enabled: true
    defaultTenant: "main-tenant"
  selfMonitoring:
    tenant: "infrastructure"  # Separate tenant for infra metrics
```

## Status Reporting

The operator should report self-monitoring status:

```yaml
status:
  components:
    selfMonitoring: "Running"  # or "Pending", "Error", "Disabled"
  conditions:
    - type: SelfMonitoringReady
      status: "True"
      reason: "AlloyRunning"
      message: "Self-monitoring agent is running and collecting data"
```

## Upgrade Considerations

### From No Self-Monitoring

When upgrading a cluster without self-monitoring:
1. CRD update adds the field with defaults
2. Operator detects new configuration
3. Operator deploys self-monitoring resources
4. Agent starts collecting data immediately

### Changing Configuration

When configuration changes:
1. Operator regenerates ConfigMap
2. Deployment is updated (if needed)
3. Pods are restarted to pick up new config
4. Brief gap in collection during restart

### Disabling Self-Monitoring

When `enabled` changes from `true` to `false`:
1. Operator detects change
2. Operator deletes all self-monitoring resources
3. Historical data remains in Mimir/Loki
4. No new data collected

## Troubleshooting CRD Issues

### Field Not Recognized

If kubectl complains about unknown field:
1. Check CRD is updated: `kubectl get crd oculusplatforms.oculus.io -o yaml`
2. Reapply CRD if needed
3. Verify field is under correct parent

### Validation Errors

Common validation errors:

| Error | Cause | Solution |
|-------|-------|----------|
| "Invalid value for scrapeInterval" | Wrong format | Use format like "30s", "1m" |
| "Invalid value for tenant" | Special characters | Use only alphanumeric and hyphens |
| "replicas exceeds maximum" | Value > 3 | Use value between 1-3 |
| "Unknown field logLevel" | Case mismatch | Use camelCase: logLevel |

### Schema Validation

Test schema with:

```bash
kubectl apply --dry-run=server -f - <<EOF
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-validation
spec:
  namespace: test
  selfMonitoring:
    enabled: true
    tenant: "test"
    logLevel: "info"
    scrapeInterval: "30s"
EOF
```

