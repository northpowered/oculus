# Extended Self-Monitoring with Auto-Discovery Labels

## Overview

This feature extends the Oculus self-monitoring capabilities by adding a comprehensive labeling system to all platform components. These labels enable automatic discovery by the Grafana Alloy agent, providing rich metadata for metrics and logs.

## Label Schema

All Oculus components now include the following labels:

```yaml
# Oculus-specific labels for auto-discovery
oculus.io/cluster: {cluster_name}      # From OculusPlatform CRD metadata.name (e.g., "oculus-local")
oculus.io/role: {role_name}            # Component role (metrics, logs, traces, visualization, gateway, storage, agent, service-mesh)
oculus.io/component: {component_name}  # Component name (mimir, loki, tempo, grafana, gateway, consul, minio, self-monitoring)
oculus.io/microservice: {microservice} # Microservice name for multi-microservice components (optional)

# Standard Kubernetes labels (also included)
app.kubernetes.io/name: {component_name}
app.kubernetes.io/component: {microservice_or_component}
app.kubernetes.io/part-of: oculus
app.kubernetes.io/managed-by: oculus-operator
```

## Role Mapping

| Component       | Role           | Component Label  |
|----------------|----------------|------------------|
| Mimir          | metrics        | mimir            |
| Loki           | logs           | loki             |
| Tempo          | traces         | tempo            |
| Grafana        | visualization  | grafana          |
| Gateway        | gateway        | gateway          |
| Consul         | service-mesh   | consul           |
| MinIO          | storage        | minio            |
| Alloy          | agent          | self-monitoring  |

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    OculusPlatform CRD                           │
│  metadata.name: "oculus-local" ──────────────────────┐          │
└─────────────────────────────────────────────────────│──────────┘
                                                       │
                                                       ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Oculus Operator                            │
│  ┌─────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │   Handler   │───▶│  Deployment  │───▶│  Component   │       │
│  │             │    │   Manager    │    │   Builder    │       │
│  └─────────────┘    └──────────────┘    └──────────────┘       │
│         │                  │                    │               │
│         │ cluster_name     │ cluster_name       │ labels        │
│         ▼                  ▼                    ▼               │
│  ┌──────────────────────────────────────────────────────┐      │
│  │              All Component Builders                   │      │
│  │  Mimir │ Loki │ Tempo │ Grafana │ Gateway │ ...      │      │
│  │        Each builder adds oculus.io/* labels          │      │
│  └──────────────────────────────────────────────────────┘      │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Kubernetes Cluster                           │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                 Namespace: oculus-01                     │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐    │   │
│  │  │  Mimir   │ │   Loki   │ │  Tempo   │ │ Grafana  │    │   │
│  │  │ labels:  │ │ labels:  │ │ labels:  │ │ labels:  │    │   │
│  │  │ cluster: │ │ cluster: │ │ cluster: │ │ cluster: │    │   │
│  │  │  local   │ │  local   │ │  local   │ │  local   │    │   │
│  │  │ role:    │ │ role:    │ │ role:    │ │ role:    │    │   │
│  │  │ metrics  │ │  logs    │ │ traces   │ │ viz      │    │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘    │   │
│  │                                                          │   │
│  │  ┌──────────────────────────────────────────────────┐   │   │
│  │  │            Alloy Self-Monitoring Agent           │   │   │
│  │  │  - Discovers pods via oculus.io/* labels         │   │   │
│  │  │  - Scrapes metrics from all Oculus components    │   │   │
│  │  │  - Collects logs with cluster/role/component     │   │   │
│  │  └──────────────────────────────────────────────────┘   │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## How It Works

1. **OculusPlatform CRD Created**: User deploys an OculusPlatform with `metadata.name: "oculus-local"`

2. **Handler Extracts Cluster Name**: The Kopf handler extracts `name` from the CRD metadata

3. **Cluster Name Propagated**: The cluster name is passed through:
   - `handlers.py` → `OculusDeploymentManager.deploy_all_resources()`
   - `OculusDeploymentManager` → `ComponentBuilder.build_all()`
   - `ComponentBuilder` → Each individual builder's `build_all()`

4. **Labels Generated**: Each builder's `get_base_labels()` method now includes:
   - Standard Kubernetes labels
   - Oculus-specific labels (`oculus.io/cluster`, `oculus.io/role`, `oculus.io/component`)

5. **Alloy Discovery**: The Grafana Alloy agent uses these labels to:
   - Filter pods belonging to Oculus (`app.kubernetes.io/part-of: oculus`)
   - Add rich metadata labels to metrics (`oculus_cluster`, `oculus_role`, `oculus_component`)
   - Enrich log entries with cluster and component information

## Benefits

1. **Multi-Cluster Visibility**: Query metrics/logs across multiple Oculus clusters using `oculus_cluster` label
2. **Role-Based Filtering**: Filter by observability domain (metrics, logs, traces, etc.)
3. **Component Drill-Down**: Isolate metrics/logs for specific components
4. **Microservice Analysis**: For multi-microservice components (Mimir, Loki, Tempo), drill down to individual microservices

## Example Queries

### PromQL (Metrics)
```promql
# All Mimir metrics for a specific cluster
{oculus_cluster="oculus-local", oculus_component="mimir"}

# Metrics by role
{oculus_role="metrics"}

# Ingester-specific metrics across all clusters
{oculus_microservice="ingester"}
```

### LogQL (Logs)
```logql
# All logs from a cluster
{oculus_cluster="oculus-local"}

# Gateway logs only
{oculus_component="gateway"}

# Error logs from metrics backends
{oculus_role="metrics"} |= "error"
```

## Files Modified

- `operator/oculus_operator/builders/base.py` - Core label generation
- `operator/oculus_operator/builders/component_builder.py` - Cluster name propagation
- `operator/oculus_operator/builders/*.py` - All component builders updated
- `operator/oculus_operator/configs/alloy/river_config.py` - Alloy discovery with new labels
- `operator/oculus_operator/renderers/alloy_renderer.py` - Cluster name support
- `operator/oculus_operator/handlers.py` - Extracts cluster name from CRD
- `operator/oculus_operator/oculus_handler.py` - Passes cluster name to builders

