# Load Generator for Oculus Platform Testing

A realistic microservice simulator that generates metrics, logs, and traces for testing the Oculus observability platform. The load generator simulates a typical e-commerce backend with user, order, and product management endpoints.

## Overview

This load generator consists of two main components:

1. **Load Generator Application**: A FastAPI-based microservice that exposes HTTP endpoints and generates telemetry data
2. **Grafana Alloy Agent**: Collects metrics, logs, and traces from the load generator and forwards them to the Oculus cluster via the unified gateway API

## Architecture

```
┌─────────────────────┐
│  Load Generator     │
│  - FastAPI App      │
│  - Metrics (:9090)  │
│  - Logs (stdout)    │
│  - Traces (OTLP)    │
└──────────┬──────────┘
           │
           ↓
    ┌──────────────┐
    │ Grafana Alloy│
    │   Agent      │
    └──────┬───────┘
           │
           ↓
┌──────────────────────┐
│  Oculus Gateway      │
│  (oculus-01 ns)      │
└──────────┬───────────┘
           │
     ┌─────┴─────┬────────┐
     ↓           ↓        ↓
  ┌──────┐  ┌──────┐  ┌──────┐
  │Mimir │  │ Loki │  │Tempo │
  └──────┘  └──────┘  └──────┘
```

## Features

### Load Generator Application

- **FastAPI-based REST API** with realistic endpoints:
  - `GET/POST /api/users` - User management
  - `GET/POST /api/orders` - Order processing with payment simulation
  - `GET /api/products` - Product catalog with caching
  - `GET /health` - Health check
  - `GET /metrics` - Prometheus metrics

- **Automatic Workload Generation**: Background process that generates realistic traffic patterns

- **Comprehensive Metrics**:
  - `http_requests_total` - HTTP request counter by method, endpoint, and status
  - `http_request_duration_seconds` - Request latency histogram
  - `db_query_duration_seconds` - Simulated database query latencies
  - `active_connections` - Current active connections gauge
  - `business_metrics_orders_total` - Business metric for order tracking

- **Structured JSON Logs** with trace context correlation

- **Distributed Traces** using OpenTelemetry:
  - HTTP request spans
  - Database operation spans
  - Payment processing spans
  - Full trace context propagation

### Grafana Alloy Agent

- **Metrics Collection**: Prometheus scraping from pods with `prometheus.io/scrape` annotation
- **Logs Collection**: Kubernetes pod logs from the target namespace
- **Traces Collection**: OTLP receiver (gRPC and HTTP)
- **Unified Gateway Integration**: Sends all telemetry to Oculus gateway with proper tenant headers

## Prerequisites

- Kubernetes cluster (v1.20+)
- Oculus platform deployed in `oculus-01` namespace
- `kubectl` CLI tool installed
- `helm` v3+ installed
- Docker (for building custom images)

## Quick Start

### 1. Create Namespace

```bash
kubectl create namespace loadgen-test
```

### 2. Build and Push Docker Image (Optional)

If you want to use your own registry:

```bash
# Build the image
cd examples/loadgenerator
docker build -t your-registry.com/loadgenerator:latest .

# Push to registry
docker push your-registry.com/loadgenerator:latest
```

Or use a local registry for testing:

```bash
# Using kind with local registry
docker build -t localhost:5000/loadgenerator:latest .
docker push localhost:5000/loadgenerator:latest
```

### 3. Deploy Load Generator

```bash
# Deploy using default values
helm install loadgen ./helm/loadgenerator -n loadgen-test

# Or deploy with custom image
helm install loadgen ./helm/loadgenerator \
  --set image.repository=your-registry.com/loadgenerator \
  --set image.tag=latest \
  -n loadgen-test
```

### 4. Deploy Grafana Alloy Agent

```bash
# Deploy with default configuration (connects to oculus-01 namespace)
helm install alloy ./helm/alloy-agent -n loadgen-test

# Or customize the gateway URL and tenant
helm install alloy ./helm/alloy-agent \
  --set config.gateway.url=http://oculus-gateway.oculus-01.svc.cluster.local \
  --set config.gateway.tenant=default \
  -n loadgen-test
```

