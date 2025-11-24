# Agent Prompt: Add Data Volume for Mimir Compactor

## Context

The Mimir Compactor is failing to start because it cannot write to the `./data-compactor/` directory. The compactor is responsible for **merging and compacting blocks** in S3 storage to improve query performance and reduce storage costs.

## Current Error

```
level=error msg="Unable to access directory" err="compactor: failed to access directory ./data-compactor/: open .check: permission denied"
```

## Objective

Add a writable volume for the compactor's data directory to enable block compaction operations.

## File to Modify

`operator/oculus_operator/builders/mimir_builder.py`

## Problem Analysis

The compactor StatefulSet currently has these volumes:
1. `config` - ConfigMap (read-only) mounted at `/etc/mimir`
2. `tmp` - emptyDir mounted at `/tmp`

**Missing**: A volume mounted for compaction working directory.

### Why Compactor Needs Data Volume

The compactor's data directory stores:
- **Downloaded blocks**: Temporary storage while downloading blocks from S3
- **Merged blocks**: Temporary storage while creating compacted blocks
- **Markers**: Compaction state and metadata

**Data Durability**: Compactor data is purely **temporary**. emptyDir is perfect for this use case.

## Volume Strategy

**Use emptyDir**: The compactor doesn't need persistent storage because:
- All permanent data is in S3
- Local data is only temporary during compaction
- Pod restart just resumes compaction from S3 state

**Size recommendation**: 10-20Gi to handle multiple blocks during compaction.

## Implementation Steps

### Step 1: Update _build_statefulset Method (Compactor Only)

The compactor is built using the `_build_compactor` method which calls `_build_statefulset`.

**Important**: We need to differentiate between ingester and compactor volumes. Both use StatefulSet but need different volumes.

### Approach: Add Volume Conditionally

Modify `_build_statefulset` method to add component-specific volumes:

```python
def _build_statefulset(
    self, namespace: str, name: str, labels: Dict[str, str], selector: Dict[str, str],
    microservice: str, spec: OculusSpec, replicas: int
) -> Any:
    """Build a StatefulSet."""
    container = self._create_container(microservice, spec)
    
    # Base volumes (all StatefulSets)
    volumes = [
        VolumeSpec(
            name="config",
            config_map=ConfigMapVolumeSource(name=f"{self.component_name}-{microservice}-config"),
        ),
        VolumeSpec(
            name="tmp",
            empty_dir=EmptyDirVolumeSource(),
        ),
    ]
    
    # Add component-specific data volumes
    if microservice == "ingester":
        volumes.append(
            VolumeSpec(
                name="data",
                empty_dir=EmptyDirVolumeSource(size_limit="5Gi"),
            )
        )
    elif microservice == "compactor":
        volumes.append(
            VolumeSpec(
                name="data",
                empty_dir=EmptyDirVolumeSource(size_limit="10Gi"),
            )
        )
    
    pod_template = PodTemplateSpec(
        containers=[container],
        service_account=self.component_name,
        security_context=SecurityContext(
            fs_group=10001,
            run_as_user=10001,
        ),
        volumes=volumes,
        labels=labels,
    )
    # ... rest of method
```

### Step 2: Update Container Volume Mounts (Component-Specific)

Similarly, update `_create_container` to add volume mounts based on microservice:

```python
def _create_container(self, microservice: str, spec: OculusSpec) -> ContainerSpec:
    """Create container specification for a microservice."""
    # ... existing code for resources, env vars ...
    
    # Base volume mounts (all components)
    volume_mounts = [
        VolumeMountSpec(name="config", mount_path="/etc/mimir"),
        VolumeMountSpec(name="tmp", mount_path="/tmp"),
    ]
    
    # Add component-specific data mounts
    if microservice in ["ingester", "compactor", "store-gateway"]:
        volume_mounts.append(
            VolumeMountSpec(name="data", mount_path="/data")
        )
    
    return ContainerSpec(
        name=self.component_name,
        image=self.get_image(spec),
        args=[
            f"-target={microservice}",
            "-config.file=/etc/mimir/mimir.yaml",
            "-config.expand-env=true",
            "-server.http-listen-address=0.0.0.0",
            "-server.grpc-listen-address=0.0.0.0",
        ],
        env=env_vars,
        ports=[
            PortSpec(name="http", container_port=8080),
            PortSpec(name="grpc", container_port=9095),
        ],
        volume_mounts=volume_mounts,
        resources=resources,
        image_pull_policy="IfNotPresent",
    )
```

### Step 3: Update Compactor Configuration

Update `operator/oculus_operator/templates/mimir_config.py` in the `MimirCompactorConfig` class.

**Add data directory configuration**:
```python
compactor:
  sharding_ring:
    kvstore:
      store: consul
      consul:
        host: {consul_host}
        http_client_timeout: 20s
        consistent_reads: true
    heartbeat_period: 15s
    heartbeat_timeout: 1m
    wait_stability_min_duration: 1m
  
  # Compaction configuration
  data_dir: /data/compactor  # Use the mounted /data volume
  compaction_interval: 15m
  cleanup_interval: 15m
  tenant_cleanup_delay: 0s
```

### Step 4: Rebuild and Deploy

