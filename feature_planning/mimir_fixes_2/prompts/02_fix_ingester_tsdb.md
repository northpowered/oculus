# Agent Prompt: Fix Ingester TSDB Configuration

## Context

The Mimir Ingester is failing to start because the configuration contains an invalid `tsdb` block under the `ingester` section. According to the [official Mimir documentation](https://grafana.com/docs/mimir/latest/configure/configuration-parameters/#ingester), there is no `tsdb` configuration block under `ingester` in Mimir 2.15.0.

## Current Error

```
error loading config from /etc/mimir/mimir.yaml: Error parsing config file: yaml: unmarshal errors:
  line 28: field tsdb not found in type ingester.Config
```

## Objective

Remove the invalid `tsdb` block from the `MimirIngesterConfig` template and ensure the ingester uses the correct data directory via mount path alone.

## File to Modify

`operator/oculus_operator/templates/mimir_config.py` - `MimirIngesterConfig` class

## Problem Analysis

### Current (Invalid) Configuration

The current ingester config attempts to configure TSDB as a sub-block:

```yaml
ingester:
  ring:
    kvstore:
      store: consul
      consul:
        host: consul.oculus-01.svc.cluster.local
  
  tsdb:  # ❌ INVALID - this field does not exist in ingester.Config
    dir: /data/tsdb
    retention_period: 24h
    wal_compression_enabled: true
    flush_blocks_on_shutdown: true
```

### Why This is Wrong

According to [Mimir Ingester Configuration Reference](https://grafana.com/docs/mimir/latest/configure/configuration-parameters/#ingester):

The `ingester` configuration block contains:
- `ring` - Configuration for the ingester ring
- Lifecycle settings (heartbeat, tokens, etc.)
- Various operational parameters

**There is NO `tsdb` sub-block under `ingester`.**

### How TSDB is Actually Configured

In Mimir 2.15.0, TSDB configuration for the ingester is handled through:

1. **`blocks_storage`** (root level) - Configures storage backend and TSDB parameters
2. **Working directory** - Ingester uses its current working directory or a configured path
3. **Volume mounts** - Kubernetes volumes determine where data is stored

**Example of correct root-level blocks_storage** (if needed):
```yaml
blocks_storage:
  backend: s3
  tsdb:
    dir: /data/tsdb  # Root-level TSDB config
    retention_period: 24h
  
  s3:
    endpoint: ${S3_ENDPOINT}
    bucket_name: mimir-data
```

However, **for our setup**, we don't need to explicitly configure `blocks_storage.tsdb.dir` because:
- We're mounting `/data` volume
- Mimir will use `/data` as its working directory
- The ingester will automatically use subdirectories under `/data` for TSDB/WAL

### Correct Configuration

The ingester configuration should only contain valid fields:

```yaml
ingester:
  ring:
    kvstore:
      store: consul
      consul:
        host: consul.oculus-01.svc.cluster.local
        http_client_timeout: 20s
        consistent_reads: true
    heartbeat_period: 15s
    heartbeat_timeout: 1m
    replication_factor: 1
  
  # No tsdb block here - data directory handled by volume mount
```

## Implementation Steps

### Step 1: Locate the Problematic Configuration

Find the `MimirIngesterConfig` class in `mimir_config.py`:

```bash
grep -n "class MimirIngesterConfig" /Users/northpowered/projects/oculus/operator/oculus_operator/templates/mimir_config.py
```

### Step 2: Find and Remove the TSDB Block

Locate the `render` method and find the section that looks like:

```python
ingester:
  ring:
    # ... ring config ...
  
  # TSDB configuration - use mounted volume
  tsdb:
    dir: /data/tsdb
    retention_period: 24h
    wal_compression_enabled: true
    flush_blocks_on_shutdown: true
```

**Remove the entire `tsdb:` block** including all its sub-fields.

### Step 3: Verify Remaining Configuration

After removal, the ingester block should look like:

```python
config = f"""target: ingester

server:
  http_listen_port: 8080
  grpc_listen_port: 9095
  log_level: info

# Activity tracker (use writable tmp directory)
activity_tracker:
  filepath: /tmp/metrics-activity.log
  max_entries: 1024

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

# Memberlist for distributed operations  
memberlist:
  node_name: mimir-ingester
  randomize_node_name: true
  abort_if_cluster_join_fails: false
  bind_addr:
    - 0.0.0.0
  bind_port: 7946
  join_members:
    - consul.{namespace}.svc.cluster.local:7946

# Multi-tenancy - disabled for single-tenant operation
multitenancy_enabled: false

# S3 Storage Configuration
common:
  storage:
    backend: s3
    s3:
      endpoint: ${{S3_ENDPOINT}}
      bucket_name: {bucket_name}
      access_key_id: ${{S3_ACCESS_KEY_ID}}
      secret_access_key: ${{S3_SECRET_ACCESS_KEY}}
      region: {s3_region}
      insecure: true
"""
```

**Note**: Also fix the memberlist `node_name` if it still has `{{ .Env.HOSTNAME }}` (covered in prompt 01).

### Step 4: Verify Volume Mount is Still Present

The `/data` volume mount should already be configured in `mimir_builder.py` from the previous fix round. Verify it exists:

```bash
grep -A 10 "def _create_container" /Users/northpowered/projects/oculus/operator/oculus_operator/builders/mimir_builder.py | grep -A 3 "volume_mounts"
```

Should show:
```python
volume_mounts=[
    VolumeMountSpec(name="config", mount_path="/etc/mimir"),
    VolumeMountSpec(name="tmp", mount_path="/tmp"),
    VolumeMountSpec(name="data", mount_path="/data"),  # This provides TSDB directory
],
```

### Step 5: Rebuild and Deploy

```bash
# Rebuild operator
cd /Users/northpowered/projects/oculus/operator
make build

# Delete old ingester ConfigMap
kubectl -n oculus-01 delete configmap mimir-ingester-config

# Restart operator
kubectl -n oculus-operator delete pod -l app=oculus-operator

# Wait for operator
sleep 15

# Trigger reconciliation
kubectl -n oculus-operator annotate oculusplatforms.oculus.io oculus-local \
  force-reconcile="$(date +%s)" --overwrite

# Delete ingester pod to pick up new config
kubectl -n oculus-01 delete pod mimir-ingester-0

# Wait for pod to restart
sleep 30
```

### Step 6: Verify the Fix

```bash
# Check pod status
kubectl -n oculus-01 get pod mimir-ingester-0

# Check logs for errors
kubectl -n oculus-01 logs mimir-ingester-0 --tail=50 | grep -i "error\|field.*not found"

# Check for successful startup
kubectl -n oculus-01 logs mimir-ingester-0 --tail=50 | grep "Application started"

# Verify TSDB opened (should show directory being used)
kubectl -n oculus-01 logs mimir-ingester-0 | grep -i "tsdb\|wal\|opened"

# Check data directory usage
kubectl -n oculus-01 exec mimir-ingester-0 -- ls -lah /data/
```

## Expected Success Output

**Ingester logs should show**:
```
level=info msg="Starting application" version="(version=2.15.0, ...)"
level=info msg="server listening on addresses" http=[::]:8080 grpc=[::]:9095
level=info msg="Checking directories read/write access"
level=info msg="Directories read/write access successfully checked"
level=info msg=starting module=ingester-service
level=info msg="ingester started"
level=info msg="Application started"
```

**Data directory should contain**:
```
drwxr-xr-x    3 10001    10001         4096 Nov 12 12:00 tsdb/
drwxr-xr-x    2 10001    10001         4096 Nov 12 12:00 wal/
```

(These directories will be created by Mimir automatically)

**No errors about**:
- `field tsdb not found`
- `unmarshal errors`
- `permission denied` (on /data directory)

## Verification Checklist

- [ ] No `tsdb` block under `ingester` in config
- [ ] No YAML parse errors in ingester logs
- [ ] Ingester pod status is `Running`
- [ ] Ingester logs show "Application started"
- [ ] Ingester logs show "Directories read/write access successfully checked"
- [ ] `/data` volume is mounted in pod
- [ ] Ingester creates subdirectories in `/data/` automatically
- [ ] Ingester registered in ring (check logs for "registered" or "ACTIVE")

## Verification Commands

```bash
# Comprehensive check
echo "=== POD STATUS ===" && \
kubectl -n oculus-01 get pod mimir-ingester-0 && \
echo -e "\n=== INGESTER LOGS ===" && \
kubectl -n oculus-01 logs mimir-ingester-0 --tail=30 && \
echo -e "\n=== DATA DIRECTORY ===" && \
kubectl -n oculus-01 exec mimir-ingester-0 -- ls -lah /data/ && \
echo -e "\n=== CONFIGMAP CHECK ===" && \
kubectl -n oculus-01 get configmap mimir-ingester-config -o yaml | grep -A 15 "ingester:"
```

## Test Ingestion

Once ingester is running, test metric ingestion:

```bash
# Port forward to distributor
kubectl -n oculus-01 port-forward svc/mimir-distributor 8080:8080 &

# Send test metric
TIMESTAMP=$(date +%s)000
curl -X POST http://localhost:8080/api/v1/push \
  -H "Content-Type: application/json" \
  -H "X-Scope-OrgID: test-tenant" \
  -d "{
    \"series\": [{
      \"labels\": [{\"name\":\"__name__\",\"value\":\"test_metric\"}],
      \"samples\": [{\"timestamp\":$TIMESTAMP,\"value\":42}]
    }]
  }"

# Check ingester received it
kubectl -n oculus-01 logs mimir-ingester-0 --tail=20 | grep -i "sample\|series\|push"

# Check TSDB directory for data
kubectl -n oculus-01 exec mimir-ingester-0 -- ls -lah /data/tsdb/

# Kill port forward
pkill -f "port-forward.*distributor"
```

## Troubleshooting

### If still getting "field tsdb not found" error

1. **Verify ConfigMap was regenerated**:
   ```bash
   kubectl -n oculus-01 get configmap mimir-ingester-config -o yaml | grep -A 20 "ingester:"
   ```
   
   Should NOT show any `tsdb:` block under `ingester:`.

2. **Check if old ConfigMap is cached**:
   ```bash
   # Force delete and recreate
   kubectl -n oculus-01 delete configmap mimir-ingester-config
   kubectl -n oculus-operator annotate oculusplatforms.oculus.io oculus-local force-reconcile="$(date +%s)" --overwrite
   sleep 10
   kubectl -n oculus-01 get configmap mimir-ingester-config -o yaml
   ```

3. **Verify operator image is updated**:
   ```bash
   kubectl -n oculus-operator get pod -l app=oculus-operator -o jsonpath='{.items[0].status.containerStatuses[0].imageID}'
   ```

### If ingester starts but doesn't store data

1. **Check volume mount**:
   ```bash
   kubectl -n oculus-01 get pod mimir-ingester-0 -o jsonpath='{.spec.containers[0].volumeMounts}' | jq
   ```

2. **Check write permissions**:
   ```bash
   kubectl -n oculus-01 exec mimir-ingester-0 -- touch /data/test && echo "Writable!"
   ```

3. **Check S3 connectivity**:
   ```bash
   kubectl -n oculus-01 logs mimir-ingester-0 | grep -i "s3\|storage\|upload"
   ```

### If data directory is empty

This is **normal initially**:
- TSDB directories are created on first write
- Send test metrics to trigger creation
- Wait a few minutes for ingester to initialize

## Understanding Data Flow

1. **Metrics arrive** at distributor
2. **Distributor forwards** to ingester via gRPC
3. **Ingester writes** to in-memory TSDB + WAL in `/data/`
4. **Ingester flushes** blocks to S3 periodically (every 1-24 hours)
5. **Store gateway** loads blocks from S3 for queries
6. **Compactor** merges blocks in S3 for efficiency

The `/data/` directory is used for:
- **WAL** (Write-Ahead Log) - durability for recent writes
- **Head blocks** - active time series in memory
- **Temporary files** - during block creation

## Related Documentation

- [Mimir Ingester Configuration](https://grafana.com/docs/mimir/latest/configure/configuration-parameters/#ingester)
- [Blocks Storage Configuration](https://grafana.com/docs/mimir/latest/configure/configuration-parameters/#blocks_storage)
- [Ingester Architecture](https://grafana.com/docs/mimir/latest/references/architecture/components/ingester/)

## Next Steps

After this fix is verified and ingester is running, proceed to:
- [`03_verify_all_components.md`](./03_verify_all_components.md) - Complete end-to-end verification of entire Mimir stack