### 5. Verify Deployment

```bash
# Check pods are running
kubectl get pods -n loadgen-test

# Check load generator logs
kubectl logs -n loadgen-test -l app.kubernetes.io/name=loadgenerator -f

# Check Alloy agent logs
kubectl logs -n loadgen-test -l app.kubernetes.io/name=alloy-agent -f
```

## Configuration

### Load Generator Configuration

Edit `helm/loadgenerator/values.yaml`:

```yaml
# Image configuration
image:
  repository: loadgenerator
  tag: latest

# Number of replicas
replicaCount: 1

# Environment variables
env:
  serviceName: loadgenerator
  logLevel: info  # debug, info, warning, error
  otlpEndpoint: alloy:4317  # Alloy service for traces
  workloadEnabled: "true"  # Enable background workload
  workloadInterval: "5"  # Seconds between workload batches

# Resource limits
resources:
  requests:
    cpu: 100m
    memory: 128Mi
  limits:
    cpu: 500m
    memory: 512Mi
```

### Alloy Agent Configuration

Edit `helm/alloy-agent/values.yaml`:

```yaml
# Alloy image
image:
  repository: grafana/alloy
  tag: v1.0.0

# Gateway configuration
config:
  gateway:
    url: http://oculus-gateway.oculus-01.svc.cluster.local
    tenant: default
  
  # Enable/disable telemetry types
  metrics:
    enabled: true
  logs:
    enabled: true
  traces:
    enabled: true

# Resource limits
resources:
  requests:
    cpu: 100m
    memory: 128Mi
  limits:
    cpu: 500m
    memory: 512Mi
```

## Verification

### 1. Access Load Generator

```bash
# Port-forward to access the application
kubectl port-forward -n loadgen-test svc/loadgen-loadgenerator 8000:8000

# Test endpoints
curl http://localhost:8000/
curl http://localhost:8000/health
curl http://localhost:8000/api/products

# Check metrics
curl http://localhost:8000/metrics
```

### 2. Access Alloy UI

```bash
# Port-forward to Alloy UI
kubectl port-forward -n loadgen-test svc/alloy-alloy-agent 12345:12345

# Open in browser
open http://localhost:12345
```

### 3. Verify Metrics in Grafana

Access your Grafana instance (in Oculus cluster) and run queries:

```promql
# Check if metrics are arriving
up{namespace="loadgen-test"}

# HTTP request rate
rate(http_requests_total{namespace="loadgen-test"}[5m])

# Request latency (P95)
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{namespace="loadgen-test"}[5m]))

# Order metrics
rate(business_metrics_orders_total{namespace="loadgen-test"}[5m])
```

### 4. Verify Logs in Loki

In Grafana, navigate to Explore and use Loki datasource:

```logql
# All logs from load generator
{namespace="loadgen-test", app="loadgenerator"}

# Error logs only
{namespace="loadgen-test", app="loadgenerator"} |= "error"

# Logs with trace context
{namespace="loadgen-test", app="loadgenerator"} | json | trace_id != ""
```

### 5. Verify Traces in Tempo

In Grafana, navigate to Explore and use Tempo datasource:

- Search for traces by service name: `loadgenerator`
- Filter by operation: `create_order`, `list_users`, etc.
- Verify trace spans show HTTP requests and DB operations
- Check that traces are correlated with logs

## Troubleshooting

### Load Generator Not Starting

```bash
# Check pod status
kubectl describe pod -n loadgen-test -l app.kubernetes.io/name=loadgenerator

# Check logs
kubectl logs -n loadgen-test -l app.kubernetes.io/name=loadgenerator

# Common issues:
# - Image pull errors: Check image repository and credentials
# - Crash loops: Check resource limits and application logs
```

### Alloy Agent Not Collecting Data

