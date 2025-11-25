# Agent Prompt: Fix Mimir Store Gateway Configuration

## Context

The Mimir Store Gateway component is failing to start due to invalid configuration fields in the limits section that are not compatible with Mimir 2.15.0.

## Current Error

```
error loading config from /etc/mimir/mimir.yaml: Error parsing config file: yaml: unmarshal errors:
  line 38: field max_chunks_per_query not found in type validation.plainLimits
  line 39: field max_query_length not found in type validation.plainLimits
```

## Objective

Update the `MimirStoreGatewayConfig` class in `operator/oculus_operator/templates/mimir_config.py` to remove deprecated limit fields.

## File to Modify

`operator/oculus_operator/templates/mimir_config.py`

## Current Configuration (Problematic)

The current store gateway configuration contains these deprecated fields in the limits section:

```yaml
limits:
  max_chunks_per_query: 2000000  # ❌ INVALID - removed/moved in 2.15.0
  max_query_length: 32d          # ❌ INVALID - removed/moved in 2.15.0
```

## Required Changes

### Remove Deprecated Limit Fields

The `max_chunks_per_query` and `max_query_length` fields are no longer valid at the store-gateway level in Mimir 2.15.0. These limits are now:
- Either removed entirely
- Moved to the query-frontend configuration  
- Replaced with different limit mechanisms

### Updated Limits Section

The store gateway limits should focus on:
```yaml
limits:
  max_cache_freshness: 10m
  # Store gateway specific limits (if any needed)
```

**Note**: Store gateway primarily serves blocks from S3, so it doesn't need query-level limits. Those are enforced at the querier/frontend level.

## Implementation Steps

1. **Read the current config**
   ```bash
   grep -A 60 "class MimirStoreGatewayConfig" operator/oculus_operator/templates/mimir_config.py
   ```

2. **Locate the `render` method** for `MimirStoreGatewayConfig`

3. **Update the limits block in the f-string**:

   **Before** (problematic):
   ```python
   limits:
     max_chunks_per_query: 2000000
     max_query_length: 32d
   ```

   **After** (fixed):
   ```python
   limits:
     max_cache_freshness: 10m
   ```

4. **Verify the rest of the configuration remains intact**:
   - `server` block
   - `activity_tracker` block
   - `store_gateway.sharding_ring` block
   - `memberlist` block
   - `common.storage.s3` block

5. **Complete configuration should look like**:
   ```python
   config = f"""target: store-gateway

   server:
     http_listen_port: 8080
     grpc_listen_port: 9095
     log_level: info

   # Activity tracker (use writable tmp directory)
   activity_tracker:
     filepath: /tmp/metrics-activity.log
     max_entries: 1024

   store_gateway:
     sharding_ring:
       kvstore:
         store: consul
         consul:
           host: {consul_host}
           http_client_timeout: 20s
           consistent_reads: true
       wait_stability_min_duration: 1m
       replication_factor: 1

   # Memberlist for distributed operations
   memberlist:
     node_name: {{{{ .Env.HOSTNAME }}}}
     randomize_node_name: false
     abort_if_cluster_join_fails: false
     bind_addr:
       - 0.0.0.0
     bind_port: 7946
     join_members:
       - consul.{namespace}.svc.cluster.local:7946

   # Multi-tenancy - disabled for single-tenant operation
   multitenancy_enabled: false

   # Limits configuration
   limits:
     max_cache_freshness: 10m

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

6. **Rebuild the operator**
   ```bash
   cd /Users/northpowered/projects/oculus/operator
   make build
   ```

7. **Delete the old ConfigMap**
   ```bash
   kubectl -n oculus-01 delete configmap mimir-store-gateway-config
   ```

8. **Restart the operator**
   ```bash
   kubectl -n oculus-operator delete pod -l app=oculus-operator
   ```

9. **Wait and trigger reconciliation**
   ```bash
   sleep 15
   kubectl -n oculus-operator annotate oculusplatforms.oculus.io oculus-local \
     force-reconcile="$(date +%s)" --overwrite
   ```

10. **Delete store gateway pods**
    ```bash
    kubectl -n oculus-01 delete pod mimir-store-gateway-0
    ```

11. **Verify the fix**
    ```bash
    # Wait for pod to restart
    sleep 20
    
    # Check pod status
    kubectl -n oculus-01 get pod mimir-store-gateway-0
    
    # Check logs
    kubectl -n oculus-01 logs mimir-store-gateway-0 --tail=50
    ```

## Expected Success Output

Store gateway logs should show:
```
level=info msg="Starting application" version="(version=2.15.0, ...)"
level=info msg="server listening on addresses" http=[::]:8080 grpc=[::]:9095
level=info msg=starting module=store-gateway
level=info msg="store gateway started"
level=info msg="Application started"
```

**No errors about**:
- `field max_chunks_per_query not found`
- `field max_query_length not found`

## Verification Checklist

- [ ] No YAML parse errors in store gateway logs
- [ ] Store gateway pod status is `Running`
- [ ] Store gateway logs show "Application started"
- [ ] Store gateway shows in logs: "syncing" or "loaded" blocks from S3
- [ ] ConfigMap `mimir-store-gateway-config` is updated

## Additional Verification

Check if store gateway successfully connects to S3:
```bash
kubectl -n oculus-01 logs mimir-store-gateway-0 | grep -i "s3\|storage\|blocks"
```

You should see logs like:
```
level=info msg="loaded blocks" count=0
level=info msg="successfully synced store-gateway initial state from storage"
```

(Count might be 0 initially since no data has been ingested yet)

## Troubleshooting

### If still crashing

1. **Verify ConfigMap was regenerated**:
   ```bash
   kubectl -n oculus-01 get configmap mimir-store-gateway-config -o yaml | grep -A 5 "limits:"
   ```

2. **Check for S3 connection errors**:
   ```bash
   kubectl -n oculus-01 logs mimir-store-gateway-0 --tail=100 | grep -i "s3\|error"
   ```

3. **Verify S3 credentials are present**:
   ```bash
   kubectl -n oculus-01 get secret mimir-secret -o jsonpath='{.data}' | jq
   ```

### Common Issues

- **S3 timeout**: Store gateway might need more time to sync initial state. Check if it's just slow or actually failing.
- **Old ConfigMap**: Force delete and recreate if needed.
- **Memberlist issues**: Verify consul is running and accessible.

## Performance Note

Store gateway performance with MinIO:
- **Cold start**: May take 30-60s to load block index from S3
- **Steady state**: Should respond quickly to querier requests
- **No persistent data**: Uses only in-memory caching

## Related Documentation

- [Mimir Store Gateway Configuration](https://grafana.com/docs/mimir/v2.15.x/configure/configuration-parameters/#store-gateway)
- [Store Gateway Architecture](https://grafana.com/docs/mimir/latest/references/architecture/components/store-gateway/)

## Next Steps

After this fix is verified, proceed to:
- [`03_add_ingester_volume.md`](./03_add_ingester_volume.md) - Add TSDB volume for ingester (CRITICAL for data ingestion)

