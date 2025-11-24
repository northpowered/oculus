# MinIO Persistent Storage Feature Implementation Summary

## Overview

Implemented persistent volume configuration for MinIO, allowing it to be configured via the `OculusPlatform` CRD with support for both ephemeral (EmptyDir) and persistent (PVC) storage.

## Changes Made

### 1. Models (`operator/oculus_operator/models.py`)

#### Added `PersistenceConfig` Class

New model for configuring persistent storage:

```python
class PersistenceConfig(BaseModel):
    """Persistent volume configuration."""
    enabled: bool = Field(default=False)
    storage_class: Optional[str] = Field(None, alias="storageClass")
    size: str = Field(default="10Gi")
    access_modes: List[str] = Field(default=["ReadWriteOnce"], alias="accessModes")
```

#### Updated `ComponentConfig` Class

Added `persistence` field to the base component configuration:

```python
class ComponentConfig(BaseModel):
    # ... existing fields ...
    persistence: Optional[PersistenceConfig] = Field(
        None, description="Persistent volume configuration"
    )
```

### 2. MinIO Builder (`operator/oculus_operator/builders/minio_builder.py`)

#### Added Imports

- `VolumeClaimTemplate` - For PVC template configuration
- `StorageResourceRequirements` - For storage size specifications

#### Updated `_build_statefulset` Method

**Key Changes:**
1. **Persistence Detection:** Checks if persistence is enabled in component config
2. **Conditional Volume Configuration:**
   - **Persistent:** Creates `VolumeClaimTemplate` with configurable size, storage class, and access modes
   - **Ephemeral:** Uses `EmptyDir` volume (previous behavior)
3. **Logging:** Adds informative logs about storage mode

**Code Structure:**
```python
persistence_enabled = (
    component_config 
    and component_config.persistence 
    and component_config.persistence.enabled
)

if persistence_enabled:
    # Create VolumeClaimTemplate for persistent storage
    volume_claim_templates = [...]
else:
    # Use EmptyDir for ephemeral storage
    volumes = [VolumeSpec(name="data", empty_dir=EmptyDirVolumeSource())]
```

#### Added `_build_headless_service` Method

Creates a headless service (`clusterIP: None`) required for StatefulSet with persistent volumes:

```python
def _build_headless_service(self, namespace: str, spec: OculusSpec) -> Any:
    """Build MinIO headless Service for StatefulSet."""
    service_spec = ServiceSpec(
        name=f"{self.component_name}-headless",
        cluster_ip="None",  # Headless service
        ...
    )
```

#### Updated `build_all` Method

Added headless service to the list of generated resources.

### 3. Example CRD Files

#### `examples/tests/oculus-platform.yaml`

Added persistence configuration for testing:

```yaml
minio:
  enabled: true
  replicas: 1
  version: "RELEASE.2024-11-07T00-52-20Z"
  persistence:
    enabled: true
    size: "20Gi"
    storageClass: "standard"
    accessModes:
      - ReadWriteOnce
```

#### `examples/crd/oculus-platform.yaml`

Added two examples:
1. **Disabled MinIO:** Shows how to disable persistence
2. **Enabled MinIO:** Full production configuration with 50Gi storage

### 4. Documentation

#### Created `config/MINIO_PERSISTENCE.md`

Comprehensive documentation covering:
- Configuration schema and fields
- Examples (basic, production, development)
- Storage class selection by cloud provider
- Production recommendations
- Storage management (viewing, resizing, backup)
- Troubleshooting guide
- Cost considerations
- Security best practices

## Feature Capabilities

### Configurable via CRD

Users can now configure MinIO persistence through the `OculusPlatform` CRD:

```yaml
spec:
  minio:
    persistence:
      enabled: true              # Enable/disable persistence
      size: "100Gi"              # Storage size per replica
      storageClass: "fast-ssd"   # Storage class (optional)
      accessModes:               # Access modes (optional)
        - ReadWriteOnce
```

### Flexible Storage Options

1. **Ephemeral Storage (Default):**
   - `persistence.enabled: false` or omitted
   - Uses Kubernetes EmptyDir
   - Data lost on pod restart
   - Suitable for testing

2. **Persistent Storage:**
   - `persistence.enabled: true`
   - Uses Kubernetes PersistentVolumeClaim
   - Data survives pod restarts
   - Required for production

### Multi-Replica Support

Works with any number of MinIO replicas:
- **Single replica:** Testing and small deployments
- **Multiple replicas:** High availability (4+ recommended for erasure coding)

Each replica gets its own PersistentVolumeClaim when persistence is enabled.

### Storage Class Flexibility

- **Default:** Uses cluster's default storage class
- **Custom:** Specify any available storage class
- **Cloud-agnostic:** Works with all Kubernetes storage providers

## Benefits

### 1. **Data Durability**
- MinIO data persists across pod restarts, rescheduling, and updates
- Prevents data loss in production environments

### 2. **Operational Flexibility**
- Easy toggle between ephemeral and persistent storage
- No need to manually manage PVCs
- Automatic cleanup when resources are deleted

### 3. **Production-Ready**
- Supports high-availability setups
- Compatible with all major cloud providers
- Follows Kubernetes best practices

