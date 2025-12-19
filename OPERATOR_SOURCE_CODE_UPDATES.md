# Operator Source Code Updates - Mimir & Loki Fixes

## Summary

Updated operator source code to reflect all the fixes made for Mimir "empty ring" error and Loki unavailability issues.

## Files Modified

### 1. Pydantic Configuration Models

#### Mimir Querier (`operator/oculus_operator/configs/mimir/querier.py`)
**Added missing `ingester.ring` configuration**:

```python
class MimirIngesterRefConfig(BaseConfig):
    """Ingester reference config for Querier to find ingesters."""
    ring: MimirIngesterRingConfig

class MimirQuerierFullConfig(BaseConfig):
    # ... existing fields ...
    
    # Ingester ring config - querier uses this to find ingesters
    ingester: MimirIngesterRefConfig
```

**Updated `from_oculus_spec()` method**:
```python
@classmethod
def from_oculus_spec(...) -> "MimirQuerierFullConfig":
    consul_host = f"consul.{namespace}.svc.cluster.local:8500"
    
    return cls(
        # ... other fields ...
        ingester=MimirIngesterRefConfig(
            ring=MimirIngesterRingConfig(
                kvstore=MimirKVStoreConfig(
                    store="consul",
                    consul=MimirConsulConfig(host=consul_host),
                ),
                replication_factor=1,
            ),
        ),
        # ... other fields ...
    )
```

#### Loki Configs (`operator/oculus_operator/configs/loki/*.py`)
**Changed `replication_factor` from 3 to 1** in all components:
- `compactor.py`
- `distributor.py`
- `ingester.py`
- `querier.py`
- `query_frontend.py`

```python
# Before
common=LokiCommonConfig(
    replication_factor=3,
    # ...
)

# After
common=LokiCommonConfig(
    replication_factor=1,
    # ...
)
```

#### Loki Querier (`operator/oculus_operator/configs/loki/querier.py`)
**Added `frontend_worker` configuration** (optional, for future query-scheduler support):

```python
class LokiFrontendWorkerConfig(BaseConfig):
    """Frontend worker configuration for Loki querier."""
    frontend_address: Optional[str] = Field(default=None)
    parallelism: int = Field(default=10, ge=1)
    scheduler_worker_concurrency: Optional[int] = Field(default=None)

class LokiQuerierFullConfig(BaseConfig):
    # ... existing fields ...
    frontend_worker: Optional[LokiFrontendWorkerConfig] = Field(
        default=None
    )
```

### 2. Template Configuration Files

#### Loki Templates (`operator/oculus_operator/templates/loki_config.py`)
**Changed `replication_factor` from 3 to 1** in all component templates:
- LokiDistributorConfig
- LokiIngesterConfig
- LokiQuerierConfig
- LokiQueryFrontendConfig
- LokiCompactorConfig

```yaml
# Before
common:
  replication_factor: 3

# After
common:
  replication_factor: 1
```

### 3. Gateway Configuration

#### Gateway Dynamic Config (`operator/oculus_operator/templates/gateway_config.py`)

**Updated Loki routing to use `loki-querier` instead of `loki-query-frontend`**:

```python
# _build_routers() method - Updated logs-query route
routers["logs-query"] = {
    "rule": (
        "PathPrefix(`/api/v1/logs/query`) || "
        "PathPrefix(`/api/v1/logs/labels`) || "
        "PathPrefix(`/api/v1/logs/label/`) || "
        "PathPrefix(`/api/v1/logs/tail`)"
    ),
    "service": "loki-querier",  # Changed from loki-query-frontend
    "entryPoints": ["web", "websecure"],
    "middlewares": middlewares + ["rewrite-logs-query"],
    "priority": 10
}

# Updated loki-native route
routers["loki-native"] = {
    "rule": "PathPrefix(`/loki/api/v1/`)",
    "service": "loki-querier",  # Changed from loki-query-frontend
    "entryPoints": ["web", "websecure"],
    "middlewares": middlewares,
    "priority": 1
}
```

**Updated service definitions in `_build_services()` method**:

```python
# Loki services (uses port 3100)
if self._should_enable_component(spec, 'loki'):
    services["loki-distributor"] = self._create_service_config(
        namespace, "loki-distributor", LOKI_PORTS.http, health_check
    )
    # Using loki-querier directly instead of query-frontend
    # due to missing query-scheduler component
    services["loki-querier"] = self._create_service_config(
        namespace, "loki-querier", LOKI_PORTS.http, health_check
    )
```

#### Grafana Datasources (`operator/oculus_operator/templates/grafana_config.py`)

**Updated Loki datasource to use `loki-querier`**:

```yaml
# Before
- name: Loki
  type: loki
  access: proxy
  url: http://loki-query-frontend:3100

# After
- name: Loki
  type: loki
  access: proxy
  url: http://loki-querier:3100
```

## Technical Details

### Mimir Issue
- **Problem**: Querier couldn't find ingesters, returning "empty ring" errors
- **Root Cause**: Missing `ingester.ring` configuration in querier
- **Solution**: Added `MimirIngesterRefConfig` with ring configuration pointing to Consul

### Loki Issue
- **Problem 1**: Query-frontend/querier trying to use non-existent query-scheduler
- **Problem 2**: `replication_factor: 3` with only 1 ingester deployed
- **Root Causes**:
  - No query-scheduler deployed but components expecting it
  - Replication factor mismatch causing "too many unhealthy instances"
- **Solutions**:
  - Route directly to `loki-querier` bypassing query-frontend
  - Changed `replication_factor` from 3 to 1 to match deployment

## Architecture Changes

### Before
```
Grafana → Gateway → Mimir Query-Frontend → Querier (❌ empty ring)
Grafana → Gateway → Loki Query-Frontend (❌ waiting for scheduler)
```

### After
```
Grafana → Gateway → Mimir Query-Frontend → Querier (✅ finds ingesters)
Grafana → Gateway → Loki Querier (✅ direct access works)
```

## Deployment Considerations

### Current Configuration (Development)
- **Mimir**: `replication_factor: 1` (3 ingesters deployed - overprovisioned)
- **Loki**: `replication_factor: 1` (1 ingester deployed - correct)
- **Loki Query Path**: Direct to querier (query-scheduler not deployed)

### Production Recommendations
1. **Mimir**: Keep `replication_factor: 1` or increase to 3 with proper ingester count
2. **Loki**: 
   - Deploy query-scheduler component
   - Update routing to use query-frontend → scheduler → querier
   - Increase `replication_factor` to 3 with 3+ ingesters
3. **Gateway**: Update to use query-frontend once scheduler is deployed

## Testing Recommendations

After deploying updated operator code:

```bash
# Test Mimir queries
curl -H "X-Scope-OrgID: default" \
  http://gateway:8080/api/v1/metrics/labels

# Test Loki queries (via querier)
curl -H "X-Scope-OrgID: default" \
  http://gateway:8080/api/v1/logs/labels

# Verify Gateway routing
kubectl logs -n oculus-01 deployment/oculus-gateway --tail=50 | \
  grep -i "health check"
```

## Migration Path

For existing deployments:
1. Update Pydantic models (code changes)
2. Update templates (code changes)
3. Regenerate manifests
4. Apply ConfigMap updates
5. Restart affected components

For new deployments:
- All fixes will be included automatically

## Related Documentation

- `BUGFIX_MIMIR_EMPTY_RING.md` - Detailed Mimir fix documentation
- `BUGFIX_LOKI_UNAVAILABLE.md` - Detailed Loki fix documentation
- Both documents contain verification steps and impact analysis

