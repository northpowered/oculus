# Oculus Kubernetes Operator

A Kubernetes operator built with [Kopf](https://github.com/nolar/kopf) to manage Oculus observability platform deployments and tenants.

## Overview

The Oculus operator provides declarative management of:
- **OculusPlatform**: Deploy and manage Oculus observability platform instances
- **Tenant**: Manage tenants for multitenant deployments

## Documentation

- **[DEPLOYMENT_PLAN.md](DEPLOYMENT_PLAN.md)**: Complete deployment guide (CRDs, operator, clusters, troubleshooting)
- **[OPERATOR_FLOWS.md](OPERATOR_FLOWS.md)**: Detailed operational flows and architecture
- **[DEVELOPER_QUICKSTART.md](DEVELOPER_QUICKSTART.md)**: Quick reference for developers
- **[NAMESPACE_MANAGEMENT.md](NAMESPACE_MANAGEMENT.md)**: How namespace management works
- **[VERSION_MANAGEMENT.md](VERSION_MANAGEMENT.md)**: Component version management
- **[RESOURCE_MANAGEMENT.md](RESOURCE_MANAGEMENT.md)**: Resource and HPA management
- **[MANIFEST_GENERATION.md](MANIFEST_GENERATION.md)**: Dynamic manifest generation system (detailed guide)
- **[DYNAMIC_GENERATION.md](DYNAMIC_GENERATION.md)**: Dynamic manifest generation overview
- **[docs/INGRESS_CONFIGURATION.md](docs/INGRESS_CONFIGURATION.md)**: Ingress configuration guide for Gateway and Grafana
- **[docs/INGRESS_TROUBLESHOOTING.md](docs/INGRESS_TROUBLESHOOTING.md)**: Troubleshooting guide for ingress issues
- **[docs/WEBHOOK_CERTIFICATES.md](docs/WEBHOOK_CERTIFICATES.md)**: Webhook certificate management (cert-manager, self-signed, manual)

## Features

- ✅ Declarative platform deployment management
- ✅ Tenant lifecycle management
- ✅ Pydantic-based validation
- ✅ **Webhook validation** for resource admission control
- ✅ Status monitoring and reconciliation
- ✅ Built with Python 3.13 and Kopf framework

## Architecture

```
┌─────────────────────────────────────────┐
│     Kubernetes API Server               │
│  ┌──────────────┐  ┌──────────────┐    │
│  │ OculusPlatform│  │   Tenant    │    │
│  │     CRD      │  │     CRD     │    │
│  └──────┬───────┘  └──────┬───────┘    │
└─────────┼──────────────────┼───────────┘
          │                  │
          ▼                  ▼
┌─────────────────────────────────────────┐
│     Oculus Operator (Kopf)              │
│  ┌──────────────┐  ┌──────────────┐    │
│  │   Handlers   │  │   Managers   │    │
│  └──────┬───────┘  └──────┬───────┘    │
└─────────┼──────────────────┼───────────┘
          │                  │
          ▼                  ▼
┌─────────────────────────────────────────┐
│     Kubernetes Resources                │
│  (Namespaces, Secrets, ConfigMaps)      │
└─────────────────────────────────────────┘
```

## Configuration System

The operator uses **Pydantic models** for type-safe configuration generation:

```
OculusSpec (CRD) → Pydantic Models → Renderers → YAML/INI/JSON Configs → ConfigMaps
```

### Key Components

- **`configs/`** - Pydantic models for component configurations
  - `mimir/` - Grafana Mimir (metrics storage)
  - `loki/` - Grafana Loki (log aggregation)
  - `tempo/` - Grafana Tempo (distributed tracing)
  - `grafana/` - Grafana (visualization)
  - `traefik/` - Traefik Gateway (API gateway)
  - `consul/` - HashiCorp Consul (service mesh & KV store)
- **`renderers/`** - Classes that generate configs from OculusSpec
- **`models.py`** - CRD specification models

### Documentation

- **[docs/PYDANTIC_MIGRATION.md](docs/PYDANTIC_MIGRATION.md)** - Migration from old templates
- **[docs/CONFIG_MODELS.md](docs/CONFIG_MODELS.md)** - Configuration models reference
- **[docs/RENDERERS.md](docs/RENDERERS.md)** - Renderer usage guide
- **[docs/EXTENDING.md](docs/EXTENDING.md)** - How to add new configurations

### Example

```python
from oculus_operator.renderers import (
    MimirRenderer,
    TraefikRenderer,
    ConsulRenderer
)
from oculus_operator.models import OculusSpec

# Parse CRD spec
spec = OculusSpec.model_validate(crd_data["spec"])

# Generate Mimir configuration
mimir_renderer = MimirRenderer("oculus", spec)
distributor_config = mimir_renderer.render("distributor")

# Generate Gateway (Traefik) configuration
traefik_renderer = TraefikRenderer("oculus", spec)
static_config = traefik_renderer.render("static")
dynamic_config = traefik_renderer.render("dynamic")

# Generate Consul configuration
consul_renderer = ConsulRenderer("oculus", spec)
consul_config = consul_renderer.render("server")
```

### Benefits

- ✅ **Type Safety**: Full type checking for all configurations
- ✅ **Validation**: Automatic validation against component requirements
- ✅ **IDE Support**: Autocomplete and inline documentation
- ✅ **Testing**: Comprehensive unit test coverage (204+ tests)
- ✅ **Maintainability**: Easier to understand and modify

## Prerequisites

- Kubernetes cluster (v1.24+)
- Python 3.13+
- uv (for dependency management) - see [uv documentation](https://docs.astral.sh/uv/)
- kubectl configured
- Docker (for building operator image)
  - Docker image uses `ghcr.io/astral-sh/uv:python3.13-alpine` (official uv Alpine image)

## Installation

### 1. Install CRDs

```bash
kubectl apply -f operator/k8s/crd.yaml
```

### 2. Generate Webhook Certificates

Before deploying the operator, you need to generate TLS certificates for webhook validation:

**Option A: Using cert-manager (Recommended for production)**

```bash
# Install cert-manager (if not already installed)
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml

# Wait for cert-manager to be ready
kubectl wait --for=condition=ready pod -l app.kubernetes.io/instance=cert-manager -n cert-manager --timeout=90s

# Deploy cert-manager resources
kubectl apply -f operator/k8s/cert-manager.yaml
```

**Option B: Self-signed certificates (For development/testing)**

```bash
# Generate self-signed certificates
cd operator
./scripts/generate-webhook-certs.sh
```

### 3. Deploy Operator

```bash
# Build operator image (optional, if using custom image)
docker build -t oculus-operator:latest operator/

# Deploy operator
kubectl apply -k operator/k8s/
```

### 4. Verify Installation

```bash
# Check operator pod
kubectl get pods -n oculus-operator

# Check CRDs
kubectl get crd | grep oculus.io

# Check webhook configurations
kubectl get validatingwebhookconfiguration | grep oculus

# Check webhook service
kubectl get svc -n oculus-operator oculus-operator-webhook
```

## Usage

### Deploy Oculus Platform

Create an `OculusPlatform` resource:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-main
  namespace: default
spec:
  namespace: oculus
  storage:
    s3:
      endpoint: s3.amazonaws.com
      bucketName: oculus-data
      accessKeyId: your-access-key
      secretAccessKey: your-secret-key
  mimir:
    replicas: 3
  loki:
    replicas: 3
  tempo:
    replicas: 3
  grafana:
    replicas: 2
```

Apply it:

```bash
kubectl apply -f examples/crd/oculus-platform.yaml
```

Check status:

```bash
kubectl get oculusplatform oculus-main -o yaml
kubectl describe oculusplatform oculus-main
```

## Ingress Configuration

The Oculus operator supports Kubernetes Ingress resources to provide external access to the Gateway and Grafana components.

### Gateway Ingress

Expose the Oculus Gateway for external agent connections and API access:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-platform
spec:
  gateway:
    enabled: true
    ingress:
      enabled: true
      host: gateway.oculus.example.com
      className: nginx
      tls:
        enabled: true
        secretName: gateway-tls-secret
```

### Grafana Ingress

Expose Grafana UI for web browser access:

```yaml
spec:
  grafana:
    enabled: true
    ingress:
      enabled: true
      host: grafana.oculus.example.com
      className: nginx
      tls:
        enabled: true
        secretName: grafana-tls-secret
```

### Subpath Deployment

Deploy Grafana under a path prefix (e.g., `/grafana`):

```yaml
spec:
  grafana:
    ingress:
      enabled: true
      host: oculus.example.com
      pathPrefix: /grafana
      className: nginx
```

For detailed configuration options, see the [Ingress Configuration Guide](docs/INGRESS_CONFIGURATION.md).

## Manifest Generation

The operator uses **dynamic manifest generation** to create all Kubernetes resources from the `OculusPlatform` CRD specification. This eliminates the need for static YAML manifests and provides a single source of truth.

### How It Works

1. **CRD Specification**: You define your platform configuration in the `OculusPlatform` CRD
2. **Pydantic Validation**: The spec is validated using Pydantic models for type safety
3. **Component Builders**: Each component (Mimir, Loki, Tempo, etc.) has a builder that generates all its resources
4. **Resource Generation**: Generators create Kubernetes client objects (Deployments, StatefulSets, Services, ConfigMaps, RBAC)
5. **Resource Application**: The operator applies all generated resources to the cluster

### Enabling Dynamic Generation

Dynamic generation is **enabled by default**. You can explicitly enable it:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-main
spec:
  useDynamicGeneration: true  # Default, can be omitted
  namespace: oculus
  # ... rest of config
```

### Benefits

- ✅ **Single Source of Truth**: CRD spec is the only configuration needed
- ✅ **Type Safety**: Pydantic ensures valid configurations
- ✅ **Namespace Flexibility**: Built-in namespace handling
- ✅ **Consistency**: All resources follow the same patterns
- ✅ **Maintainability**: Changes in one place propagate everywhere

### Legacy Mode

If you need to use static manifests (for backward compatibility), set `useDynamicGeneration: false`:

```yaml
spec:
  useDynamicGeneration: false  # Use static manifests from k8s/ directory
```

### Migration Guide

**From Legacy to Dynamic Generation:**

1. **Test First**: Create a test `OculusPlatform` with `useDynamicGeneration: true`
2. **Verify Resources**: Check that all resources are created correctly
   ```bash
   kubectl get all -n <namespace>
   kubectl get configmaps -n <namespace>
   kubectl get statefulsets -n <namespace>
   kubectl get deployments -n <namespace>
   ```
3. **Compare**: Compare generated resources with static manifests (if any)
4. **Migrate Production**: Update production CRDs to use dynamic generation
   ```bash
   kubectl patch oculusplatform <name> --type merge -p '{"spec":{"useDynamicGeneration":true}}'
   ```
5. **Monitor**: Watch operator logs for any issues
   ```bash
   kubectl logs -n oculus-operator deployment/oculus-operator -f
   ```

For detailed information, see **[MANIFEST_GENERATION.md](MANIFEST_GENERATION.md)**.

### Create Tenant

Create a `Tenant` resource:

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: tenant-production
  namespace: default
spec:
  tenantId: production
  description: Production environment tenant
  limits:
    ingestionRate: 50000
    maxSeries: 200000
```

Apply it:

```bash
kubectl apply -f examples/crd/tenant.yaml
```

Check status:

```bash
kubectl get tenants
kubectl describe tenant tenant-production
```

## Resource Specifications

### OculusPlatform Spec

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `namespace` | string | No | `oculus` | Kubernetes namespace for Oculus components |
| `useDynamicGeneration` | boolean | No | `true` | Use dynamic manifest generation (default: true) |
| `multitenancy.enabled` | boolean | No | `true` | Enable multitenancy |
| `multitenancy.tenantHeader` | string | No | `X-Scope-OrgID` | HTTP header for tenant ID |
| `multitenancy.defaultTenant` | string | No | `default` | Default tenant ID |
| `storage.s3.endpoint` | string | Yes | - | S3 endpoint URL |
| `storage.s3.bucketName` | string | Yes | - | S3 bucket name |
| `storage.s3.region` | string | No | `us-east-1` | S3 region |
| `storage.s3.accessKeyId` | string | No | - | S3 access key |
| `storage.s3.secretAccessKey` | string | No | - | S3 secret key |
| `storage.s3.forcePathStyle` | boolean | No | `false` | Use path-style addressing (for MinIO) |
| `mimir.enabled` | boolean | No | `true` | Enable Mimir |
| `mimir.replicas` | integer | No | `3` | Number of Mimir replicas |
| `mimir.version` | string | No | `2.15.0` | Mimir image version/tag |
| `mimir.resources` | object | No | - | Resource requests/limits for all Mimir microservices |
| `mimir.hpa` | object | No | - | HPA configuration for Mimir Deployments |
| `loki.enabled` | boolean | No | `true` | Enable Loki |
| `loki.replicas` | integer | No | `3` | Number of Loki replicas |
| `loki.version` | string | No | `2.9.0` | Loki image version/tag |
| `loki.resources` | object | No | - | Resource requests/limits for all Loki microservices |
| `loki.hpa` | object | No | - | HPA configuration for Loki Deployments |
| `tempo.enabled` | boolean | No | `true` | Enable Tempo |
| `tempo.replicas` | integer | No | `3` | Number of Tempo replicas |
| `tempo.version` | string | No | `2.3.0` | Tempo image version/tag |
| `tempo.resources` | object | No | - | Resource requests/limits for all Tempo microservices |
| `tempo.hpa` | object | No | - | HPA configuration for Tempo Deployments |
| `grafana.enabled` | boolean | No | `true` | Enable Grafana |
| `grafana.replicas` | integer | No | `2` | Number of Grafana replicas |
| `grafana.version` | string | No | `10.2.0` | Grafana image version/tag |
| `grafana.resources` | object | No | - | Resource configuration for Grafana |
| `grafana.hpa` | object | No | - | HPA configuration for Grafana |
| `grafana.ingress` | object | No | - | Ingress configuration for Grafana (see [Ingress docs](docs/INGRESS_CONFIGURATION.md)) |
| `gateway.ingress` | object | No | - | Ingress configuration for Gateway (see [Ingress docs](docs/INGRESS_CONFIGURATION.md)) |
| `consul.enabled` | boolean | No | `true` | Enable Consul |
| `consul.replicas` | integer | No | `3` | Number of Consul replicas |
| `consul.version` | string | No | `1.18.0` | Consul image version/tag |
| `minio.enabled` | boolean | No | `false` | Enable MinIO |
| `minio.replicas` | integer | No | `1` | Number of MinIO replicas |
| `minio.version` | string | No | `RELEASE.2024-01-16T16-07-38Z` | MinIO image version/tag |

### Tenant Spec

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `tenantId` | string | Yes | Unique tenant identifier (alphanumeric, hyphens, underscores) |
| `description` | string | No | Tenant description |
| `limits` | object | No | Resource limits for the tenant |
| `labels` | object | No | Labels to apply to tenant resources |
| `annotations` | object | No | Annotations to apply to tenant resources |

## Status Fields

### OculusPlatform Status

- `phase`: Current deployment phase (`Pending`, `Deploying`, `PartiallyReady`, `Ready`)
- `components`: Map of component names to their status
- `message`: Human-readable status message
- `observedGeneration`: Last observed generation

### Tenant Status

- `phase`: Current tenant phase (`Pending`, `Active`, `Unknown`)
- `createdAt`: Creation timestamp
- `lastUpdated`: Last update timestamp
- `message`: Human-readable status message
- `observedGeneration`: Last observed generation

## Development

### Local Development

1. **Install uv** (if not already installed):
   ```bash
   # macOS and Linux
   curl -LsSf https://astral.sh/uv/install.sh | sh
   
   # Windows
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   
   # Or with pip
   pip install uv
   ```

2. **Install dependencies**:
   ```bash
   cd operator
   uv sync
   ```

3. **Run operator locally**:
   ```bash
   # Make sure kubectl is configured
   export KUBECONFIG=~/.kube/config
   
   # Run operator using uv
   uv run python -m oculus_operator.main
   
   # Or activate the virtual environment first
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   python -m oculus_operator.main
   ```

4. **Test with example resources**:
   ```bash
   kubectl apply -f examples/crd/oculus-platform.yaml
   kubectl apply -f examples/crd/tenant.yaml
   ```

### Building Docker Image

```bash
docker build -t oculus-operator:latest operator/
```

### Testing

```bash
# Run tests using uv
uv run pytest tests/
```

### uv Commands

```bash
# Install all dependencies (including dev dependencies)
uv sync

# Install only production dependencies
uv sync --no-dev

# Add a new dependency
uv add <package-name>

# Add a new dev dependency
uv add --dev <package-name>

# Update dependencies
uv lock --upgrade

# Show dependency tree
uv tree

# Export to requirements.txt (for compatibility)
uv pip compile pyproject.toml -o requirements.txt
```

## Troubleshooting

### Operator Not Starting

```bash
# Check operator logs
kubectl logs -n oculus-operator deployment/oculus-operator

# Check RBAC permissions
kubectl describe clusterrole oculus-operator
```

### Resources Not Being Created

```bash
# Check CRD installation
kubectl get crd oculusplatforms.oculus.io
kubectl get crd tenants.oculus.io

# Check resource events
kubectl describe oculusplatform <name>
kubectl describe tenant <name>
```

### Validation Errors

The operator uses Pydantic for validation. Check the operator logs for validation error details:

```bash
kubectl logs -n oculus-operator deployment/oculus-operator | grep -i error
```

## Webhook Validation

The operator includes validating admission webhooks that enforce validation rules before resources are created or updated in the cluster.

### Validation Rules

**OculusPlatform Validation:**
- ✅ Required fields: `storage.s3.endpoint` and `storage.s3.bucketName`
- ✅ Namespace name format (DNS-1123 label, max 63 characters)
- ✅ At least one component must be enabled
- ✅ Replica counts must be between 1-10
- ✅ Pydantic model validation

**Tenant Validation:**
- ✅ Required field: `tenantId`
- ✅ Tenant ID format (DNS-1123 label, max 63 characters)
- ✅ Reserved tenant IDs are blocked (`default`, `system`, `admin`, `kube-system`)
- ✅ Pydantic model validation

### Testing Webhook Validation

```bash
# Test invalid OculusPlatform (missing required field)
kubectl apply -f - <<EOF
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-invalid
spec:
  namespace: oculus
  storage:
    s3:
      endpoint: "s3.amazonaws.com"
      # Missing bucketName - should be rejected
EOF

# Test invalid Tenant (reserved ID)
kubectl apply -f - <<EOF
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: test-reserved
spec:
  tenantId: "default"  # Reserved - should be rejected
EOF
```

### Webhook Troubleshooting

```bash
# Check webhook configuration
kubectl get validatingwebhookconfiguration oculus-platform-validator.oculus.io -o yaml
kubectl get validatingwebhookconfiguration tenant-validator.oculus.io -o yaml

# Check webhook service
kubectl get svc -n oculus-operator oculus-operator-webhook

# Check webhook certificates
kubectl get secret -n oculus-operator oculus-operator-webhook-certs

# View webhook admission logs
kubectl logs -n oculus-operator deployment/oculus-operator | grep -i webhook

# Test webhook connectivity
kubectl run -it --rm debug --image=curlimages/curl --restart=Never -- \
  curl -k https://oculus-operator-webhook.oculus-operator.svc:443/validate-oculusplatforms
```

## Limitations

- Currently, the operator manages namespaces and secrets. Full component deployment (StatefulSets, Deployments) is not yet implemented.
- The operator focuses on configuration management; actual component deployment should be handled by Helm charts or other deployment tools.
- Tenant limits are stored but not yet enforced by the operator.

## Metrics and Observability

The operator exposes Prometheus metrics on port 9090 at the `/metrics` endpoint.

### Available Metrics

**Resource Operations:**
- `oculus_operator_resource_operations_total` - Total resource operations (create, update, delete)
- `oculus_operator_resource_operation_duration_seconds` - Duration of resource operations

**Resource Status:**
- `oculus_operator_oculus_platform_status` - OculusPlatform resource status
- `oculus_operator_tenant_status` - Tenant resource status
- `oculus_operator_component_status` - Component status (mimir, loki, tempo, grafana)

**Webhook Metrics:**
- `oculus_operator_webhook_requests_total` - Total webhook requests (allowed, denied, error)
- `oculus_operator_webhook_request_duration_seconds` - Webhook request duration

**Error Metrics:**
- `oculus_operator_errors_total` - Total errors by type and resource

**Reconcile Metrics:**
- `oculus_operator_reconcile_attempts_total` - Total reconcile attempts
- `oculus_operator_reconcile_duration_seconds` - Reconcile operation duration

**Operator Info:**
- `oculus_operator_info` - Operator version and build information

### Accessing Metrics

```bash
# Port-forward to access metrics locally
kubectl port-forward -n oculus-operator deployment/oculus-operator 9090:9090

# Query metrics
curl http://localhost:9090/metrics
```

### Prometheus Scraping

If you have Prometheus Operator installed, you can use the ServiceMonitor:

```bash
# Deploy ServiceMonitor
kubectl apply -f operator/k8s/servicemonitor.yaml
```

The ServiceMonitor will automatically configure Prometheus to scrape metrics from the operator.

### Example Queries

```promql
# Count of OculusPlatform resources by phase
sum by (phase) (oculus_operator_oculus_platform_status)

# Webhook request rate
rate(oculus_operator_webhook_requests_total[5m])

# Average reconcile duration
avg(oculus_operator_reconcile_duration_seconds)

# Error rate by resource type
rate(oculus_operator_errors_total[5m])
```

## Roadmap

- [ ] Full component deployment automation
- [ ] Tenant limit enforcement
- [ ] Integration with Oculus central configuration
- [x] Webhook validation
- [ ] Mutating webhooks for default value injection
- [x] Metrics and monitoring
- [ ] Operator SDK migration (optional)

## Contributing

Contributions are welcome! Please read the contributing guidelines before submitting PRs.

## License

Apache License 2.0

## References

- [Kopf Framework](https://github.com/nolar/kopf)
- [Kopf Documentation](https://kopf.readthedocs.io/)
- [Pydantic Documentation](https://docs.pydantic.dev/)