### 4. **Developer-Friendly**
- Simple CRD-based configuration
- Clear defaults for quick setup
- Comprehensive documentation

## Testing Recommendations

### 1. Test Ephemeral Storage

```bash
# Deploy with persistence disabled
kubectl apply -f examples/tests/oculus-platform.yaml
# (set persistence.enabled: false)

# Verify EmptyDir is used
kubectl get sts minio -n oculus-01 -o yaml | grep emptyDir
```

### 2. Test Persistent Storage

```bash
# Deploy with persistence enabled
kubectl apply -f examples/tests/oculus-platform.yaml
# (set persistence.enabled: true)

# Verify PVC is created
kubectl get pvc -n oculus-01 | grep minio

# Verify PVC is bound
kubectl describe pvc data-minio-0 -n oculus-01
```

### 3. Test Data Persistence

```bash
# 1. Create test data in MinIO
kubectl port-forward svc/minio 9000:9000 -n oculus-01
# Upload files via MinIO console or mc client

# 2. Delete MinIO pod
kubectl delete pod minio-0 -n oculus-01

# 3. Wait for pod to restart
kubectl wait --for=condition=ready pod/minio-0 -n oculus-01

# 4. Verify data persists
# Check that uploaded files are still present
```

### 4. Test Storage Class Override

```bash
# List available storage classes
kubectl get storageclass

# Update CRD with specific storage class
# Deploy and verify correct storage class is used
kubectl get pvc data-minio-0 -n oculus-01 -o yaml | grep storageClassName
```

### 5. Test Multiple Replicas

```bash
# Set replicas: 4 in CRD
kubectl apply -f updated-oculus-platform.yaml

# Verify 4 PVCs are created
kubectl get pvc -n oculus-01 | grep minio
# Should show: data-minio-0, data-minio-1, data-minio-2, data-minio-3
```

## Upgrade Path

### From Non-Persistent to Persistent

If upgrading existing MinIO deployments:

1. **Backup existing data** (if any)
2. **Update CRD** to enable persistence
3. **Delete StatefulSet** (operator will recreate with PVC)
4. **Verify PVC binding**
5. **Restore data** if needed

```bash
# Scale down
kubectl scale sts minio --replicas=0 -n oculus-01

# Update CRD with persistence.enabled: true
kubectl apply -f updated-oculus-platform.yaml

# Operator recreates StatefulSet with PVC

# Verify PVC
kubectl get pvc -n oculus-01

# Scale up
kubectl scale sts minio --replicas=1 -n oculus-01
```

## Known Limitations

1. **Storage Resizing:** Depends on storage class `allowVolumeExpansion` capability
2. **Access Mode Changes:** Require PVC recreation
3. **Storage Class Changes:** Require PVC recreation
4. **Data Migration:** Manual process when changing storage configuration

## Future Enhancements

Potential improvements for future versions:

1. **Automatic Data Migration:** Helper scripts for storage mode changes
2. **Storage Monitoring:** Integrate with Prometheus for disk usage alerts
3. **Backup Automation:** Built-in backup/restore functionality
4. **Volume Snapshots:** Support for VolumeSnapshot CRDs
5. **Multi-Zone Support:** Topology-aware volume provisioning

## Files Modified/Created

### Modified Files
- `operator/oculus_operator/models.py`
- `operator/oculus_operator/builders/minio_builder.py`
- `examples/tests/oculus-platform.yaml`
- `examples/crd/oculus-platform.yaml`

### New Files
- `config/MINIO_PERSISTENCE.md` (Documentation)
- `feature_planning/MINIO_PERSISTENCE_SUMMARY.md` (This file)

## Deployment Instructions

### 1. Rebuild Operator

```bash
cd /Users/northpowered/projects/oculus/operator
docker build -t northpowered/oculus-operator:latest .
```

### 2. Restart Operator

```bash
kubectl rollout restart deployment oculus-operator -n oculus-operator
kubectl wait --for=condition=available --timeout=120s \
  deployment/oculus-operator -n oculus-operator
```

### 3. Update or Deploy Platform

```bash
# For new deployments
kubectl apply -f /Users/northpowered/projects/oculus/examples/tests/oculus-platform.yaml

# For existing deployments (if changing persistence config)
kubectl delete oculusplatform oculus-local -n oculus-01
sleep 10
kubectl apply -f /Users/northpowered/projects/oculus/examples/tests/oculus-platform.yaml
```

### 4. Verify Deployment

```bash
# Check MinIO StatefulSet
kubectl get sts minio -n oculus-01

# Check PVCs (if persistence enabled)
kubectl get pvc -n oculus-01 | grep minio

# Check MinIO pods
kubectl get pods -n oculus-01 | grep minio

# Check MinIO logs
kubectl logs minio-0 -n oculus-01
```

## Conclusion

This implementation provides a production-ready persistent storage solution for MinIO, configurable entirely through the `OculusPlatform` CRD. It maintains backward compatibility (defaults to ephemeral storage) while enabling enterprise-grade data durability when needed.

The feature is cloud-agnostic, follows Kubernetes best practices, and includes comprehensive documentation for users.

