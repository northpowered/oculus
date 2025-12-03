# Grafana Mimir Datasource Configuration

## Overview

Enhanced the Grafana Mimir datasource configuration to properly identify it as a Mimir-backed Prometheus datasource and ensure it always sends the tenant header.

## Changes Made

### 1. Added `prometheusType` Field

**File:** `operator/oculus_operator/configs/grafana/datasources.py`

Added `prometheusType` field to `GrafanaJsonDataConfig`:

```python
class GrafanaJsonDataConfig(BaseConfig):
    """Datasource jsonData configuration."""

    httpMethod: Optional[Literal["GET", "POST"]] = Field(default=None)
    maxLines: Optional[int] = Field(default=None)
    prometheusType: Optional[str] = Field(
        default=None,
        description="Prometheus implementation type (e.g., 'mimir', 'prometheus', 'thanos')"
    )
    # ... other fields
```

### 2. Configured Mimir Datasource

Set `prometheusType="mimir"` for the Mimir datasource:

```python
mimir_ds = GrafanaDatasourceConfig(
    name="Mimir",
    type="prometheus",
    access="proxy",
    url=mimir_url,
    isDefault=True,
    jsonData=GrafanaJsonDataConfig(
        httpMethod="POST",
        prometheusType="mimir",  # ← Identifies as Mimir
        httpHeaderName1="X-Scope-OrgID",  # ← Tenant header
        exemplarTraceIdDestinations=[...],
    ),
    secureJsonData=GrafanaSecureJsonDataConfig(
        httpHeaderValue1="default"  # ← Tenant value
    ),
)
```

### 3. Always Set Tenant Header for Mimir

**Behavior:**
- **Mimir datasource:** ALWAYS sends `X-Scope-OrgID: default` header
- **Loki/Tempo datasources:** Only send tenant headers when `multitenancy_enabled=True`

**Rationale:**
- Mimir requires tenant headers for proper multi-tenant operation
- Setting a default tenant ensures queries work even in single-tenant deployments
- Grafana can override the tenant value per dashboard/query if needed

## Configuration Output

### YAML Example

```yaml
apiVersion: 1
datasources:
- name: Mimir
  type: prometheus
  access: proxy
  url: http://oculus-gateway.oculus-01.svc.cluster.local:80
  isDefault: true
  jsonData:
    httpMethod: POST
    prometheusType: mimir           # ← Identifies Mimir
    httpHeaderName1: X-Scope-OrgID  # ← Tenant header name
    exemplarTraceIdDestinations:
    - name: traceID
      datasourceUid: tempo
      tags: []
  secureJsonData:
    httpHeaderValue1: default       # ← Tenant value
```

## Benefits

### 1. **Proper Mimir Identification**

Grafana can optimize queries for Mimir-specific features:
- Query sharding
- Query hints
- Better cardinality handling
- Mimir-specific UI hints

### 2. **Guaranteed Multi-Tenancy Support**

The tenant header is always present, ensuring:
- Queries work in multi-tenant deployments
- Tenant isolation is maintained
- No "missing tenant" errors

### 3. **Default Tenant**

Using `default` as the tenant value:
- Works for single-tenant deployments
- Provides a fallback for multi-tenant setups
- Can be overridden per dashboard using Grafana variables

## Testing

### Unit Tests

All tests pass, including:

1. **`test_mimir_datasource_settings`** - Verifies:
   - `prometheusType="mimir"` is set
   - `httpHeaderName1="X-Scope-OrgID"` is set
   - `httpHeaderValue1="default"` is set

2. **`test_multitenancy_headers`** - Verifies:
   - Mimir always has tenant header = "default"
   - Loki/Tempo use environment variable format when multitenancy enabled

3. **`test_multitenancy_disabled`** - Verifies:
   - Mimir STILL has tenant header even when multitenancy is disabled
   - Loki/Tempo do NOT have tenant headers when multitenancy is disabled

### Manual Verification

Run the following to verify the configuration:

```bash
cd /Users/northpowered/projects/oculus/operator
uv run python3 -c "
from oculus_operator.configs.grafana.datasources import GrafanaDatasourcesConfig

config = GrafanaDatasourcesConfig.for_namespace(
    namespace='oculus-01',
    multitenancy_enabled=False,
    use_gateway=True
)

print(config.to_yaml())
"
```

**Expected output:**
```yaml
jsonData:
  prometheusType: mimir
  httpHeaderName1: X-Scope-OrgID
secureJsonData:
  httpHeaderValue1: default
```

## Usage in OculusPlatform CRD

The configuration is automatically applied when deploying Grafana:

```yaml
apiVersion: oculus.io/v1alpha1
kind: OculusPlatform
metadata:
  name: oculus-platform
  namespace: oculus-01
spec:
  grafana:
    enabled: true
    # Grafana will automatically get Mimir datasource with:
    # - prometheusType: mimir
    # - X-Scope-OrgID: default
```

## Related Configuration

### Multitenancy

To use different tenants per datasource, set `multitenancy_enabled=True` in the spec:

```yaml
spec:
  multitenancy:
    enabled: true
    default_tenant: "my-tenant"  # Changes Mimir's tenant to "my-tenant"
```

### Gateway Routing

The tenant header works with both gateway and direct connections:

- **With gateway (default):** `url: http://oculus-gateway.oculus-01.svc.cluster.local:80`
- **Direct connection:** `url: http://mimir-query-frontend.oculus-01.svc.cluster.local:8080`

In both cases, the `X-Scope-OrgID: default` header is sent with every request.

## Files Modified

1. `operator/oculus_operator/configs/grafana/datasources.py` - Added prometheusType field and tenant header config
2. `operator/tests/test_configs/test_grafana_configs.py` - Updated tests for new behavior

## References

- [Grafana Prometheus Datasource - JSON Data](https://grafana.com/docs/grafana/latest/datasources/prometheus/#configure-the-data-source-with-provisioning)
- [Grafana Mimir - Multi-tenancy](https://grafana.com/docs/mimir/latest/references/http-api/#authentication)
- [Grafana Datasource Provisioning](https://grafana.com/docs/grafana/latest/administration/provisioning/#data-sources)

