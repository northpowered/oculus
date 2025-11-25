# Oculus Operator Project Structure

This document describes the structure of the Oculus operator project.

## Directory Structure

```
operator/
├── src/
│   └── oculus_operator/          # Main operator package
│       ├── __init__.py
│       ├── main.py              # Entry point
│       ├── handlers.py          # Kopf event handlers
│       ├── models.py            # Pydantic models
│       ├── serialization.py     # CRD serialization
│       ├── oculus_handler.py    # OculusPlatform handler
│       ├── tenant_handler.py    # Tenant handler
│       ├── resource_applier.py  # Resource application logic
│       ├── resource_deployer.py # Resource deployment
│       ├── resource_updater.py  # Resource updates
│       ├── hpa_manager.py       # HPA management
│       ├── image_manager.py    # Image version management
│       ├── metrics.py           # Prometheus metrics
│       ├── metrics_server.py    # Metrics HTTP server
│       ├── builders/            # Component builders
│       │   ├── __init__.py
│       │   ├── base.py          # Base builder class
│       │   ├── component_builder.py  # Orchestrator
│       │   ├── mimir_builder.py
│       │   ├── loki_builder.py
│       │   ├── tempo_builder.py
│       │   ├── grafana_builder.py
│       │   ├── consul_builder.py
│       │   └── minio_builder.py
│       ├── generators/          # Resource generators
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── deployment_generator.py
│       │   ├── statefulset_generator.py
│       │   ├── service_generator.py
│       │   ├── configmap_generator.py
│       │   └── rbac_generator.py
│       ├── configs/             # NEW: Pydantic config models
│       │   ├── __init__.py
│       │   ├── base.py          # Base config class
│       │   ├── validators.py    # Shared validators
│       │   ├── mimir/           # Mimir configuration models
│       │   ├── loki/            # Loki configuration models
│       │   ├── tempo/           # Tempo configuration models
│       │   ├── grafana/         # Grafana configuration models
│       │   ├── traefik/         # Traefik (Gateway) configs
│       │   └── consul/          # Consul configuration models
│       ├── renderers/           # NEW: Config renderers
│       │   ├── __init__.py
│       │   ├── base.py          # Base renderer class
│       │   ├── mimir_renderer.py
│       │   ├── loki_renderer.py
│       │   ├── tempo_renderer.py
│       │   ├── grafana_renderer.py
│       │   ├── traefik_renderer.py
│       │   └── consul_renderer.py
│       ├── templates/           # DEPRECATED: Old f-string templates
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── mimir_config.py
│       │   ├── loki_config.py
│       │   ├── tempo_config.py
│       │   ├── grafana_config.py
│       │   └── consul_config.py
│       └── k8s_models/          # Kubernetes model wrappers
│           ├── __init__.py
│           ├── base.py
│           ├── deployment.py
│           ├── statefulset.py
│           ├── service.py
│           ├── configmap.py
│           └── rbac.py
├── docs/                        # NEW: Comprehensive documentation
│   ├── PYDANTIC_MIGRATION.md   # Migration guide from templates
│   ├── CONFIG_MODELS.md        # Config models API reference
│   ├── RENDERERS.md            # Renderer usage guide
│   ├── EXTENDING.md            # How to add new configurations
│   ├── INGRESS_CONFIGURATION.md
│   └── ...
├── examples/                    # NEW: Usage examples
│   ├── mimir_config_example.py
│   ├── loki_config_example.py
│   ├── tempo_config_example.py
│   ├── grafana_config_example.py
│   ├── traefik_config_example.py
│   └── consul_config_example.py
├── tests/                       # Test suite
│   ├── __init__.py
│   ├── test_models.py
│   ├── test_handlers.py
│   ├── test_builders.py
│   ├── test_configs/            # NEW: Config model tests
│   │   ├── test_mimir_configs.py
│   │   ├── test_loki_configs.py
│   │   ├── test_tempo_configs.py
│   │   ├── test_grafana_configs.py
│   │   ├── test_traefik_configs.py
│   │   ├── test_consul_configs.py
│   │   └── test_validators.py
│   ├── test_renderers/          # NEW: Renderer tests
│   │   ├── test_mimir_renderer.py
│   │   ├── test_loki_renderer.py
│   │   ├── test_tempo_renderer.py
│   │   ├── test_grafana_renderer.py
│   │   ├── test_traefik_renderer.py
│   │   └── test_consul_renderer.py
│   └── ...
├── k8s/                        # Operator deployment manifests
│   ├── crd.yaml               # Custom Resource Definitions
│   ├── deployment.yaml        # Operator deployment
│   ├── service.yaml           # Operator service
│   ├── rbac.yaml              # RBAC for operator
│   ├── webhook.yaml           # Webhook configuration
│   ├── cert-manager.yaml      # Cert-manager resources
│   ├── servicemonitor.yaml    # Prometheus ServiceMonitor
│   └── kustomization.yaml     # Kustomize config
├── scripts/                    # Utility scripts
│   ├── generate-webhook-certs.sh
│   └── ...
├── pyproject.toml             # Python project configuration
├── uv.lock                    # Dependency lock file
├── requirements.txt           # Exported requirements
├── Dockerfile                 # Operator container image
├── Makefile                   # Build and test commands
├── README.md                  # Main documentation
├── OPERATOR_FLOWS.md          # Operational flows
├── MANIFEST_GENERATION.md     # Manifest generation guide
├── DEVELOPER_QUICKSTART.md    # Developer guide
└── ...                        # Other documentation
```

