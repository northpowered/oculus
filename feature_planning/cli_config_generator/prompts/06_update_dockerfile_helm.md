# Agent Prompt: Update Dockerfile and Helm Chart for New CLI Entrypoint

## Objective

Update the Dockerfile and Helm chart to work with the new Typer-based CLI entrypoint that requires the `run` subcommand.

## Context

We have refactored the operator's `main.py` to use Typer CLI. The new command structure is:

- `python -m oculus_operator.main run` - Start the operator
- `python -m oculus_operator.main cli <tool>` - CLI tools

The current Dockerfile and Helm chart need to be updated to use the new `run` subcommand.

## Current State

### Dockerfile (operator/Dockerfile)

```dockerfile
# Current - runs main.py directly (no subcommand)
CMD ["uv", "run", "oculus_operator/main.py"]
```

### Helm Deployment (helm/oculus-operator/templates/deployment.yaml)

- No `command` or `args` specified
- Relies on Dockerfile's CMD
- Environment variables for configuration

## Task

1. Update Dockerfile CMD to use new CLI structure
2. Add configurable command/args to Helm deployment
3. Update values.yaml with command configuration
4. Ensure backward compatibility

## Requirements

### 1. Update Dockerfile

Location: `operator/Dockerfile`

Update the CMD to use the new Typer CLI:

```dockerfile
# New - uses the 'run' subcommand
CMD ["uv", "run", "python", "-m", "oculus_operator.main", "run"]
```

**Alternative using direct script execution:**

```dockerfile
# Option B - if main.py has proper shebang
CMD ["uv", "run", "python", "oculus_operator/main.py", "run"]
```

### 2. Update Helm Deployment Template

Location: `helm/oculus-operator/templates/deployment.yaml`

Add configurable command and args:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: oculus-operator
  namespace: {{ .Release.Namespace }}
  labels:
    app: oculus-operator
spec:
  replicas: {{ .Values.replicaCount | default 1 }}
  selector:
    matchLabels:
      app: oculus-operator
  template:
    metadata:
      labels:
        app: oculus-operator
      annotations:
        now.local: {{now | toString | sha256sum}}
    spec:
      serviceAccountName: oculus-operator
      containers:
      - name: operator
        image: {{ .Values.image.repository }}:{{ .Values.image.tag | default "latest" }}
        imagePullPolicy: {{ .Values.image.pullPolicy | default "Always" }}
        {{- if .Values.command }}
        command:
          {{- toYaml .Values.command | nindent 10 }}
        {{- end }}
        {{- if .Values.args }}
        args:
          {{- toYaml .Values.args | nindent 10 }}
        {{- end }}
        resources:
          requests:
            cpu: {{ .Values.resources.requests.cpu | default "100m" }}
            memory: {{ .Values.resources.requests.memory | default "128Mi" }}
          limits:
            cpu: {{ .Values.resources.limits.cpu | default "500m" }}
            memory: {{ .Values.resources.limits.memory | default "512Mi" }}
        ports:
        - name: http
          containerPort: 8080
          protocol: TCP
        - name: https-webhook
          containerPort: 9443
          protocol: TCP
        - name: metrics
          containerPort: {{ .Values.metrics.port | default 9090 }}
          protocol: TCP
        env:
        - name: KOPF_RUN_STANDALONE
          value: "true"
        - name: KOPF_NAMESPACE
          value: ""
        - name: LOG_LEVEL
          value: {{ .Values.logLevel | default "INFO" | quote }}
        - name: KOPF_WEBHOOKS_PORT
          value: "9443"
        - name: KOPF_WEBHOOKS_CA_FILE
          value: "/etc/webhook/certs/ca.crt"
        - name: KOPF_WEBHOOKS_CERT_FILE
          value: "/etc/webhook/certs/tls.crt"
        - name: KOPF_WEBHOOKS_KEY_FILE
          value: "/etc/webhook/certs/tls.key"
        - name: METRICS_PORT
          value: {{ .Values.metrics.port | default "9090" | quote }}
        - name: OPERATOR_VERSION
          value: {{ .Chart.AppVersion | default "0.1.0" | quote }}
        volumeMounts:
        - name: webhook-certs
          mountPath: /etc/webhook/certs
          readOnly: true
      volumes:
      - name: webhook-certs
        secret:
          secretName: oculus-operator-webhook-certs
```

### 3. Update values.yaml

Location: `helm/oculus-operator/values.yaml`

Create/update with full configuration:

```yaml
# Operator image configuration
image:
  repository: northpowered/oculus-operator
  tag: latest
  pullPolicy: Always

# Replica count (typically 1 for operators)
replicaCount: 1

# Command override (optional - uses Dockerfile CMD if not set)
# Uncomment to override the default command
# command:
#   - uv
#   - run
#   - python
#   - -m
#   - oculus_operator.main

# Args for the command (appended to command or Dockerfile CMD)
# Default: runs the operator
args:
  - run

# Logging configuration
logLevel: INFO

# Metrics configuration
metrics:
  port: 9090
  enabled: true

# Resource limits
resources:
  requests:
    cpu: 100m
    memory: 128Mi
  limits:
    cpu: 500m
    memory: 512Mi

# Webhook configuration
webhook:
  port: 9443
  certSecretName: oculus-operator-webhook-certs

# Service account
serviceAccount:
  create: true
  name: oculus-operator
