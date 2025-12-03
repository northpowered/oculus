# Oculus Self-Monitoring Architecture

## Overview

The Oculus Self-Monitoring component is a Grafana Alloy agent that runs within each Oculus cluster namespace. It provides observability for all Oculus platform components by collecting metrics and logs and sending them through the Oculus gateway to the backend storage (Mimir for metrics, Loki for logs).

## System Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                    Oculus Namespace (e.g., oculus-01)               │
│                                                                     │
│  ┌────────────────────────────────────────────────────────────────┐│
│  │                   Self-Monitoring Alloy Agent                   ││
│  │                                                                  ││
│  │  ┌──────────────────────┐  ┌───────────────────────────────────┐││
│  │  │  Kubernetes         │  │       Data Processing              │││
│  │  │  Discovery          │  │                                    │││
│  │  │                     │  │  ┌─────────────┐  ┌─────────────┐ │││
│  │  │  discovery.         │  │  │ prometheus. │  │ loki.       │ │││
│  │  │  kubernetes         │  │  │ scrape      │  │ source.     │ │││
│  │  │  (namespace filter) │  │  │             │  │ kubernetes  │ │││
│  │  │                     │  │  └──────┬──────┘  └──────┬──────┘ │││
│  │  └──────────┬──────────┘  │         │                │        │││
│  │             │              │         └────────┬───────┘        │││
│  │             └──────────────┤                  │                │││
│  │                            │                  ↓                │││
│  │                            │   ┌──────────────────────────────┐│││
│  │                            │   │     Remote Write            ││││
│  │                            │   │                              ││││
│  │                            │   │  prometheus.remote_write     ││││
│  │                            │   │  → gateway:8080/api/v1/push  ││││
│  │                            │   │                              ││││
│  │                            │   │  loki.write                  ││││
│  │                            │   │  → gateway:8080/loki/...     ││││
│  │                            │   │                              ││││
│  │                            │   │  Header: X-Scope-OrgID       ││││
│  │                            │   └──────────────────────────────┘│││
│  │                            │                                    │││
│  └────────────────────────────┴────────────────────────────────────┘│
│                                        │                             │
│                                        ↓                             │
│  ┌─────────────────────────────────────────────────────────────────┐│
│  │                      Oculus Gateway                              ││
│  │                        (Traefik)                                 ││
│  │                                                                  ││
│  │    /api/v1/push  ───→  mimir-distributor                        ││
│  │    /loki/api/v1/push ───→  loki-distributor                     ││
│  │                                                                  ││
│  └─────────────────────────────────────────────────────────────────┘│
│                    │                        │                        │
│                    ↓                        ↓                        │
│  ┌─────────────────────────┐  ┌─────────────────────────┐           │
│  │        Mimir            │  │         Loki            │           │
│  │    (metrics storage)    │  │     (logs storage)      │           │
│  └─────────────────────────┘  └─────────────────────────┘           │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

## Component Design

### 1. Alloy Agent Pod

```
┌───────────────────────────────────────────────────────────────┐
│              Self-Monitoring Alloy Pod                        │
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │              Alloy Container                             │ │
│  │                                                          │ │
│  │  Image: grafana/alloy:v1.4.0                            │ │
│  │                                                          │ │
│  │  Args:                                                   │ │
│  │    run                                                   │ │
│  │    --server.http.listen-addr=0.0.0.0:12345              │ │
│  │    --storage.path=/var/lib/alloy/data                   │ │
│  │    /etc/alloy/config.river                              │ │
│  │                                                          │ │
│  │  Ports:                                                  │ │
│  │    - 12345 (HTTP API/Metrics)                           │ │
│  │                                                          │ │
│  │  Volume Mounts:                                          │ │
│  │    - /etc/alloy/config.river  (ConfigMap)               │ │
│  │    - /var/lib/alloy/data      (EmptyDir)                │ │
│  │                                                          │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                               │
│  Resources:                                                   │
│    requests:                                                  │
│      cpu: 100m                                               │
│      memory: 256Mi                                           │
│    limits:                                                    │
│      cpu: 500m                                               │
│      memory: 512Mi                                           │
│                                                               │
│  Probes:                                                      │
│    readiness: GET /-/ready :12345                            │
│    liveness:  GET /-/healthy :12345                          │
│                                                               │
└───────────────────────────────────────────────────────────────┘
```

### 2. Configuration Architecture

The Alloy configuration is generated dynamically based on the OculusPlatform CRD spec.

#### River Configuration Structure