## Key Components

### Builders (`src/oculus_operator/builders/`)

Component builders generate all Kubernetes resources for each component:
- **MimirBuilder**: Generates Mimir microservices (distributor, ingester, querier, etc.)
- **LokiBuilder**: Generates Loki microservices
- **TempoBuilder**: Generates Tempo microservices
- **GrafanaBuilder**: Generates Grafana resources
- **ConsulBuilder**: Generates Consul resources
- **MinIOBuilder**: Generates MinIO resources

### Generators (`src/oculus_operator/generators/`)

Resource generators create Kubernetes client API objects:
- **DeploymentGenerator**: Creates V1Deployment objects
- **StatefulSetGenerator**: Creates V1StatefulSet objects
- **ServiceGenerator**: Creates V1Service objects
- **ConfigMapGenerator**: Creates V1ConfigMap objects
- **RBACGenerator**: Creates ServiceAccount, Role, RoleBinding

### Configuration Models (`src/oculus_operator/configs/`)

**NEW**: Pydantic models for type-safe configuration generation:
- **Mimir**: `configs/mimir/` - Complete Mimir configuration models
- **Loki**: `configs/loki/` - Complete Loki configuration models
- **Tempo**: `configs/tempo/` - Complete Tempo configuration models
- **Grafana**: `configs/grafana/` - Grafana server and datasource models
- **Traefik**: `configs/traefik/` - Traefik Gateway static and dynamic configs
- **Consul**: `configs/consul/` - Consul server configuration models

### Renderers (`src/oculus_operator/renderers/`)

**NEW**: Classes that generate component configurations from OculusSpec:
- **MimirRenderer**: Generates Mimir component configs (YAML)
- **LokiRenderer**: Generates Loki component configs (YAML)
- **TempoRenderer**: Generates Tempo component configs (YAML)
- **GrafanaRenderer**: Generates Grafana server (INI) and datasources (YAML)
- **TraefikRenderer**: Generates Gateway static/dynamic configs (YAML)
- **ConsulRenderer**: Generates Consul server config (JSON)

### Templates (`src/oculus_operator/templates/`)

**DEPRECATED**: Old f-string configuration templates:
- **MimirConfigTemplate**: Mimir configuration YAML (deprecated)
- **LokiConfigTemplate**: Loki configuration YAML (deprecated)
- **TempoConfigTemplate**: Tempo configuration YAML (deprecated)
- **GrafanaConfigTemplate**: Grafana configuration (deprecated)
- **ConsulConfigTemplate**: Consul configuration JSON (deprecated)

**Migration**: Use `renderers/` instead for type-safe configuration generation.

### Models (`src/oculus_operator/models.py`)

Pydantic models for type-safe CRD specifications:
- **OculusSpec**: OculusPlatform CRD spec
- **TenantSpec**: Tenant CRD spec
- **ComponentConfig**: Component configuration
- **StorageConfig**: Storage configuration
- **MultitenancyConfig**: Multitenancy configuration

## Python Project Structure

The operator follows standard Python project structure:

- **Package location**: `src/oculus_operator/` (src layout)
- **Dependency management**: Poetry (`pyproject.toml`)
- **Testing**: pytest with coverage
- **Code quality**: black, isort, flake8, mypy
- **Container**: Dockerfile for operator image

## Entry Point

The operator entry point is `src/oculus_operator/main.py`, which:
1. Initializes Kopf framework
2. Registers event handlers
3. Starts the operator

## Deployment

The operator is deployed using manifests in `k8s/`:
- CRD definitions
- Operator Deployment
- RBAC resources
- Webhook configuration
- ServiceMonitor for metrics

## Examples

CRD examples are located in `examples/crd/` at the project root:
- `oculus-platform.yaml`: OculusPlatform CRD examples
- `tenant.yaml`: Tenant CRD examples

## Related Documentation

- [README.md](README.md): Operator overview and usage
- [MANIFEST_GENERATION.md](MANIFEST_GENERATION.md): Dynamic manifest generation
- [OPERATOR_FLOWS.md](OPERATOR_FLOWS.md): Operational flows
- [DEVELOPER_QUICKSTART.md](DEVELOPER_QUICKSTART.md): Developer guide

