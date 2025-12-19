# Dockerfile and Helm Chart - CLI Integration

This document describes the Docker and Helm configuration for the new Typer-based CLI entrypoint.

## Overview

The Oculus operator now uses a Typer-based CLI with the following structure:

- `python -m oculus_operator.main run` - Start the operator (default)
- `python -m oculus_operator.main cli <tool>` - CLI debugging tools

## Dockerfile Configuration

### Current Structure

The Dockerfile uses the ENTRYPOINT + CMD pattern for flexibility:

```dockerfile
# Base command (ENTRYPOINT) - defines the CLI program
ENTRYPOINT ["uv", "run", "python", "-m", "oculus_operator.main"]

# Default arguments (CMD) - starts the operator
CMD ["run"]
```

### Benefits

- **Default behavior**: Running the container without arguments starts the operator
- **Flexibility**: Override CMD to use other CLI commands
- **Kubernetes-friendly**: Easy to override args in pod specs

### Docker Usage Examples

```bash
# Default - starts operator (uses CMD ["run"])
docker run oculus-operator:latest

# Show main help
docker run oculus-operator:latest --help

# Start with debug logging
docker run oculus-operator:latest run --log-level DEBUG

# Use config generator CLI tool
docker run -v $(pwd)/crd.yaml:/crd.yaml oculus-operator:latest \
  cli config-generator /crd.yaml -o /output
```

## Helm Chart Configuration

### values.yaml

The Helm chart now provides a structured CLI configuration that automatically generates the correct command-line arguments:

```yaml
# CLI configuration - recommended approach
cli:
  # Command to run (run|cli)
  command: run
  
  # CLI flags for the run command
  flags:
    logLevel: INFO
    metricsPort: 9090
  
  # Use CLI flags (true) or environment variables (false)
  useCLIFlags: true

# Legacy: Direct args override (for advanced use cases)
# If specified, this completely overrides the CLI configuration above
# args:
#   - run
#   - --log-level
#   - DEBUG
```

**Benefits of CLI Configuration:**
- ✅ Type-safe structured configuration
- ✅ Auto-generates correct CLI arguments
- ✅ Easy to customize via `--set` flags
- ✅ Clear separation of concerns
- ✅ Backward compatible with direct `args` override

### Deployment Template

The deployment template automatically constructs args from the CLI configuration:

```yaml
containers:
- name: operator
  image: {{ .Values.image.repository }}:{{ .Values.image.tag }}
  {{- if .Values.args }}
  {{- /* Direct args override - for advanced use cases */}}
  args:
    {{- toYaml .Values.args | nindent 10 }}
  {{- else if .Values.cli }}
  {{- /* Auto-generate args from CLI configuration */}}
  args:
    - {{ .Values.cli.command | default "run" }}
    {{- if and (.Values.cli.useCLIFlags | default true) (.Values.cli.flags) }}
    {{- if .Values.cli.flags.logLevel }}
    - --log-level
    - {{ .Values.cli.flags.logLevel }}
    {{- end }}
    {{- if .Values.cli.flags.metricsPort }}
    - --metrics-port
    - {{ .Values.cli.flags.metricsPort | quote }}
    {{- end }}
    {{- end }}
  {{- end }}
```

### Helm Usage Examples

#### Default Installation (Recommended)

```bash
# Uses structured CLI configuration with INFO logging and port 9090
helm install oculus-operator ./helm/oculus-operator
```

Generated args:
```yaml
args:
  - run
  - --log-level
  - INFO
  - --metrics-port
  - "9090"
```

#### Custom Log Level (CLI Configuration)

```bash
# Override log level using CLI configuration
helm install oculus-operator ./helm/oculus-operator \
  --set cli.flags.logLevel=DEBUG
```

Generated args:
```yaml
args:
  - run
  - --log-level
  - DEBUG
  - --metrics-port
  - "9090"
```

#### Custom Metrics Port (CLI Configuration)

```bash
# Override metrics port using CLI configuration
helm install oculus-operator ./helm/oculus-operator \
  --set cli.flags.metricsPort=8080
```

Generated args:
```yaml
args:
  - run
  - --log-level
  - INFO
  - --metrics-port
  - "8080"
```

#### Multiple Flags

```bash
# Override multiple CLI flags
helm install oculus-operator ./helm/oculus-operator \
  --set cli.flags.logLevel=DEBUG \
  --set cli.flags.metricsPort=8080
```

Generated args:
```yaml
args:
  - run
  - --log-level
  - DEBUG
  - --metrics-port
  - "8080"
```

#### Using Override File (Recommended for Production)

Create `values-production.yaml`:

```yaml
image:
  repository: northpowered/oculus-operator
  tag: "1.0.0"
  pullPolicy: IfNotPresent

cli:
  command: run
  flags:
    logLevel: INFO
    metricsPort: 9090
  useCLIFlags: true

resources:
  requests:
    cpu: 200m
    memory: 256Mi
  limits:
    cpu: 1000m
    memory: 1Gi
```

Install with overrides:

```bash
helm install oculus-operator ./helm/oculus-operator \
  -f values-production.yaml
```

#### Legacy: Direct Args Override (Advanced)

For backward compatibility or complete control:

```bash
# Direct args override (bypasses CLI configuration)
helm install oculus-operator ./helm/oculus-operator \
  --set 'args[0]=run' \
  --set 'args[1]=--log-level' \
  --set 'args[2]=WARNING'
```

Or in values file:

```yaml
# Direct args override
args:
  - run
  - --log-level
  - WARNING
  - --metrics-port
  - "9090"
```

## Configuration Precedence

Configuration can be set in multiple ways with the following precedence (highest to lowest):

