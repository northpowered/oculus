# Mimir Query Frontend "Missing Address" - Investigation Status

## Current Status: BLOCKED

The query-frontend is still failing with "missing address" error despite multiple fix attempts.

## Error Message

```
level=error msg="error running application" err="missing address
error initialising module: query-frontend
```

##  Attempts Made

### Attempt 1: Remove Invalid Fields (Based on Documentation)
**Action**: Removed `frontend.address` and `frontend.port` from configuration
**Reasoning**: These fields don't appear in Mimir documentation
**Result**: ❌ Still getting "missing address" error

###  ConfigMap Verification
**Current Query Frontend Config**:
```yaml
frontend:
  query_stats_enabled: true
```

**Current Querier Config**:
```yaml
frontend_worker:
  frontend_address: mimir-query-frontend.oculus-01.svc.cluster.local:9095
  parallelism: 4
  grpc_client_config:
    max_send_msg_size: 104857600
```

Both ConfigMaps appear correct based on available documentation.

## Possible Root Causes

### Theory 1: Different Address Field Name
- Maybe Mimir 3.0 uses a different field name
- Could be `frontend_address` (instead of nested under `frontend.address`)
- Could be at a different level in the configuration

### Theory 2: Command-Line Flag Required
- Maybe the address needs to be passed as a CLI flag
- Current flags: `-server.http-listen-address=0.0.0.0` and `-server.grpc-listen-address=0.0.0.0`
- Might need: `-query-frontend.address=...` or similar

### Theory 3: Missing Required Configuration
- S3 config missing `insecure: true` flag
- Some other required field not documented clearly

### Theory 4: Version-Specific Breaking Change
- Mimir 3.0.0 introduced a breaking change not well-documented
- Configuration format differs from examples found online (which might be for older versions)

## What We Know

✅ **Working**:
- Operator builds and deploys successfully
- ConfigMaps are generated correctly
- Other Mimir components (distributor) are running
- Querier configuration has `frontend_worker` section

❌ **Not Working**:
- Query Frontend initialization fails immediately
- Error occurs during module initialization, not during operation

## Documentation Limitations

- Most documentation found is generic or for older versions
- Mimir 3.0.0-specific examples are scarce
- Official configuration reference doesn't clearly show query-frontend requirements
- Web searches return general architecture info, not specific v3.0 config details

## Next Steps to Try

1. **Check Official Mimir Helm Chart**
   - Clone grafana/mimir repository
   - Look at `operations/helm/charts/mimir-distributed`
   - Find query-frontend ConfigMap template
   - Compare with our configuration

2. **Try Adding Back Address Field with Different Format**
   ```yaml
   frontend:
     address: "0.0.0.0:9095"  # Try without port separation
     query_stats_enabled: true
   ```

3. **Add Missing S3 Flag**
   ```yaml
   common:
     storage:
       backend: s3
       s3:
         endpoint: ${S3_ENDPOINT}
         bucket_name: ${MIMIR_BUCKET_NAME:-custom-mimir}
         region: ${S3_REGION:-us-east-1}
         insecure: true  # ADD THIS
   ```

4. **Try Alternative Configuration Structure**
   ```yaml
   frontend_worker:  # Maybe on frontend side too?
     address: "0.0.0.0:9095"
   
   frontend:
     query_stats_enabled: true
   ```

5. **Check Mimir GitHub Issues**
   - Search for "missing address" in Mimir issues
   - Look for v3.0.0 migration guides
   - Find similar reported problems

6. **Try Minimal Config**
   - Remove all optional fields
   - Keep only target and server
   - Add fields back one by one

## Questions to Resolve

1. What exactly does "missing address" refer to?
2. Is this address for:
   - Frontend's listen address?
   - Frontend's advertise address?
   - Something else entirely?
3. Why isn't this clearly documented?
4. Are there any Mimir 3.0.0 migration examples?

## Comparison with Working Component (Distributor)

**Distributor Structure**:
```yaml
target: distributor
server:
  http_listen_port: 8080
  grpc_listen_port: 9095
distributor:
  pool:
    health_check_ingesters: true
  ring:
    kvstore:
      store: consul
      ...
```

**Query Frontend Structure**:
```yaml
target: query-frontend
server:
  http_listen_port: 8080
  grpc_listen_port: 9095
frontend:
  query_stats_enabled: true
# ??? What's missing ???
```

## Recommendation

We need to:
1. Access the actual Mimir 3.0.0 source code or helm chart
2. Find a working query-frontend configuration for v3.0
3. Compare it line-by-line with ours

Without official v3.0.0 documentation or examples, we're guessing at the configuration format.

---

**Updated**: 2025-11-13T18:00:00Z
**Status**: Needs access to official Mimir v3.0.0 configuration examples

