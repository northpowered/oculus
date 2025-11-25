# MinIO Persistent Storage Configuration

## Overview

MinIO can be configured with persistent storage to ensure data survives pod restarts and rescheduling. By default, MinIO uses ephemeral storage (EmptyDir), which is suitable for testing but not for production environments.

## Configuration

MinIO persistent storage is configured through the `persistence` section of the MinIO component in your `OculusPlatform` CRD.

### CRD Schema

```yaml
spec:
  minio:
    enabled: true
    replicas: 1
    version: "RELEASE.2024-11-07T00-52-20Z"
    persistence:
      enabled: true               # Enable persistent storage
      size: "50Gi"                # Storage size per replica
      storageClass: "standard"    # Storage class name (optional)
      accessModes:                # Access modes (optional)
        - ReadWriteOnce
```

### Configuration Fields

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `enabled` | boolean | `false` | Enable persistent storage for MinIO |
| `size` | string | `"10Gi"` | Storage size per MinIO replica (e.g., `10Gi`, `100Gi`, `1Ti`) |
| `storageClass` | string | `null` | Storage class name. If not specified, uses cluster default |
| `accessModes` | []string | `["ReadWriteOnce"]` | Volume access modes |

### Access Modes

Common access modes for MinIO:

- **ReadWriteOnce (RWO)**: Volume can be mounted as read-write by a single node. **Recommended for MinIO.**
- **ReadOnlyMany (ROX)**: Volume can be mounted as read-only by many nodes. Not suitable for MinIO.
- **ReadWriteMany (RWX)**: Volume can be mounted as read-write by many nodes. Only needed for distributed MinIO setups.

## Examples

### Example 1: Basic Persistent Storage

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-prod
spec:
  namespace: oculus-prod
  minio:
    enabled: true
    replicas: 1
    persistence:
      enabled: true
      size: "100Gi"
```

This example:
- Enables persistent storage
- Allocates 100Gi per MinIO replica
- Uses cluster default storage class
- Uses default access mode (ReadWriteOnce)

### Example 2: Production Configuration with Custom Storage Class

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-prod
spec:
  namespace: oculus-prod
  minio:
    enabled: true
    replicas: 4
    persistence:
      enabled: true
      size: "500Gi"
      storageClass: "fast-ssd"
      accessModes:
        - ReadWriteOnce
    resources:
      requests:
        cpu: "500m"
        memory: "2Gi"
      limits:
        cpu: "2000m"
        memory: "4Gi"
```

This example:
- Uses 4 MinIO replicas for high availability
- Allocates 500Gi per replica (2Ti total)
- Uses `fast-ssd` storage class for better performance
- Includes resource requests and limits

### Example 3: Development/Testing (Ephemeral Storage)

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-dev
spec:
  namespace: oculus-dev
  minio:
    enabled: true
    replicas: 1
    persistence:
      enabled: false  # Uses EmptyDir (ephemeral)
```

This example:
- Uses ephemeral storage (EmptyDir)
- Data is lost when pod is deleted or rescheduled
- Suitable for development and testing only

## Storage Class Selection

### Checking Available Storage Classes

```bash
kubectl get storageclass
```

### Common Storage Classes by Provider

| Provider | Common Storage Classes |
|----------|------------------------|
| **AWS EKS** | `gp2`, `gp3`, `io1` |
| **GKE** | `standard`, `standard-rwo`, `pd-ssd` |
| **Azure AKS** | `default`, `managed-premium` |
| **Local/Minikube** | `standard`, `hostpath` |
| **Rancher** | `local-path` |

## Production Recommendations

### Storage Size Guidelines

| Deployment Size | Recommended Storage | Notes |
|----------------|---------------------|-------|
| **Small (< 100GB data)** | 50-100Gi per replica | Suitable for small teams |
| **Medium (100GB - 1TB)** | 200-500Gi per replica | Most common production size |
| **Large (1TB+)** | 1Ti+ per replica | Enterprise deployments |

### High Availability Setup

For production environments, configure MinIO with:

```yaml
minio:
  enabled: true
  replicas: 4  # Minimum 4 for erasure coding
  persistence:
    enabled: true
    size: "500Gi"
    storageClass: "fast-ssd"
  resources:
    requests:
      cpu: "1000m"
      memory: "2Gi"
    limits:
      cpu: "4000m"
      memory: "8Gi"
