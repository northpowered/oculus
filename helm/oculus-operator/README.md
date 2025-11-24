# Oculus Operator Helm Chart

A Helm chart for deploying the Oculus Kubernetes Operator.

## Overview

This Helm chart deploys the Oculus operator, which manages `OculusPlatform` and `Tenant` custom resources in your Kubernetes cluster.

## Prerequisites

- Kubernetes 1.24+
- Helm 3.0+
- (Optional) cert-manager 1.0+ for automatic webhook certificate management

## Installation

### Add Helm Repository

```bash
# If you have a Helm repository
helm repo add oculus https://your-helm-repo.example.com
helm repo update
```

### Install from Local Chart

```bash
# From the helm directory
helm install oculus-operator ./oculus-operator --namespace oculus-operator --create-namespace
```

### Install with Custom Values

```bash
helm install oculus-operator ./oculus-operator \
  --namespace oculus-operator \
  --create-namespace \
  --values custom-values.yaml
```

## Configuration

### Basic Values

| Parameter | Description | Default |
|-----------|-------------|---------|
| `replicaCount` | Number of operator replicas | `1` |
| `image.repository` | Operator image repository | `oculus-operator` |
| `image.tag` | Operator image tag | `latest` |
| `image.pullPolicy` | Image pull policy | `IfNotPresent` |
| `nameOverride` | Override chart name | `""` |
| `fullnameOverride` | Override full name | `""` |

### Service Account

| Parameter | Description | Default |
|-----------|-------------|---------|
| `serviceAccount.create` | Create service account | `true` |
| `serviceAccount.name` | Service account name | `""` |
| `serviceAccount.annotations` | Service account annotations | `{}` |

### RBAC

| Parameter | Description | Default |
|-----------|-------------|---------|
| `rbac.create` | Create RBAC resources | `true` |

### Webhook Configuration

| Parameter | Description | Default |
|-----------|-------------|---------|
| `webhook.enabled` | Enable webhook validation | `true` |
| `webhook.port` | Webhook service port | `443` |
| `webhook.certManager.enabled` | Use cert-manager for certificates | `true` |
| `webhook.certManager.issuerName` | Cert-manager issuer name | `oculus-operator-selfsigned` |

### Resources

| Parameter | Description | Default |
|-----------|-------------|---------|
| `resources.limits.cpu` | CPU limit | `500m` |
| `resources.limits.memory` | Memory limit | `512Mi` |
| `resources.requests.cpu` | CPU request | `100m` |
| `resources.requests.memory` | Memory request | `128Mi` |

### Node Selection

| Parameter | Description | Default |
|-----------|-------------|---------|
| `nodeSelector` | Node selector | `{}` |
| `tolerations` | Tolerations | `[]` |
| `affinity` | Affinity rules | `{}` |

## OculusPlatform CRD Configuration

The operator manages `OculusPlatform` resources. Here are the key configuration options:

### Storage Configuration

All components require S3-compatible storage:

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-platform
spec:
  storage:
    s3:
      endpoint: "s3.amazonaws.com"
      bucketName: "oculus-data"
      accessKeyId: "your-access-key"
      secretAccessKey: "your-secret-key"
      region: "us-east-1"
```

### Component Configuration

#### Mimir (Metrics)

```yaml
spec:
  mimir:
    enabled: true
    replicas: 3
    version: "2.15.0"
    resources:
      requests:
        cpu: "500m"
        memory: "1Gi"
      limits:
        cpu: "2000m"
        memory: "4Gi"
```

#### Loki (Logs)

```yaml
spec:
  loki:
    enabled: true
    replicas: 3
    version: "2.9.0"
```

#### Tempo (Traces)

```yaml
spec:
  tempo:
    enabled: true
    replicas: 3
    version: "2.3.0"
```

#### Grafana (Visualization)

```yaml
spec:
  grafana:
    enabled: true
    replicas: 2
    version: "10.2.0"
```

### Ingress Configuration

The operator supports creating Kubernetes Ingress resources for external access.

#### Gateway Ingress

Expose the Gateway for external agent connections:

```yaml
spec:
  gateway:
    enabled: true
    ingress:
      enabled: true
      host: gateway.oculus.example.com
      className: nginx
      tls:
        enabled: true
        secretName: gateway-tls
      annotations:
        nginx.ingress.kubernetes.io/proxy-body-size: "100m"
        cert-manager.io/cluster-issuer: "letsencrypt-prod"
      labels:
        environment: production
```

#### Grafana Ingress

Expose Grafana UI for browser access:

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
        secretName: grafana-tls
      annotations:
        cert-manager.io/cluster-issuer: "letsencrypt-prod"
```

#### Grafana Subpath Deployment

Deploy Grafana under a URL subpath:

```yaml
spec:
  grafana:
    ingress:
      enabled: true
      host: oculus.example.com
      pathPrefix: /grafana           # Serve at /grafana/*
      className: nginx
      tls:
        enabled: true
        secretName: oculus-tls
```