```river
// =============================================================================
// Self-Monitoring Alloy Configuration
// Generated by Oculus Operator
// =============================================================================

// Logging configuration
logging {
  level  = "info"   // Configurable via CRD
  format = "logfmt"
}

// =============================================================================
// DISCOVERY: Namespace-Scoped Kubernetes Discovery
// =============================================================================

// Discover pods in the same namespace
discovery.kubernetes "pods" {
  role = "pod"
  namespaces {
    names = ["{{ namespace }}"]  // Restrict to own namespace only
  }
}

// Discover services in the same namespace
discovery.kubernetes "services" {
  role = "service"
  namespaces {
    names = ["{{ namespace }}"]
  }
}

// =============================================================================
// RELABELING: Filter and Label Oculus Components
// =============================================================================

discovery.relabel "oculus_pods" {
  targets = discovery.kubernetes.pods.targets

  // Keep only pods with oculus labels
  rule {
    source_labels = ["__meta_kubernetes_pod_label_app_kubernetes_io_part_of"]
    regex         = "oculus"
    action        = "keep"
  }

  // Add component label
  rule {
    source_labels = ["__meta_kubernetes_pod_label_app_kubernetes_io_component"]
    target_label  = "component"
  }

  // Add pod name
  rule {
    source_labels = ["__meta_kubernetes_pod_name"]
    target_label  = "pod"
  }

  // Add namespace
  rule {
    source_labels = ["__meta_kubernetes_namespace"]
    target_label  = "namespace"
  }

  // Set metrics path based on component
  rule {
    source_labels = ["__meta_kubernetes_pod_annotation_prometheus_io_path"]
    target_label  = "__metrics_path__"
    regex         = "(.+)"
  }

  // Set metrics port based on component
  rule {
    source_labels = ["__meta_kubernetes_pod_annotation_prometheus_io_port"]
    regex         = "(.+)"
    target_label  = "__address__"
    replacement   = "${1}"
    action        = "replace"
  }
}

// =============================================================================
// METRICS: Prometheus Scraping and Remote Write
// =============================================================================

// Scrape all Oculus components
prometheus.scrape "oculus_components" {
  targets    = discovery.relabel.oculus_pods.output
  forward_to = [prometheus.remote_write.mimir.receiver]

  scrape_interval = "{{ scrape_interval }}"  // Default: 30s
  scrape_timeout  = "10s"
}

// Self-monitoring (Alloy's own metrics)
prometheus.scrape "alloy_self" {
  targets = [
    {"__address__" = "localhost:12345", "job" = "alloy-self-monitoring"},
  ]
  forward_to = [prometheus.remote_write.mimir.receiver]

  scrape_interval = "{{ scrape_interval }}"
}

// Remote write to Mimir through Gateway
prometheus.remote_write "mimir" {
  endpoint {
    url = "http://oculus-gateway.{{ namespace }}.svc.cluster.local:8080/api/v1/push"

    headers = {
      "X-Scope-OrgID" = "{{ tenant }}"  // Default: "default"
    }

    // Retry configuration
    queue_config {
      capacity          = 10000
      max_shards        = 50
      max_samples_per_send = 2000
    }
  }
}

// =============================================================================
// LOGS: Kubernetes Log Collection
// =============================================================================

// Collect logs from Oculus pods
loki.source.kubernetes "pods" {
  targets    = discovery.relabel.oculus_pods.output
  forward_to = [loki.write.loki.receiver]
}

// Write logs to Loki through Gateway
loki.write "loki" {
  endpoint {
    url = "http://oculus-gateway.{{ namespace }}.svc.cluster.local:8080/loki/api/v1/push"

    headers = {
      "X-Scope-OrgID" = "{{ tenant }}"
    }
  }
}
```

### 3. RBAC Design

The self-monitoring agent requires namespace-scoped permissions to discover pods and services.

#### ServiceAccount

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: oculus-self-monitoring
  namespace: {{ namespace }}
  labels:
    app.kubernetes.io/name: self-monitoring
    app.kubernetes.io/component: alloy
    app.kubernetes.io/part-of: oculus
```

#### Role (Namespace-Scoped)

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: oculus-self-monitoring
  namespace: {{ namespace }}
rules:
  # Pod discovery and log collection
  - apiGroups: [""]
    resources:
      - pods
      - pods/log
    verbs: ["get", "list", "watch"]

  # Service discovery
  - apiGroups: [""]
    resources:
      - services
      - endpoints
    verbs: ["get", "list", "watch"]

  # ConfigMap for reload detection
  - apiGroups: [""]
    resources:
      - configmaps
    verbs: ["get", "list", "watch"]
```

