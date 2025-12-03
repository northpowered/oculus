# Agent Prompt: Create Self-Monitoring Documentation

## Objective

Create comprehensive documentation for the self-monitoring feature.

## Documentation Files to Create

### 1. Main Documentation

**File**: `operator/docs/self-monitoring.md`

Create documentation covering:

1. **Overview**
   - What is self-monitoring
   - How it works
   - Benefits

2. **Configuration**
   - CRD specification
   - All configuration options
   - Default values

3. **How It Works**
   - Architecture diagram
   - Data flow (metrics and logs)
   - Tenant header usage

4. **Examples**
   - Basic configuration
   - Production configuration
   - Metrics-only / Logs-only

5. **Viewing Data in Grafana**
   - Selecting the tenant
   - Example queries
   - Useful dashboards

6. **Troubleshooting**
   - Common issues
   - Debugging steps
   - Log locations

### 2. Update README

**File**: `operator/README.md`

Add self-monitoring section:

```markdown
## Self-Monitoring

Each Oculus cluster automatically deploys a self-monitoring agent based on
Grafana Alloy. This agent collects metrics and logs from all Oculus components
and sends them through the gateway.

### Quick Start

Self-monitoring is enabled by default:

```yaml
spec:
  selfMonitoring:
    enabled: true
    tenant: "default"
```

### Configuration Options

| Option | Default | Description |
|--------|---------|-------------|
| enabled | true | Enable self-monitoring |
| tenant | "default" | Tenant ID for data |
| scrapeInterval | "30s" | Metrics scrape interval |
| logLevel | "info" | Agent log level |

See [Self-Monitoring Documentation](docs/self-monitoring.md) for details.
```

### 3. Example CRD Files

Update or create example files in `examples/crd/`:

**File**: `examples/crd/oculus-with-self-monitoring.yaml`

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-example
spec:
  namespace: oculus
  # ... other config ...
  selfMonitoring:
    enabled: true
    tenant: "default"
    scrapeInterval: "30s"
```

## Documentation Content Guide

### Architecture Section

Include diagram showing:
- Alloy agent in namespace
- Scraping Oculus components
- Sending through gateway
- Data stored in Mimir/Loki

### Configuration Table

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| enabled | boolean | true | Enable self-monitoring |
| version | string | "1.4.0" | Alloy version |
| replicas | integer | 1 | Agent replicas (1-3) |
| tenant | string | "default" | Tenant ID |
| logLevel | string | "info" | Log level |
| scrapeInterval | string | "30s" | Scrape interval |
| metrics.enabled | boolean | true | Collect metrics |
| logs.enabled | boolean | true | Collect logs |

### Troubleshooting Section

Common issues:
1. **No metrics appearing**
   - Check gateway is running
   - Verify tenant header
   - Check Alloy pod logs

2. **Missing targets**
   - Verify pod labels
   - Check RBAC permissions
   - Review discovery config

3. **High resource usage**
   - Increase scrape interval
   - Review cardinality
   - Check log volume

## Validation Checklist

- [ ] Self-monitoring.md created
- [ ] README updated
- [ ] Example files updated
- [ ] All config options documented
- [ ] Troubleshooting section complete
- [ ] Examples are tested

## Final Steps

1. Review all documentation
2. Test examples
3. Verify links work
4. Commit changes

