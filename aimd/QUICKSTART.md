# Quick Start Guide

Get Oculus up and running in 5 minutes!

## Prerequisites Checklist

- [ ] Kubernetes cluster (v1.24+)
- [ ] kubectl configured
- [ ] S3-compatible object storage credentials OR use MinIO for local testing

## Quick Deployment

### Option 1: Microservices Mode with Consul (Recommended for Production)

For best scalability and performance:

```bash
# Deploy in microservices mode with Consul
./scripts/deploy-microservices.sh
```

This automatically:
- Deploys Consul for service discovery
- Deploys all components as microservices
- Configures Consul integration
- Provides independent scaling

**Access Consul UI**:
```bash
kubectl port-forward -n oculus svc/consul-ui 8500:8500
# Open http://localhost:8500
```

### Option 2: With MinIO (Easiest for Local Testing)

```bash
# Deploy everything with MinIO
./scripts/deploy-with-minio.sh
```

This automatically:
- Deploys MinIO as local S3 storage
- Creates required buckets
- Configures all components
- Deploys the full stack

**Access MinIO Console**:
```bash
kubectl port-forward -n minio svc/minio 9001:9001
# Open http://localhost:9001 (minioadmin/minioadmin)
```

### Option 3: With External S3

### 1. Configure Secrets

Update the S3 credentials in these files:
- `k8s/mimir/secret.yaml`
- `k8s/loki/secret.yaml`
- `k8s/tempo/secret.yaml`

**Important**: These files contain sensitive data. Consider using a secrets management tool in production.

### 2. Update S3 Endpoints

Edit ConfigMaps to set your S3 endpoint:
- `k8s/mimir/configmap.yaml` - Set `endpoint` and `s3forcepathstyle`
- `k8s/loki/configmap.yaml` - Set `endpoint` and `s3forcepathstyle`
- `k8s/tempo/configmap.yaml` - Set `endpoint`

### 3. Deploy

```bash
# Use the deployment script
./scripts/deploy.sh
```

### 4. Access Grafana

```bash
kubectl port-forward -n oculus svc/grafana 3000:3000
```

Open http://localhost:3000
- Username: `admin`
- Password: `admin` (change on first login!)

## Verify Deployment

```bash
# Check all pods are running
kubectl get pods -n oculus

# Or use the status script
./scripts/check-status.sh
```

## Next Steps

1. **Change Grafana admin password** (first login)
2. **Configure data sources** (should be auto-configured)
3. **Deploy Grafana Alloy agents** on remote clusters (see `agents/README.md`)
4. **Set up dashboards** and alerts
5. **Configure retention policies** based on your needs

## Common Commands

```bash
# Check status
./scripts/check-status.sh

# View logs
kubectl logs -n oculus -l app=mimir
kubectl logs -n oculus -l app=loki
kubectl logs -n oculus -l app=tempo
kubectl logs -n oculus -l app=grafana

# Scale components
kubectl scale statefulset mimir -n oculus --replicas=5

# Access services
kubectl port-forward -n oculus svc/mimir 8080:8080
kubectl port-forward -n oculus svc/loki 3100:3100
kubectl port-forward -n oculus svc/tempo 3200:3200
```

## Troubleshooting

### Pods not starting?
```bash
kubectl describe pod -n oculus <pod-name>
kubectl logs -n oculus <pod-name>
```

### Storage issues?
```bash
kubectl get pvc -n oculus
kubectl get storageclass
```

### Need help?
- Check `aimd/DEPLOYMENT.md` for detailed instructions
- Check `aimd/ARCHITECTURE.md` for architecture details
- Review component logs for errors

## Cleanup

```bash
# Remove everything
./scripts/undeploy.sh
```

**Warning**: This will delete all data!

