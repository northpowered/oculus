# Oculus Operator CLI Reference

The Oculus operator provides a command-line interface for both running the operator and debugging configuration generation.

## Installation

The CLI is available when the operator is installed:

```bash
cd operator
uv sync
```

## Commands Overview

```
oculus-operator
├── run                  # Start the Kubernetes operator
└── cli                  # CLI tools for debugging
    └── config-generator # Generate configs from CRD
```

## Running the Operator

### Basic Usage

```bash
python -m oculus_operator.main run
```

### Options

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--metrics-port` | `-m` | 9090 | Port for Prometheus metrics server |
| `--log-level` | `-l` | INFO | Logging level (DEBUG, INFO, WARNING, ERROR) |

### Environment Variables

The `run` command also supports configuration via environment variables:

| Variable | Description |
|----------|-------------|
| `METRICS_PORT` | Metrics server port |
| `LOG_LEVEL` | Logging level |
| `KOPF_WEBHOOKS_CERT_FILE` | Path to webhook TLS certificate |
| `KOPF_WEBHOOKS_KEY_FILE` | Path to webhook TLS key |
| `KOPF_WEBHOOKS_CA_FILE` | Path to webhook CA certificate |
| `KOPF_WEBHOOKS_PORT` | Webhook server port (default: 9443) |
| `KOPF_WEBHOOKS_HOST` | Webhook server host (default: 0.0.0.0) |

### Examples

```bash
# Start with custom metrics port
python -m oculus_operator.main run --metrics-port 8080

# Start with debug logging
python -m oculus_operator.main run --log-level DEBUG

# Using environment variables
METRICS_PORT=8080 LOG_LEVEL=DEBUG python -m oculus_operator.main run
```

## Config Generator

The config generator tool renders all component configurations from an OculusPlatform CRD file. This is useful for:

- Debugging configuration issues
- Validating CRD specifications
- Inspecting generated configs without deploying

### Basic Usage

```bash
python -m oculus_operator.main cli config-generator <crd-file>
```

### Options

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--output` | `-o` | `./output` | Output directory for generated configs |
| `--verbose` | `-v` | false | Show detailed output with file paths |
| `--namespace` | `-n` | (from CRD) | Override namespace from CRD |

### Arguments

| Argument | Required | Description |
|----------|----------|-------------|
| `CRD_FILE` | Yes | Path to OculusPlatform CRD YAML file |

### Examples

```bash
# Generate configs with default output directory
python -m oculus_operator.main cli config-generator examples/crd/oculus-platform.yaml

# Specify output directory
python -m oculus_operator.main cli config-generator \
  examples/crd/oculus-platform.yaml \
  --output ./debug-configs

# Verbose output showing all generated files
python -m oculus_operator.main cli config-generator \
  examples/crd/oculus-platform.yaml \
  -o ./debug-configs \
  --verbose

# Override namespace
python -m oculus_operator.main cli config-generator \
  examples/crd/oculus-platform.yaml \
  --namespace production
```

### Output Structure

The config generator creates a directory structure organized by component:

```
output/
├── mimir/
│   ├── distributor.yaml      # Mimir distributor config
│   ├── ingester.yaml         # Mimir ingester config
│   ├── querier.yaml          # Mimir querier config
│   ├── query-frontend.yaml   # Mimir query-frontend config
│   ├── query-scheduler.yaml  # Mimir query-scheduler config
│   ├── store-gateway.yaml    # Mimir store-gateway config
│   └── compactor.yaml        # Mimir compactor config
├── loki/
│   ├── distributor.yaml      # Loki distributor config
│   ├── ingester.yaml         # Loki ingester config
│   ├── querier.yaml          # Loki querier config
│   ├── query-frontend.yaml   # Loki query-frontend config
│   └── compactor.yaml        # Loki compactor config
├── tempo/
│   ├── distributor.yaml      # Tempo distributor config
│   ├── ingester.yaml         # Tempo ingester config
│   ├── querier.yaml          # Tempo querier config
│   ├── compactor.yaml        # Tempo compactor config
│   └── metrics-generator.yaml # Tempo metrics generator config
├── gateway/
│   ├── static.yaml           # Traefik static configuration
│   └── dynamic.yaml          # Traefik dynamic configuration
├── grafana/
│   ├── grafana.ini           # Grafana server configuration
│   └── datasources.yaml      # Grafana datasources
├── consul/
│   └── server.json           # Consul server configuration
└── alloy/
    └── config.river          # Grafana Alloy River configuration
```

### Component Details

| Component | Files | Format | Description |
|-----------|-------|--------|-------------|
| Mimir | 7 | YAML | Prometheus-compatible metrics storage |
| Loki | 5 | YAML | Log aggregation system |
| Tempo | 5 | YAML | Distributed tracing backend |
| Gateway | 2 | YAML | Traefik-based API gateway |
| Grafana | 2 | INI/YAML | Visualization and dashboards |
| Consul | 1 | JSON | Service discovery |
| Alloy | 1 | River | Self-monitoring agent |

### Enabled Components

Only enabled components will have configs generated. Components are enabled/disabled in the CRD:

```yaml
spec:
  mimir:
    enabled: true   # Will generate configs
  loki:
    enabled: false  # Will be skipped
  selfMonitoring:
    enabled: true   # Will generate Alloy config
```

### Error Handling

The tool provides clear error messages for common issues:

**File not found:**
```
Error: File not found: /path/to/crd.yaml
```

**Invalid YAML:**
```
Error: Invalid YAML: <details>
```

**CRD validation error:**
```
CRD Validation Failed:
┏━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Field                   ┃ Error                                  ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ storage -> s3 -> endpoint │ field required                       │
└─────────────────────────┴───────────────────────────────────────┘
```

## Troubleshooting

### Command Not Found

If `python -m oculus_operator.main` doesn't work:

1. Ensure you're in the `operator` directory
2. Activate the virtual environment: `source .venv/bin/activate`
3. Install dependencies: `uv sync`

### Import Errors

If you see import errors:

```bash
# Reinstall dependencies
cd operator
uv sync --reinstall
```

### Validation Errors

If CRD validation fails:

1. Check the error message for the specific field
2. Compare your CRD against example CRDs in `examples/crd/`
3. Ensure required fields like `storage.s3.endpoint` are provided

### Rendering Errors

If a component fails to render:

1. Check that the component is properly configured in the CRD
2. Verify storage configuration is complete
3. Check for any component-specific requirements

## Help Commands

Get help for any command:

```bash
# Main help
python -m oculus_operator.main --help

# Run command help
python -m oculus_operator.main run --help

# CLI tools help
python -m oculus_operator.main cli --help

# Config generator help
python -m oculus_operator.main cli config-generator --help
```