```

### 4. Complete Updated Dockerfile

```dockerfile
FROM ghcr.io/astral-sh/uv:python3.13-alpine

# Build arguments for metadata
ARG VERSION=0.1.0
ARG GIT_COMMIT=unknown
ARG GIT_REF=unknown
ARG BUILD_DATE

# Labels for image metadata
LABEL org.opencontainers.image.title="Oculus Operator" \
      org.opencontainers.image.description="Kubernetes operator for managing Oculus observability platform deployments and tenants" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.revision="${GIT_COMMIT}" \
      org.opencontainers.image.source="${GIT_REF}" \
      org.opencontainers.image.created="${BUILD_DATE}" \
      org.opencontainers.image.vendor="Oculus Team"

# Install system dependencies (Alpine packages)
RUN apk add --no-cache \
    gcc \
    musl-dev \
    linux-headers \
    ca-certificates

WORKDIR /app

# Enable bytecode compilation and use system Python
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_SYSTEM_PYTHON=1

# Install dependencies using bind mounts for better caching
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-dev --no-install-project

# Copy the project into the image
ADD . /app

# Sync the project (installs the project itself)
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev

# Create non-root user for security (Alpine uses adduser/addgroup)
RUN addgroup -g 1000 operator && \
    adduser -D -u 1000 -G operator operator && \
    chown -R operator:operator /app

# Set Python path
ENV PYTHONPATH=/app

# Expose ports (for documentation)
# 8080: HTTP/health endpoints
# 9443: Webhook server
# 9090: Metrics server
EXPOSE 8080 9443 9090

# Switch to non-root user
USER operator

# Default entrypoint - can be overridden by Kubernetes
# Uses the new Typer CLI with 'run' subcommand
ENTRYPOINT ["uv", "run", "python", "-m", "oculus_operator.main"]

# Default command - starts the operator
# Can be overridden to use other CLI commands
CMD ["run"]
```

**Key Changes:**
- Split `CMD` into `ENTRYPOINT` + `CMD`
- `ENTRYPOINT` sets the base command
- `CMD` provides default arguments (`run`)
- Allows Kubernetes to override just the args

## Implementation Steps

1. **Update Dockerfile**
   - Change CMD to ENTRYPOINT + CMD pattern
   - Test locally: `docker build -t oculus-operator:test .`
   - Verify: `docker run oculus-operator:test --help`

2. **Update values.yaml**
   - Create comprehensive values file
   - Include all configurable options
   - Document each value

3. **Update deployment.yaml**
   - Add command/args support
   - Use values for configuration
   - Maintain backward compatibility

4. **Test Helm chart**
   ```bash
   # Dry run to verify template
   helm template oculus-operator ./helm/oculus-operator
   
   # Test with custom args
   helm template oculus-operator ./helm/oculus-operator \
     --set args[0]=run \
     --set args[1]=--log-level \
     --set args[2]=DEBUG
   ```

## Validation Checklist

- [ ] Dockerfile updated with ENTRYPOINT + CMD pattern
- [ ] `docker run <image> --help` shows CLI help
- [ ] `docker run <image> run` starts operator
- [ ] `docker run <image> run --help` shows run options
- [ ] values.yaml created with all options
- [ ] deployment.yaml supports command/args override
- [ ] `helm template` produces valid YAML
- [ ] Helm install works with default values
- [ ] Helm install works with custom args

## Docker Command Examples

After the update, the following will work:

```bash
# Default - starts operator
docker run oculus-operator:latest

# Show help
docker run oculus-operator:latest --help

# Start with debug logging
docker run oculus-operator:latest run --log-level DEBUG

# Use CLI tool (for debugging)
docker run -v $(pwd)/crd.yaml:/crd.yaml oculus-operator:latest \
  cli config-generator /crd.yaml -o /output
```

## Helm Override Examples

```yaml
# values-override.yaml
args:
  - run
  - --log-level
  - DEBUG
  - --metrics-port
  - "8080"
```

```bash
helm install oculus-operator ./helm/oculus-operator -f values-override.yaml
```

## Backward Compatibility

The changes maintain backward compatibility:

| Scenario | Before | After |
|----------|--------|-------|
| Default Docker run | Starts operator | Starts operator |
| Helm default install | Starts operator | Starts operator |
| Override command | Not supported | Supported |
| Override args | Not supported | Supported |

## Common Issues and Solutions

### Issue: Container exits immediately
**Solution**: Ensure `run` is passed as argument:
```yaml
args:
  - run
```

### Issue: Log level not applied
**Solution**: Use CLI args instead of env var:
```yaml
args:
  - run
  - --log-level
  - DEBUG
```

### Issue: ENTRYPOINT override in Helm
**Solution**: Use `command` in values.yaml only if needed:
```yaml
command:
  - uv
  - run
  - python
  - -m
  - oculus_operator.main
args:
  - run
```

## Next Steps

After completing this task:
1. Build and test Docker image locally
2. Push image to registry
3. Test Helm chart deployment
4. Update any CI/CD pipelines

## References

- Current Dockerfile: `operator/Dockerfile`
- Current Helm chart: `helm/oculus-operator/`
- Docker ENTRYPOINT vs CMD: https://docs.docker.com/reference/dockerfile/#understand-how-cmd-and-entrypoint-interact
- Kubernetes command/args: https://kubernetes.io/docs/tasks/inject-data-application/define-command-argument-container/