#### RoleBinding

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: oculus-self-monitoring
  namespace: {{ namespace }}
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: oculus-self-monitoring
subjects:
  - kind: ServiceAccount
    name: oculus-self-monitoring
    namespace: {{ namespace }}
```

### 4. Target Discovery Strategy

#### Components to Monitor

| Component | Metrics Port | Metrics Path | Log Collection |
|-----------|-------------|--------------|----------------|
| mimir-distributor | 9095 | /metrics | Yes |
| mimir-ingester | 9095 | /metrics | Yes |
| mimir-querier | 9095 | /metrics | Yes |
| mimir-query-frontend | 9095 | /metrics | Yes |
| mimir-compactor | 9095 | /metrics | Yes |
| mimir-store-gateway | 9095 | /metrics | Yes |
| loki-distributor | 9095 | /metrics | Yes |
| loki-ingester | 9095 | /metrics | Yes |
| loki-querier | 9095 | /metrics | Yes |
| loki-query-frontend | 9095 | /metrics | Yes |
| loki-compactor | 9095 | /metrics | Yes |
| tempo-distributor | 9095 | /metrics | Yes |
| tempo-ingester | 9095 | /metrics | Yes |
| tempo-querier | 9095 | /metrics | Yes |
| tempo-compactor | 9095 | /metrics | Yes |
| grafana | 3000 | /metrics | Yes |
| oculus-gateway | 9090 | /metrics | Yes |
| consul | 8500 | /v1/agent/metrics | Yes |
| minio | 9000 | /minio/v2/metrics/cluster | Optional |
| self-monitoring (alloy) | 12345 | /metrics | Yes |

#### Pod Labels for Discovery

All Oculus components should have these labels:

```yaml
labels:
  app.kubernetes.io/name: mimir-distributor
  app.kubernetes.io/component: distributor
  app.kubernetes.io/part-of: oculus
  app.kubernetes.io/managed-by: oculus-operator
annotations:
  prometheus.io/scrape: "true"
  prometheus.io/port: "9095"
  prometheus.io/path: "/metrics"
```

### 5. Data Flow

#### Metrics Flow

```
┌─────────────────┐
│ Oculus Pod      │
│ (e.g., Mimir)   │
│   :9095/metrics │
└────────┬────────┘
         │ scrape
         ↓
┌─────────────────┐
│ Alloy Agent     │
│ prometheus.     │
│ scrape          │
└────────┬────────┘
         │ forward_to
         ↓
┌─────────────────┐
│ prometheus.     │
│ remote_write    │
│ "mimir"         │
└────────┬────────┘
         │ HTTP POST with X-Scope-OrgID
         ↓
┌─────────────────┐
│ oculus-gateway  │
│ :8080           │
│ /api/v1/push    │
└────────┬────────┘
         │ route
         ↓
┌─────────────────┐
│ mimir-          │
│ distributor     │
│ :8080           │
└─────────────────┘
```

#### Logs Flow

```
┌─────────────────┐
│ Oculus Pod      │
│ (stdout/stderr) │
└────────┬────────┘
         │ kubelet
         ↓
┌─────────────────┐
│ /var/log/pods   │
│ (container logs)│
└────────┬────────┘
         │ tail
         ↓
┌─────────────────┐
│ Alloy Agent     │
│ loki.source.    │
│ kubernetes      │
└────────┬────────┘
         │ forward_to
         ↓
┌─────────────────┐
│ loki.write      │
│ "loki"          │
└────────┬────────┘
         │ HTTP POST with X-Scope-OrgID
         ↓
┌─────────────────┐
│ oculus-gateway  │
│ :8080           │
│ /loki/api/v1/   │
│ push            │
└────────┬────────┘
         │ route
         ↓
┌─────────────────┐
│ loki-           │
│ distributor     │
│ :8080           │
└─────────────────┘
```

## Configuration Options

### CRD Specification

```yaml
selfMonitoring:
  # Enable/disable self-monitoring
  enabled: true  # default: true

  # Grafana Alloy version
  version: "1.4.0"  # default: "1.4.0"

  # Number of replicas
  replicas: 1  # default: 1, max: 3

  # Tenant for multi-tenancy
  tenant: "default"  # default: "default"

  # Log level
  logLevel: "info"  # enum: debug, info, warn, error

  # Scrape configuration
  scrapeInterval: "30s"  # default: "30s"

  # Metrics collection
  metrics:
    enabled: true  # default: true

  # Logs collection
  logs:
    enabled: true  # default: true

  # Resource configuration
  resources:
    requests:
      cpu: "100m"
      memory: "256Mi"
    limits:
      cpu: "500m"
      memory: "512Mi"