1. **Direct args override** (`args` in values.yaml): Bypasses all CLI configuration
2. **Helm --set flags**: Override specific CLI configuration values
3. **Values override file**: Custom values.yaml file with CLI configuration
4. **Default values.yaml**: Default CLI configuration (INFO logging, port 9090)
5. **Dockerfile CMD**: Container default if no configuration specified

### Configuration Methods Comparison

| Method | Use Case | Example | Precedence |
|--------|----------|---------|------------|
| Direct `args` | Complete control, advanced use | `args: [run, --log-level, DEBUG]` | Highest |
| CLI `--set` flags | Quick overrides | `--set cli.flags.logLevel=DEBUG` | High |
| CLI override file | Production configs | `cli: {flags: {logLevel: INFO}}` | Medium |
| Default values | Standard deployment | Built into values.yaml | Low |
| Dockerfile CMD | Fallback | `CMD ["run"]` | Lowest |

## Environment Variables

The operator supports both CLI flags and environment variables:

| Variable | CLI Flag | CLI Config | Default | Notes |
|----------|----------|------------|---------|-------|
| `LOG_LEVEL` | `--log-level` | `cli.flags.logLevel` | `INFO` | CLI flag takes precedence |
| `METRICS_PORT` | `--metrics-port` | `cli.flags.metricsPort` | `9090` | CLI flag takes precedence |

**Recommendation:** Use CLI flags (via `cli.flags`) as they provide better type safety and validation.

## Testing

### Test Helm Template Generation

```bash
# Verify template generates valid YAML
helm template oculus-operator ./helm/oculus-operator

# Test with custom args
helm template oculus-operator ./helm/oculus-operator \
  --set 'args[0]=run' \
  --set 'args[1]=--log-level' \
  --set 'args[2]=DEBUG'

# Test with override file
helm template oculus-operator ./helm/oculus-operator \
  -f helm/oculus-operator/values-override-example.yaml
```

### Test Docker Container

```bash
# Build image
cd operator
docker build -t oculus-operator:test .

# Test default (should start operator)
docker run --rm oculus-operator:test

# Test help
docker run --rm oculus-operator:test --help

# Test run with options
docker run --rm oculus-operator:test run --help
```

## Backward Compatibility

The changes maintain full backward compatibility:

| Scenario | Before | After | Status |
|----------|--------|-------|--------|
| Default Docker run | Starts operator | Starts operator | ✅ Compatible |
| Default Helm install | Starts operator | Starts operator | ✅ Compatible |
| Override command | Not supported | Supported | ✅ New feature |
| Override args | Not supported | Supported | ✅ New feature |
| Environment variables | Supported | Supported | ✅ Compatible |

## Troubleshooting

### Container Exits Immediately

**Cause**: Missing `run` argument

**Solution**: Ensure args include `run`:

```yaml
args:
  - run
```

### CLI Flag Not Applied

**Cause**: Using environment variable instead of CLI flag

**Solution**: Use args for CLI flags:

```yaml
# Correct
args:
  - run
  - --log-level
  - DEBUG

# Incorrect (env var approach - still works but less preferred)
env:
  - name: LOG_LEVEL
    value: DEBUG
```

### Custom Command Override

If you need to completely override the ENTRYPOINT:

```yaml
# values.yaml
command:
  - uv
  - run
  - python
  - -m
  - oculus_operator.main
args:
  - run
  - --log-level
  - DEBUG
```

## Examples

### Production Configuration (Recommended)

```yaml
# values-production.yaml
image:
  repository: northpowered/oculus-operator
  tag: "1.0.0"
  pullPolicy: IfNotPresent

replicaCount: 1

# Use structured CLI configuration
cli:
  command: run
  flags:
    logLevel: INFO
    metricsPort: 9090
  useCLIFlags: true

resources:
  requests:
    cpu: 200m
    memory: 256Mi
  limits:
    cpu: 1000m
    memory: 1Gi

metrics:
  port: 9090
  enabled: true
```

Install:
```bash
helm install oculus-operator ./helm/oculus-operator -f values-production.yaml
```

Generated args:
```yaml
args:
  - run
  - --log-level
  - INFO
  - --metrics-port
  - "9090"
```

### Development Configuration

```yaml
# values-development.yaml
image:
  repository: northpowered/oculus-operator
  tag: "latest"
  pullPolicy: Always

# Debug logging for development
cli:
  command: run
  flags:
    logLevel: DEBUG
    metricsPort: 9090
  useCLIFlags: true

resources:
  requests:
    cpu: 100m
    memory: 128Mi
  limits:
    cpu: 500m
    memory: 512Mi
```

Install:
```bash
helm install oculus-operator ./helm/oculus-operator -f values-development.yaml
```

Generated args:
```yaml
args:
  - run
  - --log-level
  - DEBUG
  - --metrics-port
  - "9090"
```

### Advanced: Direct Args Override

For complete control (bypasses CLI configuration):

```yaml
# values-advanced.yaml
image:
  repository: northpowered/oculus-operator
  tag: "1.0.0"

# Direct args override
args:
  - run
  - --log-level
  - WARNING
  - --metrics-port
  - "8080"

resources:
  requests:
    cpu: 200m
    memory: 256Mi
```

Install:
```bash
helm install oculus-operator ./helm/oculus-operator -f values-advanced.yaml
```

## References

- [CLI Reference](../operator/docs/cli-reference.md) - Complete CLI documentation
- [Docker ENTRYPOINT vs CMD](https://docs.docker.com/reference/dockerfile/#understand-how-cmd-and-entrypoint-interact)
- [Kubernetes Command and Arguments](https://kubernetes.io/docs/tasks/inject-data-application/define-command-argument-container/)

