# Project Structure

```
oculus/
├── README.md                    # Main project documentation
├── aimd/
│   ├── ARCHITECTURE.md          # Detailed architecture documentation
│   ├── DEPLOYMENT.md             # Comprehensive deployment guide
│   ├── QUICKSTART.md             # Quick start guide
│   └── PROJECT_STRUCTURE.md      # This file
├── LICENSE                      # Apache 2.0 License
│
├── config/                      # Centralized configuration
│   ├── oculus-config.yaml       # Main platform configuration file
│   ├── README.md                # Configuration documentation
│   └── MULTITENANCY.md          # Multitenancy guide
│
├── k8s/                         # Kubernetes manifests
│   ├── namespace.yaml           # Oculus namespace
│   ├── kustomization.yaml       # Main kustomization file
│   │
│   ├── storage/                 # Storage configuration
│   │   └── storage-class.yaml   # StorageClass definitions (optional, only for MinIO)
│   │
│   ├── minio/                   # MinIO (Local S3 Storage - Optional)
│   │   ├── namespace.yaml
│   │   ├── secret.yaml          # MinIO credentials
│   │   ├── configmap.yaml
│   │   ├── statefulset.yaml
│   │   ├── service.yaml
│   │   ├── job-create-buckets.yaml  # Job to create required buckets
│   │   ├── kustomization.yaml
│   │   └── README.md            # MinIO deployment guide
│   │
│   ├── mimir/                   # Grafana Mimir (Metrics)
│   │   ├── configmap.yaml       # Mimir configuration
│   │   ├── secret.yaml          # S3 credentials (update before deploy)
│   │   ├── rbac.yaml            # ServiceAccount and RBAC
│   │   ├── service.yaml         # Main service
│   │   ├── service-memberlist.yaml  # Memberlist service
│   │   ├── statefulset.yaml     # Mimir StatefulSet
│   │   └── kustomization.yaml   # Kustomize config
│   │
│   ├── loki/                    # Grafana Loki (Logs)
│   │   ├── configmap.yaml       # Loki configuration
│   │   ├── secret.yaml          # S3 credentials (update before deploy)
│   │   ├── rbac.yaml            # ServiceAccount and RBAC
│   │   ├── service.yaml         # Main service
│   │   ├── service-memberlist.yaml  # Memberlist service
│   │   ├── statefulset.yaml     # Loki StatefulSet
│   │   └── kustomization.yaml   # Kustomize config
│   │
│   ├── tempo/                   # Grafana Tempo (Traces)
│   │   ├── configmap.yaml       # Tempo configuration
│   │   ├── secret.yaml          # S3 credentials (update before deploy)
│   │   ├── rbac.yaml            # ServiceAccount and RBAC
│   │   ├── service.yaml         # Tempo service
│   │   ├── statefulset.yaml     # Tempo StatefulSet
│   │   └── kustomization.yaml   # Kustomize config
│   │
│   └── grafana/                 # Grafana (Visualization)
│       ├── configmap.yaml       # Grafana configuration
│       ├── datasources.yaml     # Auto-configured data sources
│       ├── rbac.yaml            # ServiceAccount and RBAC
│       ├── deployment.yaml      # Grafana Deployment
│       ├── service.yaml         # Grafana service
│       ├── ingress.yaml         # Ingress configuration (optional)
│       └── kustomization.yaml   # Kustomize config
│
├── agents/                      # Grafana Alloy agent configurations
│   ├── README.md                # Agent deployment guide
│   └── alloy/                   # Grafana Alloy configurations
│       ├── k8s/                 # Kubernetes deployment
│       │   ├── namespace.yaml
│       │   ├── configmap.yaml   # Alloy configuration
│       │   ├── deployment.yaml
│       │   ├── service.yaml
│       │   ├── rbac.yaml
│       │   └── kustomization.yaml
│       └── vm/                  # VM/Linux deployment
│           ├── alloy.river      # Alloy configuration file
│           └── alloy.service    # Systemd service file
│
└── scripts/                     # Deployment scripts
    ├── deploy.sh                # Main deployment script (with external S3)
    ├── deploy-with-minio.sh     # Deployment script with MinIO
    ├── generate-configs.sh      # Generate component configs from central config
    ├── undeploy.sh              # Removal script
    └── check-status.sh          # Status check script
```

## Component Overview

### Core Components

1. **Grafana Mimir** (`k8s/mimir/`)
   - Metrics storage and querying
   - Prometheus-compatible API
   - Horizontal scaling support

2. **Grafana Loki** (`k8s/loki/`)
   - Log aggregation and querying
   - LogQL query language
   - Horizontal scaling support

3. **Grafana Tempo** (`k8s/tempo/`)
   - Distributed tracing backend
   - OpenTelemetry, Jaeger, Zipkin support
   - Cost-effective storage

4. **Grafana** (`k8s/grafana/`)
   - Visualization and dashboards
   - Unified observability view
   - Alerting engine

### Agent Components

5. **Grafana Alloy** (`agents/alloy/`)
   - Universal telemetry collector
   - Deployable on remote clusters/VMs
   - Collects metrics, logs, and traces

## Key Files to Update Before Deployment

1. **Central Configuration** (Recommended):
   - `config/oculus-config.yaml` - Main platform configuration
   - Run `./scripts/generate-configs.sh` to generate component configs

2. **S3 Credentials** (Required for external S3):
   - `k8s/mimir/secret.yaml` - Mimir S3 credentials
   - `k8s/loki/secret.yaml` - Loki S3 credentials
   - `k8s/tempo/secret.yaml` - Tempo S3 credentials

3. **S3 Endpoints** (Required):
   - `k8s/mimir/configmap.yaml` - Update S3 endpoint and bucket
   - `k8s/loki/configmap.yaml` - Update S3 endpoint and bucket
   - `k8s/tempo/configmap.yaml` - Update S3 endpoint and bucket

4. **Grafana Configuration** (Recommended):
   - `k8s/grafana/configmap.yaml` - Update admin password and secret key

5. **MinIO Configuration** (If using MinIO):
   - `k8s/minio/secret.yaml` - Update MinIO credentials (default: minioadmin/minioadmin)
   - See `k8s/minio/README.md` for details

6. **Agent Configuration** (For remote clusters):
   - `agents/alloy/k8s/configmap.yaml` - Update Oculus cluster endpoints
   - `agents/alloy/vm/alloy.river` - Update Oculus cluster endpoints

## Deployment Methods

1. **With MinIO** (Recommended for local testing):
   ```bash
   ./scripts/deploy-with-minio.sh
   ```

2. **With External S3** (Production):
   ```bash
   ./scripts/deploy.sh
   ```

3. **Kustomize**:
   ```bash
   kubectl apply -k k8s/
   ```

4. **Manual**:
   ```bash
   kubectl apply -f k8s/<component>/
   ```

## Documentation Files

- `README.md` - Project overview and quick reference
- `aimd/ARCHITECTURE.md` - Detailed architecture documentation
- `aimd/DEPLOYMENT.md` - Comprehensive deployment guide
- `aimd/QUICKSTART.md` - Quick start guide
- `aimd/CONFIGURATION.md` - Configuration guide
- `aimd/PROJECT_STRUCTURE.md` - Project structure overview
- `config/README.md` - Central configuration documentation
- `config/MULTITENANCY.md` - Multitenancy guide
- `agents/README.md` - Agent deployment guide

