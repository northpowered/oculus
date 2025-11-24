# Agent Prompt: Fix Mimir Querier Configuration

## Context

The Mimir Querier component is failing to start due to invalid configuration fields that are not compatible with Mimir 2.15.0.

## Current Error

```
error loading config from /etc/mimir/mimir.yaml: Error parsing config file: yaml: unmarshal errors:
  line 14: field query_timeout not found in type querier.Config
  line 15: field engine not found in type querier.Config
  line 17: field ring not found in type querier.Config
  line 40: field max_chunks_per_query not found in type validation.plainLimits
  line 41: field max_query_length not found in type validation.plainLimits
  line 43: field max_query_series not found in type validation.plainLimits
```

## Objective

Update the `MimirQuerierConfig` class in `operator/oculus_operator/templates/mimir_config.py` to be compatible with Mimir 2.15.0 configuration schema.

## File to Modify

`operator/oculus_operator/templates/mimir_config.py`

## Current Configuration (Problematic)

The current querier configuration template contains these deprecated fields:

```yaml
querier:
  query_timeout: 2m              # ❌ INVALID - removed in 2.15.0
  engine:                        # ❌ INVALID - removed in 2.15.0
    timeout: 2m
  ring:                          # ❌ INVALID - querier doesn't use ring in 2.15.0
    kvstore:
      store: consul
      consul:
        host: consul.oculus-01.svc.cluster.local

limits:
  max_chunks_per_query: 2000000  # ❌ INVALID - moved/removed in 2.15.0
  max_query_length: 32d          # ❌ INVALID - moved/removed in 2.15.0
  max_query_parallelism: 16
  max_query_series: 100000       # ❌ INVALID - moved/removed in 2.15.0
```

## Required Changes

### Step 1: Remove Deprecated Querier Fields

Remove the following from the `querier` block:
- `query_timeout` - This is now handled at the frontend level
- `engine` - This is now implicit/automatic
- `ring` - Querier no longer manages its own ring, it discovers queriers via memberlist

The querier block should only contain:
```yaml
querier:
  max_concurrent: 16
  timeout: 2m  # This is different from query_timeout
  # Query scheduling is handled by query-frontend
```

### Step 2: Update Limits Configuration

According to Mimir 2.15.0 documentation, the limits should be:

```yaml
limits:
  # Query limits - these are still valid but may need different names
  max_query_parallelism: 16
  max_cache_freshness: 10m
  # Note: Some fields may have moved to frontend configuration
```

**Research Required**: Check the official Mimir 2.15.0 documentation for:
- Correct names for query limits
- Which limits apply to querier vs query-frontend
- Default values recommended for production

### Step 3: Verify Other Sections

Ensure these sections remain intact:
- `server` block (should be fine)
- `activity_tracker` block (recently added, should be fine)
- `common.storage.s3` block (should be fine)
- `memberlist` block (for querier discovery)

## Implementation Steps

1. **Read the current config file**
   ```bash
   cat operator/oculus_operator/templates/mimir_config.py | grep -A 50 "class MimirQuerierConfig"
   ```

2. **Locate the `render` method** for `MimirQuerierConfig`

3. **Update the configuration template** in the f-string:
   - Remove `query_timeout` line
   - Remove `engine` block (lines with `engine:` and `timeout:`)
   - Remove `ring` block (lines with `ring:`, `kvstore:`, `store:`, `consul:`, `host:`)
   - Update `limits` block to remove invalid fields

4. **Keep valid configuration**:
   ```python
   config = f"""target: querier

   server:
     http_listen_port: 8080
     grpc_listen_port: 9095
     log_level: info

   # Activity tracker (use writable tmp directory)
   activity_tracker:
     filepath: /tmp/metrics-activity.log
     max_entries: 1024

   querier:
     max_concurrent: 16
     timeout: 2m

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
     max_query_parallelism: 16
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

5. **Rebuild the operator**
   ```bash
   cd /Users/northpowered/projects/oculus/operator
   make build
   ```

6. **Delete the old ConfigMap**
   ```bash
   kubectl -n oculus-01 delete configmap mimir-querier-config
   ```

7. **Restart the operator**
   ```bash
   kubectl -n oculus-operator delete pod -l app=oculus-operator
   ```

8. **Wait for operator to recreate resources** (15 seconds)

9. **Trigger reconciliation**
   ```bash
   kubectl -n oculus-operator annotate oculusplatforms.oculus.io oculus-local \
     force-reconcile="$(date +%s)" --overwrite
   ```

10. **Delete querier pods to pick up new config**
    ```bash
    kubectl -n oculus-01 delete pod -l microservice=querier,component=mimir
    ```

11. **Verify the fix**
    ```bash
    # Wait for pod to restart
    sleep 20
    
    # Check pod status
    kubectl -n oculus-01 get pods -l microservice=querier,component=mimir
    
    # Check logs for errors
    kubectl -n oculus-01 logs -l microservice=querier,component=mimir --tail=50
    ```

## Expected Success Output

The querier logs should show:
```
level=info msg="Starting application" version="(version=2.15.0, ...)"
level=info msg="server listening on addresses" http=[::]:8080 grpc=[::]:9095
level=info msg=starting module=querier-service
level=info msg="Application started"
```

**No errors about**:
- `field query_timeout not found`
- `field engine not found`
- `field ring not found`
- `field max_chunks_per_query not found`

## Verification Checklist

- [ ] No YAML parse errors in querier logs
- [ ] Querier pod status is `Running`
- [ ] Querier logs show "Application started"
- [ ] ConfigMap `mimir-querier-config` contains updated configuration
- [ ] Query frontend logs show "queriers connected" (may take 30s)

## Troubleshooting

### If querier still crashes

1. **Check the generated ConfigMap**:
   ```bash
   kubectl -n oculus-01 get configmap mimir-querier-config -o yaml
   ```
   Verify the problematic fields are removed.

2. **Check for new errors**:
   ```bash
   kubectl -n oculus-01 logs -l microservice=querier,component=mimir --tail=100
   ```

3. **Verify operator image is updated**:
   ```bash
   kubectl -n oculus-operator get pod -l app=oculus-operator -o jsonpath='{.items[0].status.containerStatuses[0].imageID}'
   ```

### If ConfigMap not regenerated

Force deletion and recreation:
```bash
kubectl -n oculus-01 delete configmap mimir-querier-config
kubectl -n oculus-operator patch oculusplatforms.oculus.io oculus-local \
  --type=merge -p '{"spec":{"grafana":{"replicas":2}}}'
```

## Related Documentation

- [Mimir Querier Configuration](https://grafana.com/docs/mimir/v2.15.x/configure/configuration-parameters/#querier)
- [Mimir Limits Configuration](https://grafana.com/docs/mimir/v2.15.x/configure/configuration-parameters/#limits)
- Previous fix: [Mimir Compactor Configuration](../../operator/BUGFIX_MIMIR_BUCKET_CREATION.md)

## Next Steps

After this fix is verified, proceed to:
- [`02_fix_store_gateway_config.md`](./02_fix_store_gateway_config.md) - Fix store gateway configuration

