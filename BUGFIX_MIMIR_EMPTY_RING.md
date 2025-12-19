# Bugfix: Mimir "Empty Ring" Error

## Issue Description

When querying metrics from Grafana, Mimir was returning the error:
```json
{"status":"error","errorType":"execution","error":"empty ring"}
```

This prevented Grafana from retrieving any metrics from Mimir, making the monitoring system unusable.

## Root Cause Analysis

### Investigation Steps

1. **Cluster Status Check**: Verified all Mimir pods were running (distributors, ingesters, queriers, query-frontends, etc.)
2. **Log Analysis**: Examined logs from various Mimir components
3. **Configuration Review**: Analyzed ConfigMaps for each Mimir microservice
4. **Direct API Testing**: Tested Mimir query-frontend API directly

### Root Cause

The **Mimir querier configuration was missing the `ingester.ring` configuration block**.

**Working Configuration (Distributor)**:
```yaml
distributor:
  ring:
    kvstore:
      store: consul
      ...

# Distributor needs this to find ingesters for writes
ingester:
  ring:
    kvstore:
      store: consul
      prefix: mimir/
      consul:
        host: consul.oculus-01.svc.cluster.local:8500
      ...
```

**Broken Configuration (Querier)**:
```yaml
querier:
  max_concurrent: 16
  timeout: 2m

frontend_worker:
  scheduler_address: ...

# MISSING: ingester.ring configuration!
# Without this, querier cannot find ingesters to query for recent data
```

### Why This Matters

In Mimir's architecture:
- **Ingesters** hold recent time-series data in memory before flushing to object storage
- **Queriers** need to query both:
  1. **Ingesters** for recent data (via the ingester ring)
  2. **Store-gateways** for historical data (from object storage)
- Without the ingester ring config, queriers cannot discover or connect to ingesters
- This results in the "empty ring" error when trying to query any metrics

## Solution

### Code Changes

**File**: `operator/oculus_operator/configs/mimir/querier.py`

Added the missing `MimirIngesterRefConfig` class and updated the querier configuration:

```python
# Add import
from oculus_operator.configs.mimir.common import (
    MimirIngesterRingConfig,
    MimirKVStoreConfig,
    MimirConsulConfig,
)

# Add ingester reference config class
class MimirIngesterRefConfig(BaseConfig):
    """Ingester reference config for Querier to find ingesters."""
    ring: MimirIngesterRingConfig

# Update MimirQuerierFullConfig to include ingester field
class MimirQuerierFullConfig(BaseConfig):
    ...
    # Ingester ring config - querier uses this to find ingesters for recent data
    ingester: MimirIngesterRefConfig
    ...

# Update from_oculus_spec to populate ingester config
@classmethod
def from_oculus_spec(...) -> "MimirQuerierFullConfig":
    consul_host = f"consul.{namespace}.svc.cluster.local:8500"
    
    return cls(
        ...
        # Ingester ring config - querier uses this to find ingesters
        ingester=MimirIngesterRefConfig(
            ring=MimirIngesterRingConfig(
                kvstore=MimirKVStoreConfig(
                    store="consul",
                    consul=MimirConsulConfig(host=consul_host),
                ),
                replication_factor=1,
            ),
        ),
        ...
    )
```

### Deployment Fix

For the immediate fix in the running cluster:

```bash
# Update the querier ConfigMap with the missing ingester.ring configuration
kubectl patch configmap mimir-querier-config -n oculus-01 --type=json -p='[...]'

# Restart querier pods to pick up new configuration
kubectl rollout restart deployment/mimir-querier -n oculus-01

# Wait for rollout to complete
kubectl rollout status deployment/mimir-querier -n oculus-01
```

## Verification

### Before Fix
```bash
$ kubectl exec -n oculus-01 deployment/grafana -- curl -s -H "X-Scope-OrgID: default" \
  http://mimir-query-frontend.oculus-01.svc.cluster.local:8080/prometheus/api/v1/labels
  
{"status":"error","errorType":"execution","error":"empty ring"}
```

### After Fix
```bash
$ kubectl exec -n oculus-01 deployment/grafana -- curl -s -H "X-Scope-OrgID: default" \
  http://mimir-query-frontend.oculus-01.svc.cluster.local:8080/prometheus/api/v1/labels
  
{"status":"success","data":["__name__","branch","component","instance","job",...]}
```

Query for metrics:
```bash
$ kubectl exec -n oculus-01 deployment/grafana -- curl -s -H "X-Scope-OrgID: default" \
  'http://mimir-query-frontend.oculus-01.svc.cluster.local:8080/prometheus/api/v1/query?query=up'
  
{"status":"success","data":{"resultType":"vector","result":[...]}}
```

### Log Verification

Querier logs now show successful ingester-ring initialization:
```
ts=2025-12-04T10:19:14.437436885Z caller=module_service.go:82 level=info msg=starting module=ingester-ring
ts=2025-12-04T10:25:05.900252464Z caller=query.go:88 method=Query.Exec user=default level=info msg="evaluation stats" status=success
```

## Impact

- **Before**: Grafana could not retrieve any metrics from Mimir
- **After**: Grafana can successfully query metrics from Mimir for all tenants

## Related Components

This same pattern applies to other components that need to query ingesters:
- ✅ **Mimir Distributor**: Already had ingester.ring config (for writes)
- ✅ **Mimir Querier**: Fixed by this bugfix
- ✅ **Mimir Query-Frontend**: Doesn't directly query ingesters (queries via query-scheduler → querier)
- ❓ **Mimir Ruler**: May need similar fix if rules are not evaluating (to be verified)

## Lessons Learned

1. **Pydantic model validation** would have caught this at compile time with proper required field validation
2. **Configuration templates** should be tested with integration tests
3. **Component dependencies** need to be documented clearly (querier depends on ingester ring)
4. The Mimir 3.0 architecture with query-scheduler adds complexity that needs careful configuration

## Next Steps

1. ✅ Fix querier configuration (completed)
2. 🔄 Verify ruler configuration has ingester.ring if needed
3. 📝 Add integration tests for Mimir query path
4. 📚 Document Mimir architecture and ring dependencies
5. 🔍 Review other components (Loki, Tempo) for similar issues

