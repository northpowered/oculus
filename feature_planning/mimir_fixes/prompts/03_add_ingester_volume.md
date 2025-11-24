# Agent Prompt: Add TSDB Volume for Mimir Ingester

## Context

The Mimir Ingester is failing to start because it cannot write to the `./tsdb/` directory. This is **CRITICAL** because the ingester is responsible for receiving and storing all incoming metrics data. Without a working ingester, **no metrics can be collected**.

## Current Error

```
level=error msg="Unable to access directory" err="ingester: failed to access directory ./tsdb/: open .check: permission denied"
```

## Objective

Add a writable volume for the ingester's TSDB (Time Series Database) directory to enable metric storage.

## File to Modify

`operator/oculus_operator/builders/mimir_builder.py`

## Problem Analysis

The ingester StatefulSet currently has these volumes:
1. `config` - ConfigMap (read-only) mounted at `/etc/mimir`
2. `tmp` - emptyDir mounted at `/tmp`

**Missing**: A volume mounted at `/tsdb` for storing the Write-Ahead Log and in-memory series.

### Why Ingester Needs TSDB Volume

The ingester's TSDB directory stores:
- **WAL (Write-Ahead Log)**: Durability for recent writes
- **Head blocks**: In-memory series being actively written
- **Chunk data**: Time series chunks before flushing to S3

**Data Durability**: If we use `emptyDir`, data is lost on pod restart. For production, **PersistentVolume is recommended**.

## Volume Options

### Option 1: PersistentVolume (Recommended)
**Pros**:
- Data survives pod restarts
- Better for production use
- Enables graceful shutdowns

**Cons**:
- Requires storage provisioner
- Slightly more complex setup

**Recommended for**: Production and test environments

### Option 2: emptyDir
**Pros**:
- Simple, no dependencies
- Fast local storage

**Cons**:
- Data lost on pod restart
- Relies entirely on S3 for persistence

**Recommended for**: Dev/testing only

**Decision for this fix**: Use **emptyDir for now** to unblock development, with a note to upgrade to PersistentVolume later.

## Implementation Steps

### Step 1: Update _build_statefulset Method

Locate the `_build_statefulset` method in `mimir_builder.py` (around line 375).

**Current volumes configuration**:
```python
volumes=[
    VolumeSpec(
        name="config",
        config_map=ConfigMapVolumeSource(name=f"{self.component_name}-{microservice}-config"),
    ),
    VolumeSpec(
        name="tmp",
        empty_dir=EmptyDirVolumeSource(),
    ),
],
```

**Add data volume**:
```python
volumes=[
    VolumeSpec(
        name="config",
        config_map=ConfigMapVolumeSource(name=f"{self.component_name}-{microservice}-config"),
    ),
    VolumeSpec(
        name="tmp",
        empty_dir=EmptyDirVolumeSource(),
    ),
    VolumeSpec(
        name="data",
        empty_dir=EmptyDirVolumeSource(size_limit="5Gi"),  # Limit to 5Gi for safety
    ),
],
```

### Step 2: Update Container Volume Mounts

Locate the `_create_container` method in `mimir_builder.py` (around line 430).

**Current volume_mounts**:
```python
volume_mounts=[
    VolumeMountSpec(name="config", mount_path="/etc/mimir"),
    VolumeMountSpec(name="tmp", mount_path="/tmp"),
],
```

**Add data mount**:
```python
volume_mounts=[
    VolumeMountSpec(name="config", mount_path="/etc/mimir"),
    VolumeMountSpec(name="tmp", mount_path="/tmp"),
    VolumeMountSpec(name="data", mount_path="/data"),  # Mount at /data
],
```

### Step 3: Update Ingester Configuration

Update `operator/oculus_operator/templates/mimir_config.py` in the `MimirIngesterConfig` class.

**Add TSDB directory configuration**:
```python
ingester:
  ring:
    kvstore:
      store: consul
      consul:
        host: {consul_host}
        http_client_timeout: 20s
        consistent_reads: true
    heartbeat_period: 15s
    heartbeat_timeout: 1m
    replication_factor: 1
  
  # TSDB configuration - use mounted volume
  tsdb:
    dir: /data/tsdb  # Use the mounted /data volume
    retention_period: 24h
    wal_compression_enabled: true
    flush_blocks_on_shutdown: true
```

### Step 4: Rebuild and Deploy

```bash
# Rebuild operator
cd /Users/northpowered/projects/oculus/operator
make build

# Delete old ConfigMap
kubectl -n oculus-01 delete configmap mimir-ingester-config

# Restart operator
kubectl -n oculus-operator delete pod -l app=oculus-operator

# Wait for operator
sleep 15

# Trigger reconciliation
kubectl -n oculus-operator annotate oculusplatforms.oculus.io oculus-local \
  force-reconcile="$(date +%s)" --overwrite

# Delete ingester statefulset to pick up new volumes
kubectl -n oculus-01 delete statefulset mimir-ingester

# Wait for reconciliation to recreate it
sleep 30

# Check status
kubectl -n oculus-01 get pod mimir-ingester-0
```

