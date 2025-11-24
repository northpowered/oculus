# Deployment Guide

This guide provides step-by-step instructions for deploying the Oculus observability platform.

## Prerequisites

### Kubernetes Cluster
- Kubernetes version 1.24 or higher
- kubectl configured to access your cluster
- At least 8 CPU cores and 32GB RAM available
- StorageClass configured for persistent volumes

### Storage Requirements
- **S3-Compatible Object Storage** (Required):
  - Mimir: ~100GB+ depending on retention
  - Loki: ~100GB+ depending on retention
  - Tempo: ~50GB+ depending on retention
  - Options: AWS S3, MinIO, Google Cloud Storage, Azure Blob Storage, etc.
- **Local Storage** (Minimal):
  - Only for temporary/cache data (emptyDir volumes)
  - No persistent volumes required for data storage

### Network Requirements
- Ingress controller (optional, for external access)
- LoadBalancer or NodePort for agent connections (if deploying agents on remote clusters)

## Pre-Deployment Configuration

### Option A: Using External S3 (Production)

### 1. Configure Object Storage

#### Option 1: Using Central Configuration (Recommended)

Update `config/oculus-config.yaml` to configure S3 storage:

```yaml
storage:
  backend: s3
  s3:
    # Global S3 settings (used as defaults)
    endpoint: "s3.amazonaws.com"
    region: "us-east-1"
    force_path_style: false
    
    # Per-component bucket configuration
    # Each component can use different buckets, endpoints, or regions
    components:
      mimir:
        bucket: "mimir-data"
        endpoint: "s3.amazonaws.com"  # Optional: override global endpoint
        region: "us-east-1"  # Optional: override global region
        force_path_style: false  # Optional: override global setting
      loki:
        bucket: "loki-data"
        endpoint: "s3.amazonaws.com"  # Optional: override global endpoint
        region: "us-east-1"  # Optional: override global region
        force_path_style: false  # Optional: override global setting
      tempo:
        bucket: "tempo-data"
        endpoint: "s3.amazonaws.com"  # Optional: override global endpoint
        region: "us-east-1"  # Optional: override global region
        force_path_style: false  # Optional: override global setting
```

**Benefits of per-component buckets:**
- Use different S3 buckets for each component (e.g., different regions, different storage classes)
- Override global settings per component (e.g., use MinIO for one component, AWS S3 for others)
- Better isolation and cost management

#### Option 2: Manual Configuration

Update the S3 credentials in the secret files:

1. **Mimir**: `k8s/mimir/secret.yaml`
2. **Loki**: `k8s/loki/secret.yaml`
3. **Tempo**: `k8s/tempo/secret.yaml`

Update the S3 endpoints in the ConfigMaps (if not using environment variables):

1. **Mimir**: `k8s/mimir/configmap.yaml` - Update `common.storage.s3.endpoint` and `bucket_name`
   - Set `s3forcepathstyle: false` for AWS S3
   - Set `s3forcepathstyle: true` for MinIO or other S3-compatible storage
2. **Loki**: `k8s/loki/configmap.yaml` - Update `storage_config.s3.endpoint` and `bucketnames`
   - Set `s3forcepathstyle: false` for AWS S3
   - Set `s3forcepathstyle: true` for MinIO or other S3-compatible storage
3. **Tempo**: `k8s/tempo/configmap.yaml` - Update `storage.trace.s3.endpoint` and `bucket`

### Option B: Using MinIO (Local Testing)

For local testing and development, you can deploy MinIO as a local S3-compatible storage:

1. **Deploy MinIO**:
   ```bash
   kubectl apply -k k8s/minio/
   ```

2. **Wait for MinIO to be ready**:
   ```bash
   kubectl wait --for=condition=ready pod -l app=minio -n minio --timeout=300s
   ```

3. **Use the automated deployment script**:
   ```bash
   ./scripts/deploy-with-minio.sh
   ```

   This script will:
   - Deploy MinIO
   - Create required buckets (mimir-data, loki-data, tempo-data)
   - Configure all components to use MinIO
   - Deploy all Oculus components

