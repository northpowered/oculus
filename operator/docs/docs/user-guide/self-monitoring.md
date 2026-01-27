# Self-Monitoring with Grafana Alloy

## Overview

Oculus includes built-in self-monitoring capabilities using [Grafana Alloy](https://grafana.com/docs/alloy/latest/), a next-generation telemetry collector. This feature automatically collects metrics and logs from all Oculus components and makes them available through the same observability stack.

### What is Self-Monitoring?

Self-monitoring is the practice of observing the observability platform itself. By monitoring Oculus components (Mimir, Loki, Tempo, Grafana, Gateway), you can:

- **Track platform health:** Monitor resource usage, request rates, error rates
- **Detect issues early:** Identify problems before they impact end users
- **Optimize performance:** Understand bottlenecks and resource consumption
- **Enable operations:** Provide visibility into the platform's behavior

### How It Works

When self-monitoring is enabled, the Oculus operator deploys a Grafana Alloy agent in the same namespace as the Oculus components. This agent:

1. **Discovers** all Oculus components using Kubernetes service discovery
2. **Scrapes** Prometheus metrics from each component
3. **Collects** logs from all Oculus pods
4. **Forwards** both metrics and logs through the Oculus Gateway
5. **Stores** data in Mimir (metrics) and Loki (logs) with a configurable tenant ID

```
┌─────────────────────────────────────────────────────────────┐
│                      Oculus Namespace                        │
│                                                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │  Mimir   │  │   Loki   │  │  Tempo   │  │ Grafana  │   │
│  └─────┬────┘  └─────┬────┘  └─────┬────┘  └──────────┘   │
│        │             │             │                         │
│        └─────────────┴─────────────┘                         │
│                      │                                        │
│               ┌──────▼──────┐                                │
│               │    Alloy    │◄─── Service Discovery          │
│               │    Agent    │                                 │
│               └──────┬──────┘                                │
│                      │                                        │
│               ┌──────▼──────┐                                │
│               │   Gateway   │                                 │
│               └──────┬──────┘                                │
│                      │                                        │
│        ┌─────────────┴─────────────┐                         │
│        │                           │                         │
│  ┌─────▼────┐               ┌─────▼────┐                    │
│  │  Mimir   │               │   Loki   │                    │
│  │ (Storage)│               │(Storage) │                    │
│  └──────────┘               └──────────┘                    │
│                                                              │
│  Tenant: "default" (or custom)                              │
└─────────────────────────────────────────────────────────────┘
```

### Key Features

- **Namespace-scoped:** Only monitors components in the Oculus namespace (no cluster-wide permissions)
- **Tenant isolation:** Self-monitoring data uses a separate tenant ID
- **Configurable:** Control what's collected (metrics, logs, or both)
- **Lightweight:** Minimal resource footprint (100m CPU, 256Mi memory by default)
- **Automatic:** No manual configuration required

## Configuration

### Basic Configuration

Self-monitoring is **enabled by default** with sensible defaults:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: my-platform
spec:
  namespace: oculus
  selfMonitoring:
    enabled: true
```

### Full Configuration Options

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: my-platform
spec:
  namespace: oculus
  selfMonitoring:
    # Enable or disable self-monitoring
    enabled: true
    
    # Grafana Alloy version
    version: "1.4.0"
    
    # Number of Alloy agent replicas (1-3)
    replicas: 1
    
    # Tenant ID for self-monitoring data
    # Use a different tenant than your application data
    tenant: "default"
    
    # Agent log level: debug, info, warn, error
    logLevel: "info"
    
    # How often to scrape metrics
    scrapeInterval: "30s"
    
    # Metrics collection
    metrics:
      enabled: true
    
    # Logs collection
    logs:
      enabled: true
    
    # Resource limits for the Alloy agent
    resources:
      requests:
        cpu: "100m"
        memory: "256Mi"
      limits:
        cpu: "500m"
        memory: "512Mi"
```

### Configuration Reference

| Field | Type | Default | Valid Values | Description |
|-------|------|---------|--------------|-------------|
| `enabled` | boolean | `true` | `true`, `false` | Enable/disable self-monitoring |
| `version` | string | `"1.4.0"` | Any valid Alloy version | Grafana Alloy version to deploy |
| `replicas` | integer | `1` | `1-3` | Number of Alloy agent replicas |
| `tenant` | string | `"default"` | Alphanumeric + hyphens (not at start/end) | Tenant ID for data isolation |
| `logLevel` | string | `"info"` | `debug`, `info`, `warn`, `error` | Agent logging verbosity |
| `scrapeInterval` | string | `"30s"` | Duration (e.g., `15s`, `1m`, `5m`) | Metrics scrape interval |
| `metrics.enabled` | boolean | `true` | `true`, `false` | Enable metrics collection |
| `logs.enabled` | boolean | `true` | `true`, `false` | Enable logs collection |
| `resources` | object | See above | Standard Kubernetes resources | CPU and memory for Alloy agent |

### Validation Rules

- **tenant:** Must be 1-63 characters, contain only lowercase alphanumeric and hyphens, and cannot start or end with a hyphen
- **scrapeInterval:** Must be a valid duration with unit (e.g., `30s`, `1m`, `5m`)
- **replicas:** Must be between 1 and 3
- **logLevel:** Must be one of: `debug`, `info`, `warn`, `error`

## Examples

### Example 1: Basic Setup (Default)

Enable self-monitoring with all defaults:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-basic
spec:
  namespace: oculus
  
  storage:
    s3:
      endpoint: "http://minio:9000"
  
  mimir:
    enabled: true
  
  loki:
    enabled: true
  
  grafana:
    enabled: true
  
  gateway:
    enabled: true
  
  # Self-monitoring uses defaults
  selfMonitoring:
    enabled: true
```

### Example 2: Production Setup

Production configuration with dedicated tenant and custom resources:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-production
spec:
  namespace: oculus-prod
  
  storage:
    s3:
      endpoint: "https://s3.amazonaws.com"
      region: "us-east-1"
  
  mimir:
    enabled: true
    replicas: 3
  
  loki:
    enabled: true
    replicas: 3
  
  tempo:
    enabled: true
  
  grafana:
    enabled: true
  
  gateway:
    enabled: true
    replicas: 2
  
  # Production self-monitoring
  selfMonitoring:
    enabled: true
    tenant: "oculus-internal"
    logLevel: "warn"
    scrapeInterval: "15s"
    replicas: 2
    resources:
      requests:
        cpu: "200m"
        memory: "512Mi"
      limits:
        cpu: "1000m"
        memory: "1Gi"
```

### Example 3: Metrics Only

Collect only metrics, disable log collection:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-metrics-only
spec:
  namespace: oculus
  
  # ... other configuration ...
  
  selfMonitoring:
    enabled: true
    tenant: "platform-metrics"
    metrics:
      enabled: true
    logs:
      enabled: false
```

### Example 4: Logs Only

Collect only logs, disable metrics:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-logs-only
spec:
  namespace: oculus
  
  # ... other configuration ...
  
  selfMonitoring:
    enabled: true
    tenant: "platform-logs"
    metrics:
      enabled: false
    logs:
      enabled: true
```

### Example 5: Debug Mode

Enable debug logging for troubleshooting:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-debug
spec:
  namespace: oculus
  
  # ... other configuration ...
  
  selfMonitoring:
    enabled: true
    logLevel: "debug"
    scrapeInterval: "10s"
```

### Example 6: Disabled

Completely disable self-monitoring:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-no-monitoring
spec:
  namespace: oculus
  
  # ... other configuration ...
  
  selfMonitoring:
    enabled: false
```

## Viewing Data in Grafana

### Accessing Self-Monitoring Data

1. **Open Grafana** - Access your Grafana instance through the Oculus Gateway

2. **Select the Tenant** - Use the tenant dropdown to select your self-monitoring tenant (default: `default`)

3. **Explore Metrics** - Navigate to Explore and select Mimir as the data source

4. **Explore Logs** - Navigate to Explore and select Loki as the data source

### Example Metrics Queries

**Query Mimir request rate:**
```promql
rate(cortex_request_duration_seconds_count{job="oculus-mimir"}[5m])
```

**Query Gateway response codes:**
```promql
sum by (code) (rate(traefik_service_requests_total{job="oculus-gateway"}[5m]))
```

**Query Loki ingestion rate:**
```promql
rate(loki_distributor_bytes_received_total{job="oculus-loki"}[5m])
```

**Query Alloy self-monitoring:**
```promql
# Alloy targets
alloy_prometheus_fanout_targets{job="oculus-self-monitoring"}

# Alloy scrape duration
rate(alloy_prometheus_scrape_targets_gauge{job="oculus-self-monitoring"}[5m])
```

### Example Log Queries

**View Mimir logs:**
```logql
{job="oculus-mimir"}
```

**Filter by log level:**
```logql
{job="oculus-loki"} |= "level=error"
```

**Search for specific errors:**
```logql
{component="distributor"} |~ "error|failed"
```

**Count log volume by component:**
```logql
sum by (component) (count_over_time({app=~"oculus-.+"} [1h]))
```

### Useful Metrics Labels

The self-monitoring agent automatically adds these labels:

- `job`: Component name (e.g., `oculus-mimir`, `oculus-loki`)
- `component`: Component type (e.g., `distributor`, `ingester`)
- `app`: Application name
- `namespace`: Kubernetes namespace
- `pod`: Pod name
- `node`: Node name

### Creating Dashboards

You can create Grafana dashboards to visualize:

1. **Platform Overview:**
   - Request rates per component
   - Error rates
   - Resource usage (CPU, memory)
   - Active targets

2. **Component Health:**
   - Mimir: Ingestion rate, query latency, compaction status
   - Loki: Log ingestion rate, query performance
   - Tempo: Trace ingestion, storage size
   - Gateway: Request volume, response times, backend health

3. **Operational Metrics:**
   - Storage usage
   - Cache hit rates
   - Queue depths
   - Replication lag

## How Self-Monitoring Works

### Discovery and Scraping

The Alloy agent uses Kubernetes service discovery to find all Oculus components:

```river
discovery.kubernetes "pods" {
  role = "pod"
  namespaces {
    names = ["<your-namespace>"]
  }
}
```

It filters pods using the label `app.kubernetes.io/part-of=oculus`:

```river
discovery.relabel "oculus_pods" {
  rule {
    source_labels = ["__meta_kubernetes_pod_label_app_kubernetes_io_part_of"]
    regex         = "oculus"
    action        = "keep"
  }
}
```

### Metrics Collection

Metrics are scraped from components that expose Prometheus-compatible endpoints and have the annotation `prometheus.io/scrape: "true"`:

```river
prometheus.scrape "oculus_components" {
  targets    = discovery.relabel.oculus_pods.output
  forward_to = [prometheus.remote_write.mimir.receiver]
  
  scrape_interval = "30s"  # Configurable
}
```

### Remote Write to Mimir

Metrics are sent to Mimir via the Gateway with the tenant header:

```river
prometheus.remote_write "mimir" {
  endpoint {
    url = "http://oculus-gateway.<namespace>.svc.cluster.local:8080/api/v1/push"
    
    headers = {
      "X-Scope-OrgID" = "<your-tenant>"  # Configurable
    }
  }
}
```

### Log Collection

Logs are collected from all discovered Oculus pods:

```river
loki.source.kubernetes "pods" {
  targets    = discovery.relabel.oculus_pods.output
  forward_to = [loki.write.loki.receiver]
}
```

### Log Forwarding to Loki

Logs are sent to Loki via the Gateway with the tenant header:

```river
loki.write "loki" {
  endpoint {
    url = "http://oculus-gateway.<namespace>.svc.cluster.local:8080/loki/api/v1/push"
    
    headers = {
      "X-Scope-OrgID" = "<your-tenant>"  # Configurable
    }
  }
}
```

## Dependencies

### Required Components

Self-monitoring requires the following components to be enabled:

1. **Gateway:** The Alloy agent sends all data through the Gateway
2. **Mimir:** Required if `metrics.enabled: true` (default)
3. **Loki:** Required if `logs.enabled: true` (default)

If the Gateway is disabled, self-monitoring will not be deployed (even if `enabled: true`).

### RBAC Permissions

The Alloy agent requires namespace-scoped permissions to discover pods and services:

- **ServiceAccount:** `oculus-self-monitoring`
- **Role:** Permissions to `list` and `watch` pods, services, and configmaps
- **RoleBinding:** Binds the Role to the ServiceAccount

These permissions are **namespace-scoped only** - the agent cannot access resources in other namespaces or cluster-wide.

## Troubleshooting

### No Metrics Appearing

**Symptoms:** No metrics visible in Grafana for Oculus components

**Possible Causes:**
1. Gateway is not running
2. Mimir is not enabled
3. Incorrect tenant selected in Grafana
4. Alloy agent is not running

**Debugging Steps:**

```bash
# Check if Alloy is running
kubectl get pods -n <namespace> -l app.kubernetes.io/name=self-monitoring

# Check Alloy logs
kubectl logs -n <namespace> -l app.kubernetes.io/name=self-monitoring

# Check if Gateway is running
kubectl get pods -n <namespace> -l app.kubernetes.io/name=gateway

# Verify Alloy can reach Gateway
kubectl exec -n <namespace> deployment/oculus-self-monitoring -- \
  wget -O- http://oculus-gateway:8080/ready
```

### No Logs Appearing

**Symptoms:** No logs visible in Grafana for Oculus components

**Possible Causes:**
1. Logs collection is disabled
2. Loki is not enabled
3. Incorrect tenant selected in Grafana

**Debugging Steps:**

```bash
# Check selfMonitoring.logs.enabled in your OculusPlatform CR
kubectl get oculusplatform <name> -o yaml | grep -A 5 selfMonitoring

# Check Alloy configuration
kubectl get configmap oculus-self-monitoring-config -n <namespace> -o yaml

# Verify loki.source.kubernetes is present in config
```

### Missing Targets

**Symptoms:** Some components not appearing in discovered targets

**Possible Causes:**
1. Components missing required labels
2. Components missing Prometheus scrape annotation
3. RBAC permissions insufficient

**Debugging Steps:**

```bash
# Check pod labels
kubectl get pods -n <namespace> --show-labels

# Verify prometheus.io/scrape annotation
kubectl get pods -n <namespace> -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.metadata.annotations.prometheus\.io/scrape}{"\n"}{end}'

# Check Alloy service discovery
kubectl logs -n <namespace> deployment/oculus-self-monitoring | grep "discovery"

# Verify RBAC
kubectl auth can-i list pods --as=system:serviceaccount:<namespace>:oculus-self-monitoring -n <namespace>
```

### High Resource Usage

**Symptoms:** Alloy agent consuming excessive CPU or memory

**Possible Causes:**
1. Too frequent scraping
2. High cardinality metrics
3. Excessive log volume

**Solutions:**

```yaml
# Increase scrape interval
selfMonitoring:
  scrapeInterval: "60s"  # Default: 30s

# Increase resource limits
selfMonitoring:
  resources:
    limits:
      cpu: "1000m"
      memory: "1Gi"

# Disable logs collection if not needed
selfMonitoring:
  logs:
    enabled: false
```

### Alloy Agent Not Starting

**Symptoms:** Alloy pod in CrashLoopBackOff or Error state

**Possible Causes:**
1. Invalid configuration
2. Gateway not reachable
3. Resource constraints

**Debugging Steps:**

```bash
# Check pod status
kubectl get pods -n <namespace> -l app.kubernetes.io/name=self-monitoring

# View pod events
kubectl describe pod -n <namespace> <alloy-pod-name>

# Check logs
kubectl logs -n <namespace> <alloy-pod-name>

# Verify configuration syntax
kubectl get configmap oculus-self-monitoring-config -n <namespace> -o yaml
```

### Tenant Isolation Issues

**Symptoms:** Self-monitoring data mixed with application data

**Solution:**

Always use a dedicated tenant for self-monitoring:

```yaml
selfMonitoring:
  tenant: "oculus-internal"  # Not "default" if your apps use "default"
```

Then in Grafana, select the correct tenant from the dropdown.

### Gateway Dependency

**Symptoms:** Self-monitoring resources not created despite `enabled: true`

**Cause:** Gateway is required but not enabled

**Solution:**

```yaml
gateway:
  enabled: true  # Required for self-monitoring

selfMonitoring:
  enabled: true
```

## Best Practices

### 1. Use a Dedicated Tenant

Always use a separate tenant ID for self-monitoring to isolate platform metrics from application metrics:

```yaml
selfMonitoring:
  tenant: "platform"  # or "oculus-internal", etc.
```

### 2. Adjust Scrape Interval Based on Scale

For large deployments, increase the scrape interval to reduce load:

```yaml
selfMonitoring:
  scrapeInterval: "60s"  # Instead of default 30s
```

### 3. Set Appropriate Resource Limits

For production, allocate sufficient resources:

```yaml
selfMonitoring:
  resources:
    requests:
      cpu: "200m"
      memory: "512Mi"
    limits:
      cpu: "1000m"
      memory: "1Gi"
```

### 4. Use Info or Warn Log Level in Production

Reduce log verbosity in production:

```yaml
selfMonitoring:
  logLevel: "warn"  # or "info"
```

### 5. Enable High Availability for Critical Environments

For production environments, run multiple replicas:

```yaml
selfMonitoring:
  replicas: 2  # or 3 for maximum HA
```

### 6. Create Alerts

Set up alerts for platform health:
- High error rates in any component
- Components not reporting metrics
- High resource usage
- Storage approaching limits

### 7. Disable Unnecessary Collection

If you only need metrics or only logs:

```yaml
# Metrics only
selfMonitoring:
  metrics:
    enabled: true
  logs:
    enabled: false
```

## RBAC Permissions

The self-monitoring agent requires the following Kubernetes permissions to discover and monitor resources:

| Resource | API Group | Verbs | Purpose |
|----------|-----------|-------|---------|
| pods, pods/log | "" (core) | get, list, watch | Log collection and pod metrics |
| services, endpoints | "" (core) | get, list, watch | Service discovery for metrics scraping |
| configmaps | "" (core) | get, list, watch | Dynamic configuration access |
| nodes, nodes/proxy | "" (core) | get, list, watch | Node-level metrics and discovery |
| ingresses | networking.k8s.io | get, list, watch | Ingress autodiscovery and monitoring |
| /metrics | non-resource | get | Kubernetes API metrics endpoint |

### Permission Details

**Pods and Pod Logs:**
- Discover pods running Oculus components
- Access pod logs for log collection via `loki.source.kubernetes`
- Scrape metrics from pod endpoints

**Services and Endpoints:**
- Service discovery for metrics targets
- Endpoint resolution for load balancing

**ConfigMaps:**
- Access dynamic configuration
- Future: Config reloading without restart

**Nodes and Node Proxy:**
- List all nodes in the cluster (for node discovery)
- Access node metadata (hostname, architecture, OS)
- Limited proxy access (namespace context only)
- Enable node-level monitoring

**Ingresses:**
- Discover ingresses in the namespace
- Monitor ingress health and configuration
- Extract ingress metadata (host, path, class)

**Non-Resource URLs:**
- Access Kubernetes API `/metrics` endpoint
- Collect API server metrics

### Node Metrics

Node discovery is automatically enabled and allows monitoring node-level metrics:

```hcl
// Alloy River configuration (auto-generated)
discovery.kubernetes "nodes" {
  role = "node"
}

discovery.relabel "nodes" {
  targets = discovery.kubernetes.nodes.targets
  
  rule {
    source_labels = ["__meta_kubernetes_node_name"]
    target_label  = "node"
  }
  
  rule {
    source_labels = ["__meta_kubernetes_node_label_kubernetes_io_hostname"]
    target_label  = "hostname"
  }
}
```

**Querying Node Metrics:**

```promql
# Nodes discovered by Alloy
up{job="kubernetes-nodes"}

# Node information with labels
node_info{node="worker-1", hostname="worker-1", arch="amd64", os="linux"}
```

### Ingress Discovery

Ingresses in the namespace are automatically discovered:

```hcl
// Alloy River configuration (auto-generated)
discovery.kubernetes "ingresses" {
  role = "ingress"
  namespaces {
    names = ["oculus-prod"]
  }
}

discovery.relabel "ingresses" {
  targets = discovery.kubernetes.ingresses.targets
  
  rule {
    source_labels = ["__meta_kubernetes_ingress_name"]
    target_label  = "ingress"
  }
  
  rule {
    source_labels = ["__meta_kubernetes_ingress_host"]
    target_label  = "host"
  }
}
```

**Querying Ingress Metrics:**

```promql
# Ingresses by class
count by (ingress_class) (up{job="kubernetes-ingresses"})

# Specific ingress
up{job="kubernetes-ingresses", ingress="grafana-ingress", host="grafana.example.com"}
```

## Security Considerations

### Namespace-Scoped RBAC

The Alloy agent uses a namespace-scoped **Role** (not ClusterRole) to ensure it can only access resources in the Oculus namespace:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role  # Not ClusterRole
metadata:
  name: oculus-self-monitoring
  namespace: <your-namespace>
rules:
  # Core resources
  - apiGroups: [""]
    resources: ["pods", "pods/log"]
    verbs: ["get", "list", "watch"]
  - apiGroups: [""]
    resources: ["services", "endpoints"]
    verbs: ["get", "list", "watch"]
  - apiGroups: [""]
    resources: ["configmaps"]
    verbs: ["get", "list", "watch"]
  # Node monitoring
  - apiGroups: [""]
    resources: ["nodes", "nodes/proxy"]
    verbs: ["get", "list", "watch"]
  # Ingress discovery
  - apiGroups: ["networking.k8s.io"]
    resources: ["ingresses"]
    verbs: ["get", "list", "watch"]
  # Non-resource URLs
  - apiGroups: []
    resources: []
    nonResourceURLs: ["/metrics"]
    verbs: ["get"]
```

**Security Benefits:**
- ✅ Isolated per tenant/namespace
- ✅ Cannot access resources in other namespaces
- ✅ Reduced security blast radius
- ✅ Principle of least privilege
- ✅ All permissions are read-only

**Limitations:**
- ❌ Cannot access resources across namespaces
- ❌ Node/proxy access limited to namespace context
- ⚠️ Sufficient for monitoring Oculus components within namespace

### Pod Security Context

The Alloy agent runs with a hardened security context:

```yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 65534  # nobody user
  fsGroup: 65534
  
containerSecurityContext:
  readOnlyRootFilesystem: true
  allowPrivilegeEscalation: false
  capabilities:
    drop: ["ALL"]
```

### No Secrets Required

The self-monitoring agent does not require any secrets or credentials. It accesses:
- Kubernetes API via ServiceAccount token (automatically mounted)
- Gateway via in-cluster service name (no authentication)

### Data Isolation

Self-monitoring data is isolated by tenant ID, ensuring platform metrics don't interfere with application metrics.

## Performance Impact

### Resource Usage

Typical resource consumption:

- **CPU:** 50-100m (idle), up to 200m (scraping 20+ components)
- **Memory:** 128-256Mi (typical), up to 512Mi (high cardinality)
- **Network:** ~10KB/s per component scraped
- **Storage:** Metrics ~50MB/day, Logs vary by verbosity

### Recommendations

- Start with defaults and monitor actual usage
- Scale resources based on number of components
- Use longer scrape intervals for large deployments
- Consider disabling logs collection if not needed

## Migration and Upgrades

### Enabling on Existing Cluster

Self-monitoring can be enabled on an existing Oculus deployment:

```yaml
# Before
spec:
  namespace: oculus
  # No selfMonitoring section

# After
spec:
  namespace: oculus
  selfMonitoring:
    enabled: true
```

The operator will deploy the Alloy agent and begin collecting data immediately.

### Disabling Self-Monitoring

To disable self-monitoring:

```yaml
spec:
  selfMonitoring:
    enabled: false
```

The operator will remove all self-monitoring resources (ServiceAccount, Role, RoleBinding, ConfigMap, Deployment, Service).

### Version Upgrades

To upgrade the Alloy version:

```yaml
selfMonitoring:
  version: "1.5.0"  # New version
```

The operator will perform a rolling update of the Alloy deployment.

## Reference

### Generated Resources

When self-monitoring is enabled, the operator creates:

1. **ServiceAccount:** `oculus-self-monitoring`
2. **Role:** `oculus-self-monitoring` (namespace-scoped)
3. **RoleBinding:** `oculus-self-monitoring`
4. **ConfigMap:** `oculus-self-monitoring-config` (contains River configuration)
5. **Deployment:** `oculus-self-monitoring` (Alloy agent)
6. **Service:** `oculus-self-monitoring` (exposes Alloy UI and API)

### Service Ports

The Alloy service exposes:

- **12345:** Alloy HTTP API and UI
- **12345:** Health endpoints (`/-/healthy`, `/-/ready`)

### Alloy River Configuration

The generated River configuration includes:

- Kubernetes pod and service discovery
- Relabeling rules to filter Oculus components
- Prometheus scraping with remote write to Mimir
- Loki log collection with forwarding to Loki
- Self-scraping of Alloy's own metrics

### Labels

All self-monitoring resources have these labels:

```yaml
labels:
  app.kubernetes.io/name: self-monitoring
  app.kubernetes.io/component: alloy
  app.kubernetes.io/part-of: oculus
  app.kubernetes.io/managed-by: oculus-operator
```

## Further Reading

- [Grafana Alloy Documentation](https://grafana.com/docs/alloy/latest/)
- [Prometheus Remote Write](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#remote_write)
- [Loki HTTP API](https://grafana.com/docs/loki/latest/api/)
- [Kubernetes Service Discovery](https://grafana.com/docs/alloy/latest/reference/components/discovery.kubernetes/)

---

**Last Updated:** December 1, 2025  
**Oculus Version:** Prototype