## Expected Success Output

Ingester logs should show:
```
level=info msg="Starting application" version="(version=2.15.0, ...)"
level=info msg="server listening on addresses" http=[::]:8080 grpc=[::]:9095
level=info msg="Checking directories read/write access"
level=info msg="Directories read/write access successfully checked"
level=info msg=starting module=ingester-service
level=info msg="TSDB opened" dir=/data/tsdb
level=info msg="ingester started"
level=info msg="Application started"
```

**Key success indicators**:
- ✅ No "permission denied" on `/tsdb/` directory
- ✅ Log shows "TSDB opened" with `/data/tsdb` path
- ✅ Pod status is `Running` and stays running

## Verification Checklist

- [ ] No permission errors in ingester logs
- [ ] Ingester pod status is `Running`
- [ ] Logs show "TSDB opened"
- [ ] Ingester registered in consul ring
- [ ] Volume `/data` is mounted in pod
- [ ] Directory `/data/tsdb` is writable

## Detailed Verification

```bash
# Check pod status
kubectl -n oculus-01 get pod mimir-ingester-0

# Check logs for success
kubectl -n oculus-01 logs mimir-ingester-0 --tail=100 | grep -i "tsdb\|ingester\|started"

# Verify volume mounts
kubectl -n oculus-01 get pod mimir-ingester-0 -o jsonpath='{.spec.volumes}' | jq

# Verify data directory is writable
kubectl -n oculus-01 exec mimir-ingester-0 -- ls -la /data
kubectl -n oculus-01 exec mimir-ingester-0 -- touch /data/test && echo "Writable!"

# Check ingester ring status
kubectl -n oculus-01 logs mimir-ingester-0 | grep "ring"
```

## Test Metric Ingestion

Once ingester is running, test actual ingestion:

```bash
# Port forward to distributor
kubectl -n oculus-01 port-forward svc/mimir-distributor 8080:8080 &

# Send a test metric
curl -X POST http://localhost:8080/api/v1/push \
  -H "Content-Type: application/json" \
  -d '{
    "streams": [
      {
        "stream": {"job": "test", "instance": "test-1"},
        "values": [["'$(date +%s%N)'", "test metric value"]]
      }
    ]
  }'

# Check ingester received it
kubectl -n oculus-01 logs mimir-ingester-0 --tail=50 | grep -i "sample\|write\|commit"
```

## Troubleshooting

### If permission denied persists

1. **Check volume mount**:
   ```bash
   kubectl -n oculus-01 describe pod mimir-ingester-0 | grep -A 10 "Mounts:"
   ```

2. **Check security context**:
   ```bash
   kubectl -n oculus-01 get pod mimir-ingester-0 -o jsonpath='{.spec.securityContext}'
   ```
   Should show `fsGroup: 10001` and `runAsUser: 10001`.

3. **Manually verify inside pod**:
   ```bash
   kubectl -n oculus-01 exec -it mimir-ingester-0 -- /bin/sh
   $ id  # Should show uid=10001
   $ ls -la /data
   $ mkdir /data/test && echo "Success"
   ```

### If data volume not created

Check if StatefulSet was actually recreated:
```bash
kubectl -n oculus-01 get statefulset mimir-ingester -o yaml | grep -A 20 "volumes:"
```

If old StatefulSet still exists, delete and let operator recreate:
```bash
kubectl -n oculus-01 delete statefulset mimir-ingester --cascade=false
kubectl -n oculus-operator annotate oculusplatforms.oculus.io oculus-local force-reconcile="$(date +%s)" --overwrite
```

### If emptyDir size limit causes issues

Remove or increase the size limit:
```python
VolumeSpec(
    name="data",
    empty_dir=EmptyDirVolumeSource(),  # No size limit
),
```

## Future Enhancement: PersistentVolume

To upgrade to PersistentVolume later:

1. **Add VolumeClaimTemplate** to StatefulSetSpec:
   ```python
   volume_claim_templates=[
       VolumeClaimTemplate(
           name="data",
           access_modes=["ReadWriteOnce"],
           resources=StorageResourceRequirements(
               requests={"storage": "10Gi"}
           ),
           storage_class_name="standard",  # or your storage class
       )
   ]
   ```

2. **Remove emptyDir volume** from `volumes` list

3. **Update StatefulSet** (requires delete and recreate)

## Related Documentation

- [Mimir Ingester Configuration](https://grafana.com/docs/mimir/v2.15.x/configure/configuration-parameters/#ingester)
- [TSDB Configuration](https://grafana.com/docs/mimir/latest/references/architecture/components/ingester/)
- [Kubernetes emptyDir Volumes](https://kubernetes.io/docs/concepts/storage/volumes/#emptydir)

## Next Steps

After this fix is verified, proceed to:
- [`04_add_compactor_volume.md`](./04_add_compactor_volume.md) - Add data volume for compactor

