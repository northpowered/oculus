# Oculus Operator

Kubernetes operator for managing Oculus observability platform deployments and tenants.

## Overview

Oculus Operator simplifies the deployment and management of a complete observability platform based on the Grafana stack, including:

- **Grafana Mimir** - Scalable, long-term metrics storage
- **Grafana Loki** - Log aggregation system
- **Grafana Tempo** - Distributed tracing backend
- **Grafana** - Visualization and dashboards
- **Oculus Gateway** - Traefik-based API gateway
- **MinIO** - S3-compatible object storage
- **Self-Monitoring** - Built-in platform observability with Grafana Alloy

## Self-Monitoring

Each Oculus cluster automatically deploys a self-monitoring agent based on Grafana Alloy. This agent collects metrics and logs from all Oculus components and sends them through the gateway, providing complete visibility into the observability platform itself.

### Quick Start

Self-monitoring is enabled by default:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: my-platform
spec:
  namespace: oculus
  selfMonitoring:
    enabled: true
    tenant: "default"
```

### Configuration Options

| Option | Default | Description |
|--------|---------|-------------|
| `enabled` | `true` | Enable self-monitoring |
| `tenant` | `"default"` | Tenant ID for self-monitoring data |
| `scrapeInterval` | `"30s"` | Metrics scrape interval |
| `logLevel` | `"info"` | Agent log level (debug/info/warn/error) |
| `version` | `"1.4.0"` | Grafana Alloy version |
| `replicas` | `1` | Number of Alloy agent replicas (1-3) |
| `metrics.enabled` | `true` | Collect metrics from Oculus components |
| `logs.enabled` | `true` | Collect logs from Oculus components |

### Example: Production Configuration

```yaml
spec:
  selfMonitoring:
    enabled: true
    tenant: "oculus-internal"
    logLevel: "warn"
    scrapeInterval: "30s"
    replicas: 2
    resources:
      requests:
        cpu: "200m"
        memory: "512Mi"
      limits:
        cpu: "1000m"
        memory: "1Gi"
```

For detailed information, see the [Self-Monitoring Documentation](docs/self-monitoring.md).

## Documentation

For complete documentation, see the [docs](docs/) directory or visit our documentation site.

### Building Documentation

```bash
# Install documentation dependencies
uv sync --group docs

# Serve documentation locally
cd docs
./scripts/serve-docs.sh

# Or build static site
uv run mkdocs build --config-file docs/mkdocs.yml
```

## Quick Start

See the [User Guide](docs/docs/user-guide/quickstart.md) for installation and usage instructions.

## Development

For development information, see the [Developer Guide](docs/docs/developer-guide/index.md).

## License

See [LICENSE](../LICENSE) for details.

