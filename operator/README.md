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