```bash
# Rebuild operator
cd /Users/northpowered/projects/oculus/operator
make build

# Delete old ConfigMap
kubectl -n oculus-01 delete configmap mimir-compactor-config

# Restart operator
kubectl -n oculus-operator delete pod -l app=oculus-operator

# Wait for operator
sleep 15

# Trigger reconciliation
kubectl -n oculus-operator annotate oculusplatforms.oculus.io oculus-local \
  force-reconcile="$(date +%s)" --overwrite

# Delete compactor statefulset to pick up new volumes
kubectl -n oculus-01 delete statefulset mimir-compactor

# Wait for recreation
sleep 30

# Check status
kubectl -n oculus-01 get pod mimir-compactor-0
```

## Expected Success Output

Compactor logs should show:
```
level=info msg="Starting application" version="(version=2.15.0, ...)"
level=info msg="server listening on addresses" http=[::]:8080 grpc=[::]:9095
level=info msg="Checking directories read/write access"
level=info msg="Directories read/write access successfully checked"
level=info msg=starting module=compactor
level=info msg="compactor started" data_dir=/data/compactor
level=info msg="Application started"
```

**Key success indicators**:
- ✅ No "permission denied" errors
- ✅ Log shows compactor started with data directory
- ✅ Pod status is `Running` and stays running
- ✅ Eventually see logs about "compaction completed" (after data is ingested)

## Verification Checklist

- [ ] No permission errors in compactor logs
- [ ] Compactor pod status is `Running`
- [ ] Logs show compactor started
- [ ] Compactor registered in consul ring
- [ ] Volume `/data` is mounted in pod
- [ ] Directory `/data/compactor` is writable

## Detailed Verification

```bash
# Check pod status
kubectl -n oculus-01 get pod mimir-compactor-0

# Check logs for success
kubectl -n oculus-01 logs mimir-compactor-0 --tail=100 | grep -i "compactor\|data_dir\|started"

# Verify volume mounts
kubectl -n oculus-01 get pod mimir-compactor-0 -o jsonpath='{.spec.volumes}' | jq

# Verify data directory is writable
kubectl -n oculus-01 exec mimir-compactor-0 -- ls -la /data
kubectl -n oculus-01 exec mimir-compactor-0 -- mkdir -p /data/compactor && echo "Writable!"

# Check compactor ring status
kubectl -n oculus-01 logs mimir-compactor-0 | grep "ring"
```

## Test Compaction

Compaction only happens when there are blocks to compact. To test:

1. **Wait for ingester to flush blocks** (takes 1-24 hours depending on config)
2. **Or send a lot of data** to force a flush
3. **Check compactor activity**:
   ```bash
   kubectl -n oculus-01 logs mimir-compactor-0 --tail=100 | grep -i "compact\|merge\|blocks"
   ```

Expected logs after blocks exist:
```
level=info msg="compaction job started" user=__tenant_id__
level=info msg="downloaded block" source_block_id=...
level=info msg="compacted blocks" source_blocks=2 output_block=...
level=info msg="uploaded compacted block" block_id=...
```

## Troubleshooting

### If permission denied persists

1. **Check volume mount**:
   ```bash
   kubectl -n oculus-01 describe pod mimir-compactor-0 | grep -A 10 "Mounts:"
   ```

2. **Verify security context**:
   ```bash
   kubectl -n oculus-01 get pod mimir-compactor-0 -o jsonpath='{.spec.securityContext}'
   ```

3. **Check inside pod**:
   ```bash
   kubectl -n oculus-01 exec -it mimir-compactor-0 -- /bin/sh
   $ ls -la /data
   $ touch /data/test
   ```

### If compactor doesn't start compacting

This is **NORMAL** initially:
- Compactor waits for blocks to exist in S3
- Blocks only appear after ingester flushes (1-24 hours)
- Compactor logs will show "no blocks to compact" - this is fine

### If S3 connection issues

Check S3 connectivity:
```bash
kubectl -n oculus-01 logs mimir-compactor-0 | grep -i "s3\|storage\|error"
```

Verify compactor can list S3 bucket:
```bash
kubectl -n oculus-01 exec mimir-compactor-0 -- wget -O- http://minio.oculus-01.svc.cluster.local:9000/custom-mimir/
```

## Storage Efficiency Impact

Once compactor is working:
- **Reduces number of blocks** by merging small blocks into larger ones
- **Improves query performance** (fewer blocks to scan)
- **Reduces S3 requests** (fewer objects to fetch)
- **Applies retention policies** (deletes old blocks)

## Performance Tuning

If compaction is slow or uses too much CPU/memory:

**Adjust in config**:
```yaml
compactor:
  compaction_interval: 30m  # Reduce frequency
  max_compaction_time: 4h   # Increase time limit
```

**Increase resources** in `mimir_builder.py`:
```python
resources = ResourceConfig(
    requests=ResourceRequests(cpu="500m", memory="1Gi"),
    limits=ResourceLimits(cpu="2000m", memory="4Gi"),
)
```

## Related Documentation

- [Mimir Compactor Configuration](https://grafana.com/docs/mimir/v2.15.x/configure/configuration-parameters/#compactor)
- [Compactor Architecture](https://grafana.com/docs/mimir/latest/references/architecture/components/compactor/)
- [Block Storage](https://grafana.com/docs/mimir/latest/references/architecture/binary-index-format/)

## Next Steps

After this fix is verified, proceed to:
- [`05_verify_deployment.md`](./05_verify_deployment.md) - Complete end-to-end verification of all Mimir components