When using `pathPrefix`, the operator automatically:
- Configures Grafana's `root_url` and `serve_from_sub_path`
- Adds NGINX rewrite annotations (for NGINX ingress controller)
- Sets up proper path routing

#### Ingress Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `ingress.enabled` | bool | `false` | Enable ingress resource creation |
| `ingress.host` | string | - | Hostname (required if enabled) |
| `ingress.className` | string | `"nginx"` | Ingress class name |
| `ingress.pathPrefix` | string | `""` | Optional path prefix (e.g., `/grafana`) |
| `ingress.pathType` | string | `"Prefix"` | Path type (`Prefix`, `Exact`, `ImplementationSpecific`) |
| `ingress.tls.enabled` | bool | `true` | Enable TLS |
| `ingress.tls.secretName` | string | - | TLS secret name |
| `ingress.annotations` | object | `{}` | Custom annotations |
| `ingress.labels` | object | `{}` | Custom labels |

## Examples

### Minimal Deployment

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-minimal
spec:
  storage:
    s3:
      endpoint: "s3.amazonaws.com"
      bucketName: "oculus-data"
```

### Production Deployment with Ingress

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-production
spec:
  namespace: oculus
  
  storage:
    s3:
      endpoint: "s3.amazonaws.com"
      bucketName: "oculus-production"
      region: "us-west-2"
  
  gateway:
    enabled: true
    replicas: 3
    ingress:
      enabled: true
      host: gateway.oculus.example.com
      className: nginx
      tls:
        enabled: true
        secretName: gateway-tls
      annotations:
        cert-manager.io/cluster-issuer: "letsencrypt-prod"
        nginx.ingress.kubernetes.io/proxy-body-size: "100m"
  
  mimir:
    enabled: true
    replicas: 3
    resources:
      requests:
        cpu: "1000m"
        memory: "2Gi"
  
  loki:
    enabled: true
    replicas: 3
  
  tempo:
    enabled: true
    replicas: 3
  
  grafana:
    enabled: true
    replicas: 2
    ingress:
      enabled: true
      host: grafana.oculus.example.com
      className: nginx
      tls:
        enabled: true
        secretName: grafana-tls
      annotations:
        cert-manager.io/cluster-issuer: "letsencrypt-prod"
```

### Shared Hostname with Path Prefixes

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-shared-host
spec:
  storage:
    s3:
      endpoint: "http://minio.oculus.svc:9000"
      bucketName: "oculus"
  
  gateway:
    enabled: true
    ingress:
      enabled: true
      host: oculus.example.com
      pathPrefix: /api
      className: nginx
      tls:
        enabled: true
        secretName: oculus-tls
  
  grafana:
    enabled: true
    ingress:
      enabled: true
      host: oculus.example.com
      pathPrefix: /grafana
      className: nginx
      tls:
        enabled: true
        secretName: oculus-tls
```

## Upgrading

### Upgrade the Chart

```bash
helm upgrade oculus-operator ./oculus-operator \
  --namespace oculus-operator \
  --values custom-values.yaml
```

### Upgrade CRDs

CRDs are not automatically upgraded by Helm. Upgrade them manually:

```bash
kubectl apply -f templates/crd.yaml
```

## Uninstalling

```bash
# Uninstall the chart
helm uninstall oculus-operator --namespace oculus-operator

# Delete CRDs (optional, will delete all OculusPlatform and Tenant resources)
kubectl delete crd oculusplatforms.oculus.io
kubectl delete crd tenants.oculus.io
```

## Troubleshooting

### Operator Not Starting

Check operator logs:
```bash
kubectl logs -n oculus-operator deployment/oculus-operator
```

Check RBAC permissions:
```bash
kubectl describe clusterrole oculus-operator
kubectl describe clusterrolebinding oculus-operator
```

### Webhook Validation Errors

Check webhook configuration:
```bash
kubectl get validatingwebhookconfiguration | grep oculus
kubectl describe validatingwebhookconfiguration oculus-platform-validator.oculus.io
```

Check webhook service:
```bash
kubectl get svc -n oculus-operator oculus-operator-webhook
```

Check webhook certificates:
```bash
kubectl get secret -n oculus-operator oculus-operator-webhook-certs
```

### CRD Not Found

Ensure CRDs are installed:
```bash
kubectl get crd oculusplatforms.oculus.io
kubectl get crd tenants.oculus.io
```

## Documentation

For more detailed documentation, see:
- [Operator README](../../operator/README.md)
- [Ingress Configuration Guide](../../operator/docs/INGRESS_CONFIGURATION.md)
- [Ingress Troubleshooting](../../operator/docs/INGRESS_TROUBLESHOOTING.md)
- [Deployment Plan](../../operator/DEPLOYMENT_PLAN.md)
- [Operator Flows](../../operator/OPERATOR_FLOWS.md)

## Support

For issues and questions:
- GitHub Issues: [Create an issue](https://github.com/your-org/oculus/issues)
- Documentation: See links above

## License

Apache License 2.0