4. **Manual Configuration** (if not using the script):

   Update secrets to use MinIO:
   - `k8s/mimir/secret.yaml`: Set `S3_ENDPOINT=minio.minio.svc.cluster.local:9000`
   - `k8s/loki/secret.yaml`: Set `S3_ENDPOINT=minio.minio.svc.cluster.local:9000`
   - `k8s/tempo/secret.yaml`: Set `S3_ENDPOINT=minio.minio.svc.cluster.local:9000`
   - All secrets: Use `minioadmin` for both access key and secret key

   Update ConfigMaps:
   - Set `s3forcepathstyle: true` in all three ConfigMaps
   - Set endpoint to `minio.minio.svc.cluster.local:9000`

   See `k8s/minio/README.md` for detailed MinIO configuration.

### 2. Configure Resource Limits

Adjust resource requests and limits in StatefulSet/Deployment files based on your cluster capacity:

- **Mimir**: `k8s/mimir/statefulset.yaml`
- **Loki**: `k8s/loki/statefulset.yaml`
- **Tempo**: `k8s/tempo/statefulset.yaml`
- **Grafana**: `k8s/grafana/deployment.yaml`
- **MinIO** (if using): `k8s/minio/statefulset.yaml`

### 4. Configure Grafana

Update `k8s/grafana/configmap.yaml`:
- Change `admin_password` (default: admin)
- Update `secret_key` for session encryption
- Configure authentication if needed

## Deployment Steps

### Option 1: Using Deployment Script

```bash
# Make scripts executable
chmod +x scripts/*.sh

# Deploy the platform
./scripts/deploy.sh
```

### Option 2: Manual Deployment

```bash
# 1. Create namespace
kubectl apply -f k8s/namespace.yaml

# 2. Deploy storage
kubectl apply -f k8s/storage/

# 3. Deploy Mimir
kubectl apply -f k8s/mimir/

# 4. Deploy Loki
kubectl apply -f k8s/loki/

# 5. Deploy Tempo
kubectl apply -f k8s/tempo/

# 6. Deploy Grafana
kubectl apply -f k8s/grafana/
```

### Option 3: Using Kustomize

```bash
# Deploy everything at once
kubectl apply -k k8s/
```

## Verification

### Check Deployment Status

```bash
# Check all pods
kubectl get pods -n oculus

# Check services
kubectl get services -n oculus

# Use the status script
./scripts/check-status.sh
```

### Verify Components

1. **Mimir**:
   ```bash
   kubectl port-forward -n oculus svc/mimir 8080:8080
   curl http://localhost:8080/ready
   ```

2. **Loki**:
   ```bash
   kubectl port-forward -n oculus svc/loki 3100:3100
   curl http://localhost:3100/ready
   ```

3. **Tempo**:
   ```bash
   kubectl port-forward -n oculus svc/tempo 3200:3200
   curl http://localhost:3200/ready
   ```

4. **Grafana**:
   ```bash
   kubectl port-forward -n oculus svc/grafana 3000:3000
   # Open http://localhost:3000 in browser
   ```

## Post-Deployment Configuration

### 1. Access Grafana

```bash
kubectl port-forward -n oculus svc/grafana 3000:3000
```

Open http://localhost:3000 and login with:
- Username: `admin`
- Password: `admin` (change on first login)

### 2. Verify Data Sources

Grafana should automatically discover:
- Mimir (Prometheus) - Default datasource
- Loki
- Tempo

Check in Grafana: Configuration → Data Sources

### 3. Verify Gateway Deployment

The Oculus Gateway is deployed automatically with the platform and provides a unified entrypoint for data ingestion.

**Check Gateway Status**:
```bash
# Check gateway pods
kubectl get pods -n oculus -l component=gateway

# Check gateway service
kubectl get svc -n oculus oculus-gateway

# Check gateway configuration
kubectl get configmap -n oculus | grep gateway
```

**Test Gateway Connectivity**:
```bash
# Port-forward gateway service
kubectl port-forward -n oculus svc/oculus-gateway 8080:80

# Test HTTP endpoint
curl http://localhost:8080/ping

# Expected output: OK (200 status)
```