```

### Default Values

| Option | Default | Description |
|--------|---------|-------------|
| enabled | true | Enable self-monitoring |
| version | 1.4.0 | Alloy image version |
| replicas | 1 | Number of replicas |
| tenant | default | Tenant header value |
| logLevel | info | Logging level |
| scrapeInterval | 30s | Prometheus scrape interval |
| metrics.enabled | true | Enable metrics collection |
| logs.enabled | true | Enable logs collection |

## Observability

### Alloy Self-Metrics

The Alloy agent exposes its own metrics at `:12345/metrics`:

- `alloy_build_info`: Build information
- `prometheus_remote_write_*`: Remote write stats
- `loki_write_*`: Log write stats
- `discovery_kubernetes_*`: Discovery stats
- `alloy_component_*`: Component health

### Health Endpoints

| Endpoint | Purpose |
|----------|---------|
| `/-/healthy` | Liveness check |
| `/-/ready` | Readiness check |
| `/metrics` | Prometheus metrics |

### Debugging

Access Alloy's debug UI (when enabled):

```bash
kubectl port-forward -n oculus svc/oculus-self-monitoring 12345:12345
# Open http://localhost:12345 in browser
```

## Security Considerations

### Namespace Isolation

- RBAC restricted to single namespace (Role, not ClusterRole)
- Kubernetes discovery filtered to own namespace
- No cross-namespace access

### Network Policies

If network policies are enabled, allow:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: oculus-self-monitoring
spec:
  podSelector:
    matchLabels:
      app.kubernetes.io/name: self-monitoring
  policyTypes:
    - Ingress
    - Egress
  ingress:
    # Allow scraping from itself
    - from:
        - podSelector:
            matchLabels:
              app.kubernetes.io/name: self-monitoring
      ports:
        - port: 12345
  egress:
    # Allow scraping Oculus components
    - to:
        - podSelector:
            matchLabels:
              app.kubernetes.io/part-of: oculus
      ports:
        - port: 9095
        - port: 9090
        - port: 3000
        - port: 8500
    # Allow sending to gateway
    - to:
        - podSelector:
            matchLabels:
              app.kubernetes.io/component: gateway
      ports:
        - port: 8080
    # Allow DNS
    - to: []
      ports:
        - port: 53
          protocol: UDP
```

### No Secrets Required

- Uses Kubernetes service account authentication for RBAC
- No additional secrets needed
- Tenant header is plain text (not sensitive)

## Resource Estimation

### Per-Replica Resources

| Metric | Light Usage | Normal Usage | Heavy Usage |
|--------|-------------|--------------|-------------|
| CPU Request | 50m | 100m | 200m |
| CPU Limit | 200m | 500m | 1000m |
| Memory Request | 128Mi | 256Mi | 512Mi |
| Memory Limit | 256Mi | 512Mi | 1Gi |

### Factors Affecting Resources

- **Number of targets**: More pods = more discovery load
- **Scrape interval**: Lower interval = more CPU
- **Cardinality**: More labels = more memory
- **Log volume**: More logs = more memory for buffering

## Failure Modes

### Agent Pod Failure

- **Detection**: Kubernetes liveness probe fails
- **Recovery**: Pod automatically restarted
- **Impact**: Brief gap in metrics/logs collection
- **Mitigation**: Run multiple replicas for HA

### Gateway Unavailable

- **Detection**: Remote write fails
- **Recovery**: Data buffered locally until gateway returns
- **Impact**: Delayed metrics/logs
- **Mitigation**: Queue config with retry

### Backend (Mimir/Loki) Unavailable

- **Detection**: Gateway returns 5xx errors
- **Recovery**: Retry with exponential backoff
- **Impact**: Delayed metrics/logs
- **Mitigation**: Queue configuration handles this

### Configuration Error

- **Detection**: Alloy fails to start
- **Recovery**: Fix CRD, operator regenerates config
- **Impact**: No collection until fixed
- **Mitigation**: Validate config before deployment

## Future Enhancements

1. **Traces Collection**: Add OTLP receiver for distributed tracing
2. **Alerting**: Add Alloy-based alerting rules
3. **Custom Scrape Targets**: Allow user-defined scrape targets
4. **Dashboard Provisioning**: Auto-provision Grafana dashboards
5. **High Availability**: Leader election for log collection

