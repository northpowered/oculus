# Oculus Metrics Datasource

A Grafana datasource plugin for querying metrics through the Oculus Gateway unified API.

## Overview

This plugin is a modified version of the Grafana Prometheus datasource that supports configurable API path prefixes. It's designed to work with the Oculus Gateway, which exposes a unified API at `/api/v1/metrics/*` for metrics queries.

## Features

- **Configurable API Path Prefix**: Set custom API paths to work with different backends
- **Default Oculus Gateway Support**: Pre-configured to use `/api/v1/metrics` prefix
- **Full Prometheus Compatibility**: Supports all standard Prometheus query features
- **Query Builder**: Visual query builder for PromQL
- **Autocomplete**: Label and metric name suggestions
- **Ad-hoc Filters**: Support for dynamic filtering

## Installation

### Build the Plugin

```bash
# Install dependencies
npm install

# Build for production
npm run build

# The built plugin will be in the dist/ directory
```

### Install in Grafana

#### Option 1: Environment Variable (Development)

Add to your Grafana deployment:

```yaml
env:
  - name: GF_PLUGINS_ALLOW_LOADING_UNSIGNED_PLUGINS
    value: "oculus-metrics-datasource"
```

#### Option 2: Mount the Plugin Directory

Mount the `dist/` directory to Grafana's plugin directory:

```yaml
volumes:
  - name: oculus-metrics-plugin
    hostPath:
      path: /path/to/dist
volumeMounts:
  - name: oculus-metrics-plugin
    mountPath: /var/lib/grafana/plugins/oculus-metrics-datasource
```

#### Option 3: Init Container (Production)

```yaml
initContainers:
  - name: install-plugins
    image: your-registry/oculus-grafana-plugins:latest
    command: ['cp', '-r', '/plugins/oculus-metrics-datasource', '/var/lib/grafana/plugins/']
    volumeMounts:
      - name: grafana-plugins
        mountPath: /var/lib/grafana/plugins
```

## Configuration

### Datasource Settings

| Setting | Description | Default |
|---------|-------------|---------|
| **API Path Prefix** | Custom path prefix for API endpoints | `/api/v1/metrics` |
| **HTTP Method** | GET or POST for queries | GET |
| **Prometheus Type** | Backend type (Prometheus, Mimir, Cortex, Thanos) | - |
| **Prometheus Version** | Backend version for feature detection | - |
| **Scrape Interval** | Typical scrape interval | 15s |
| **Cache Level** | Caching for label/series queries | Low |

### API Path Prefix

The API Path Prefix setting allows you to configure the path prefix used for all API requests.

**For Oculus Gateway** (default): `/api/v1/metrics`
- Queries: `/api/v1/metrics/query`
- Range queries: `/api/v1/metrics/query_range`
- Labels: `/api/v1/metrics/labels`
- Series: `/api/v1/metrics/series`

**For standard Prometheus**: `/api/v1`
- Queries: `/api/v1/query`
- Range queries: `/api/v1/query_range`
- Labels: `/api/v1/labels`
- Series: `/api/v1/series`

## API Endpoints

The plugin uses the following endpoints (with configurable prefix):

| Endpoint | Description |
|----------|-------------|
| `{prefix}/query` | Instant queries |
| `{prefix}/query_range` | Range queries |
| `{prefix}/query_exemplars` | Exemplar queries |
| `{prefix}/series` | Series queries |
| `{prefix}/labels` | Label names |
| `{prefix}/label/{name}/values` | Label values |
| `{prefix}/metadata` | Metric metadata |
| `{prefix}/rules` | Recording rules |

## Development

```bash
# Install dependencies
npm install

# Start development mode (with watch)
npm run dev

# Run linting
npm run lint

# Run type checking
npm run typecheck
```

### Local Development with Docker

Create a `docker-compose.yaml`:

```yaml
version: '3'
services:
  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    volumes:
      - ./dist:/var/lib/grafana/plugins/oculus-metrics-datasource
    environment:
      - GF_PLUGINS_ALLOW_LOADING_UNSIGNED_PLUGINS=oculus-metrics-datasource
```

Then run:

```bash
npm run dev  # In one terminal
docker-compose up  # In another terminal
```

## License

Apache 2.0