**Gateway Endpoints**:
- Metrics write: `http://oculus-gateway/api/v1/push`
- Metrics query: `http://oculus-gateway/prometheus/*`
- Logs write: `http://oculus-gateway/loki/api/v1/push`
- Logs query: `http://oculus-gateway/loki/*`
- Traces write: `http://oculus-gateway/tempo/api/push`
- Traces query: `http://oculus-gateway/tempo/*`

**For mTLS Setup**: See [Gateway mTLS Setup Guide](operator/GATEWAY_MTLS_SETUP.md)

**For Configuration**: See [Gateway Documentation](operator/GATEWAY.md)

### 4. Configure Ingress (Optional)

If you want external access, update `k8s/grafana/ingress.yaml` with your domain and uncomment TLS section if using cert-manager.

### 5. Deploy Grafana Alloy Agents

For remote clusters/VMs, see `agents/README.md` for agent deployment instructions.

## Troubleshooting

### Pods Not Starting

1. Check pod logs:
   ```bash
   kubectl logs -n oculus <pod-name>
   ```

2. Check events:
   ```bash
   kubectl describe pod -n oculus <pod-name>
   ```

3. Check PVCs:
   ```bash
   kubectl get pvc -n oculus
   ```

### Storage Issues

**Note**: Oculus uses S3 for persistent storage, not PVCs. If you see storage-related errors:

1. Verify S3 connectivity:
   ```bash
   # Test from a pod
   kubectl run -it --rm s3test --image=minio/mc --restart=Never -- \
     mc alias set test http://your-s3-endpoint:9000 ACCESS_KEY SECRET_KEY
   ```

2. Check S3 credentials in secrets:
   ```bash
   kubectl get secret -n oculus mimir-secret -o yaml
   kubectl get secret -n oculus loki-secret -o yaml
   kubectl get secret -n oculus tempo-secret -o yaml
   ```

3. For MinIO, check MinIO pods:
   ```bash
   kubectl get pods -n minio
   kubectl logs -n minio -l app=minio
   ```

### Object Storage Connection Issues

1. Verify credentials in secrets:
   ```bash
   kubectl get secret -n oculus <secret-name> -o yaml
   ```

2. Test connectivity from a pod:
   ```bash
   kubectl exec -n oculus -it <pod-name> -- sh
   # Test S3 connection
   ```

### High Resource Usage

1. Check resource usage:
   ```bash
   kubectl top pods -n oculus
   ```

2. Adjust resource limits in StatefulSet/Deployment files

3. Scale down replicas if needed (not recommended for production)

## Scaling

### Horizontal Scaling

All components support horizontal scaling:

```bash
# Scale Mimir
kubectl scale statefulset mimir -n oculus --replicas=5

# Scale Loki
kubectl scale statefulset loki -n oculus --replicas=5

# Scale Tempo
kubectl scale statefulset tempo -n oculus --replicas=5

# Scale Grafana
kubectl scale deployment grafana -n oculus --replicas=3
```

### Vertical Scaling

Update resource requests/limits in StatefulSet/Deployment files and apply changes.

## Backup and Recovery

### Configuration Backup

```bash
# Backup all ConfigMaps and Secrets
kubectl get configmaps -n oculus -o yaml > oculus-configmaps.yaml
kubectl get secrets -n oculus -o yaml > oculus-secrets.yaml
```

### Data Backup

- Object storage data is automatically replicated (depending on your S3 configuration)
- PVC data can be backed up using volume snapshots (cloud provider specific)

## Upgrading

1. Update image tags in StatefulSet/Deployment files
2. Apply changes:
   ```bash
   kubectl apply -f k8s/<component>/
   ```
3. Monitor rollout:
   ```bash
   kubectl rollout status statefulset/<component> -n oculus
   ```

## Uninstallation

### Using Script

```bash
./scripts/undeploy.sh
```

### Manual Removal

```bash
kubectl delete -f k8s/grafana/
kubectl delete -f k8s/tempo/
kubectl delete -f k8s/loki/
kubectl delete -f k8s/mimir/
kubectl delete -f k8s/storage/
kubectl delete namespace oculus
```

**Note**: This will delete all data. Make sure to backup important data before uninstalling.