```

**Key points:**
- Use at least 4 replicas for distributed MinIO
- Enable persistent storage with adequate size
- Use SSD-backed storage classes for better performance
- Monitor disk usage and scale storage as needed

## Storage Management

### Viewing Persistent Volume Claims

```bash
# List PVCs for MinIO
kubectl get pvc -n <namespace> | grep minio

# Describe a specific PVC
kubectl describe pvc data-minio-0 -n <namespace>
```

### Resizing Persistent Volumes

Some storage classes support volume expansion. Check if your storage class allows resizing:

```bash
kubectl get storageclass <storage-class-name> -o yaml | grep allowVolumeExpansion
```

If supported, you can resize by editing the PVC:

```bash
kubectl edit pvc data-minio-0 -n <namespace>
# Change spec.resources.requests.storage to desired size
```

### Backup and Recovery

**Important:** MinIO persistent volumes should be backed up regularly.

```bash
# Example: Using Velero for backups
velero backup create minio-backup \
  --include-namespaces <namespace> \
  --selector app.kubernetes.io/name=minio
```

## Troubleshooting

### PVC Not Binding

If PVC remains in `Pending` state:

```bash
# Check PVC status
kubectl describe pvc data-minio-0 -n <namespace>

# Check available PVs
kubectl get pv

# Check storage class exists
kubectl get storageclass <storage-class-name>
```

**Common issues:**
- Storage class doesn't exist
- No available storage in cluster
- Insufficient permissions for dynamic provisioning
- Node affinity constraints not met

### Pod Stuck in Pending

If MinIO pod doesn't start:

```bash
# Check pod events
kubectl describe pod minio-0 -n <namespace>

# Check PVC binding
kubectl get pvc -n <namespace>
```

**Common causes:**
- PVC not bound yet
- Node doesn't have enough resources
- Storage not available

### Data Migration

To migrate from ephemeral to persistent storage:

1. **Backup existing data** (if any)
2. **Update CRD** to enable persistence
3. **Delete existing StatefulSet** (will trigger recreation)
4. **Restore data** to new persistent volume

```bash
# 1. Scale down MinIO
kubectl scale statefulset minio --replicas=0 -n <namespace>

# 2. Update OculusPlatform CRD to enable persistence
kubectl apply -f updated-oculus-platform.yaml

# 3. Operator will recreate StatefulSet with PVC

# 4. Scale up MinIO
kubectl scale statefulset minio --replicas=1 -n <namespace>
```

## Cost Considerations

Persistent storage has ongoing costs:

| Storage Type | Relative Cost | Use Case |
|-------------|---------------|----------|
| **Standard HDD** | $ | Development, testing |
| **Standard SSD** | $$ | Production (general purpose) |
| **Fast SSD/NVMe** | $$$ | High-performance production |

**Cost optimization tips:**
- Start with smaller storage and expand as needed
- Use appropriate storage class for workload
- Monitor actual usage vs provisioned storage
- Consider data lifecycle policies in MinIO

## Security

### Volume Permissions

MinIO runs as user `1000` (group `1000`). The operator automatically sets:

```yaml
securityContext:
  fsGroup: 1000
  runAsUser: 1000
```

### Encryption at Rest

For encrypted storage, use storage classes that support encryption:

```yaml
minio:
  persistence:
    enabled: true
    storageClass: "encrypted-ssd"  # Provider-specific encrypted class
```

## See Also

- [MinIO Official Documentation](https://min.io/docs/minio/linux/operations/concepts.html)
- [Kubernetes Persistent Volumes](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)
- [Storage Classes](https://kubernetes.io/docs/concepts/storage/storage-classes/)