```bash
# Check Alloy pod status
kubectl describe pod -n loadgen-test -l app.kubernetes.io/name=alloy-agent

# Check Alloy logs
kubectl logs -n loadgen-test -l app.kubernetes.io/name=alloy-agent

# Verify RBAC permissions
kubectl auth can-i list pods --as=system:serviceaccount:loadgen-test:alloy-alloy-agent -n loadgen-test

# Common issues:
# - RBAC permissions missing: Check ClusterRole and ClusterRoleBinding
# - Gateway unreachable: Verify network connectivity to oculus-01 namespace
# - Wrong tenant header: Check X-Scope-OrgID configuration
```

### No Metrics in Mimir

```bash
# Check if Alloy is scraping targets
kubectl port-forward -n loadgen-test svc/alloy-alloy-agent 12345:12345
# Open http://localhost:12345 and check "Targets" page

# Verify load generator metrics endpoint
kubectl port-forward -n loadgen-test svc/loadgen-loadgenerator 9090:8000
curl http://localhost:9090/metrics

# Check Alloy remote write
kubectl logs -n loadgen-test -l app.kubernetes.io/name=alloy-agent | grep "remote_write"

# Verify gateway is reachable
kubectl exec -n loadgen-test deployment/alloy-alloy-agent -- \
  wget -O- http://oculus-gateway.oculus-01.svc.cluster.local/health
```

### No Logs in Loki

```bash
# Check Alloy is collecting logs
kubectl logs -n loadgen-test -l app.kubernetes.io/name=alloy-agent | grep "loki"

# Verify load generator is producing logs
kubectl logs -n loadgen-test -l app.kubernetes.io/name=loadgenerator | head -20

# Check Loki push endpoint
kubectl exec -n loadgen-test deployment/alloy-alloy-agent -- \
  wget -O- http://oculus-gateway.oculus-01.svc.cluster.local/loki/ready
```

### No Traces in Tempo

```bash
# Verify OTLP endpoint is accessible
kubectl get svc -n loadgen-test alloy-alloy-agent
kubectl describe svc -n loadgen-test alloy-alloy-agent

# Check if load generator can reach Alloy
kubectl exec -n loadgen-test deployment/loadgen-loadgenerator -- \
  nc -zv alloy-alloy-agent 4317

# Check Alloy OTLP receiver
kubectl logs -n loadgen-test -l app.kubernetes.io/name=alloy-agent | grep "otlp"

# Verify Tempo endpoint
kubectl exec -n loadgen-test deployment/alloy-alloy-agent -- \
  nc -zv oculus-gateway.oculus-01.svc.cluster.local 4317
```

## Advanced Usage

### Scaling Load Generator

```bash
# Scale to multiple replicas
helm upgrade loadgen ./helm/loadgenerator \
  --set replicaCount=3 \
  -n loadgen-test
```

### Custom Workload Pattern

Modify environment variables to control workload:

```bash
helm upgrade loadgen ./helm/loadgenerator \
  --set env.workloadInterval="10" \
  --set env.logLevel="debug" \
  -n loadgen-test
```

### Different Tenant

Deploy to a different tenant:

```bash
helm upgrade alloy ./helm/alloy-agent \
  --set config.gateway.tenant=my-tenant \
  -n loadgen-test
```

### Disable Specific Telemetry

```bash
# Disable logs collection
helm upgrade alloy ./helm/alloy-agent \
  --set config.logs.enabled=false \
  -n loadgen-test
```

## Cleanup

```bash
# Uninstall Helm releases
helm uninstall loadgen -n loadgen-test
helm uninstall alloy -n loadgen-test

# Delete namespace
kubectl delete namespace loadgen-test
```

## Development

### Running Locally

```bash
# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
cd app
uv pip install -r pyproject.toml

# Run the application
python main.py

# Access at http://localhost:8000
```

### Building Custom Images

```bash
# Build with specific tag
docker build -t loadgenerator:v1.0.0 .

# Build for multiple architectures
docker buildx build --platform linux/amd64,linux/arm64 \
  -t loadgenerator:v1.0.0 .
```

## References

- [Oculus Gateway Documentation](../../aimd/operator/GATEWAY.md)
- [Grafana Alloy Documentation](https://grafana.com/docs/alloy/)
- [OpenTelemetry Python](https://opentelemetry.io/docs/instrumentation/python/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)

## License

Same as the Oculus project.
