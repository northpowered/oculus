# Tenant

Complete API reference for the `Tenant` custom resource.

## Overview

The `Tenant` resource defines a tenant for multi-tenancy isolation in Oculus. Tenants provide logical data separation and resource quotas for different teams, environments, or customers.

## Resource Definition

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: tenant-production
  namespace: default
spec:
  tenantId: production
  description: Production environment tenant
  limits:
    ingestionRate: 100000
    maxSeries: 500000
  labels:
    environment: production
  annotations:
    contact: team@example.com
status:
  phase: Active
  createdAt: "2024-11-26T10:00:00Z"
  lastUpdated: "2024-11-26T10:00:00Z"
```

## Specification Fields

### spec.tenantId

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | **Yes** |
| Constraints | 1-63 characters, alphanumeric + hyphens/underscores |

**Description**: Unique identifier for the tenant. This ID is used in the tenant header (`X-Scope-OrgID`) when sending data.

**Validation Rules**:
- Length: 1-63 characters
- Allowed characters: `a-z`, `A-Z`, `0-9`, `-`, `_`
- Cannot start or end with special characters

**Examples**:

```yaml
# Good tenant IDs
tenantId: production
tenantId: team-platform
tenantId: customer_acme
tenantId: env-prod-us-east-1

# Bad tenant IDs
tenantId: ""                    # Too short
tenantId: "production@company"  # Invalid character
tenantId: "a" * 64              # Too long
```

---

### spec.description

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |
| Default | `""` |

**Description**: Human-readable description of the tenant's purpose.

**Examples**:

```yaml
description: Production environment tenant
description: Development team workspace
description: Customer ACME Corp observability data
```

---

### spec.limits

| Property | Value |
|----------|-------|
| Type | `object` |
| Required | No |
| Default | `{}` |

**Description**: Resource limits for the tenant to control usage and costs.

#### spec.limits.ingestionRate

| Property | Value |
|----------|-------|
| Type | `integer` |
| Required | No |
| Unit | Samples per second |

**Description**: Maximum ingestion rate for metrics (samples per second).

**Examples**:

```yaml
limits:
  ingestionRate: 10000   # 10K samples/sec
  ingestionRate: 100000  # 100K samples/sec
  ingestionRate: 1000000 # 1M samples/sec
```

**Behavior When Exceeded**:
- New data is rejected with HTTP 429 (Too Many Requests)
- Existing data continues to be queryable
- Operator logs the limit violation
- Metrics counter incremented: `mimir_distributor_samples_discarded_total{reason="rate_limited"}`

#### spec.limits.maxSeries

| Property | Value |
|----------|-------|
| Type | `integer` |
| Required | No |
| Unit | Active series count |

**Description**: Maximum number of active time series the tenant can have.

**Examples**:

```yaml
limits:
  maxSeries: 50000    # Small tenant
  maxSeries: 500000   # Medium tenant
  maxSeries: 5000000  # Large tenant
```

**Behavior When Exceeded**:
- New series are rejected
- Existing series continue to work
- Alert should be configured to notify operations team

---

### spec.labels

| Property | Value |
|----------|-------|
| Type | `object` (map[string]string) |
| Required | No |
| Default | `{}` |

**Description**: Labels applied to the tenant resource for organization and selection.

**Examples**:

```yaml
labels:
  environment: production
  team: platform
  cost-center: engineering
  priority: critical
```

**Use Cases**:
- **Organization**: Group tenants by team, environment, customer
- **Selection**: Query tenants with kubectl labels
- **Automation**: Trigger automation based on labels
- **Cost Tracking**: Tag for billing and cost allocation

---

### spec.annotations

| Property | Value |
|----------|-------|
| Type | `object` (map[string]string) |
| Required | No |
| Default | `{}` |

**Description**: Annotations for storing metadata about the tenant.

**Examples**:

```yaml
annotations:
  contact: platform-team@example.com
  slack-channel: "#team-platform"
  pagerduty-service: "PXXXXXX"
  documentation: "https://wiki.company.com/tenants/production"
  created-by: "john.doe@example.com"
```

**Common Annotations**:
- Contact information
- External tool IDs (PagerDuty, Slack, etc.)
- Documentation links
- Creation metadata
- Custom business metadata

---

## Status Subresource

The status subresource is managed by the operator and reflects the current state of the tenant.

### status.phase

| Property | Value |
|----------|-------|
| Type | `string` |
| Possible Values | `Pending`, `Active`, `Error` |

**Description**: Current phase of the tenant.

| Phase | Description |
|-------|-------------|
| `Pending` | Tenant created, being processed |
| `Active` | Tenant active and accepting data |
| `Error` | Error occurred during tenant processing |

---

### status.createdAt

| Property | Value |
|----------|-------|
| Type | `string` |
| Format | ISO 8601 timestamp |

**Description**: Timestamp when the tenant was created.

**Example**: `"2024-11-26T10:00:00Z"`

---

### status.lastUpdated

| Property | Value |
|----------|-------|
| Type | `string` |
| Format | ISO 8601 timestamp |

**Description**: Timestamp when the tenant was last updated.

**Example**: `"2024-11-26T15:30:00Z"`

---

### status.message

| Property | Value |
|----------|-------|
| Type | `string` |
| Required | No |

**Description**: Human-readable status message providing additional context.

**Examples**:
- `"Tenant active and accepting data"`
- `"Tenant created successfully"`
- `"Error: ingestion rate limit exceeded"`

---

### status.observedGeneration

| Property | Value |
|----------|-------|
| Type | `integer` |
| Default | `0` |

**Description**: The generation of the spec that was last processed by the operator. Used to detect when spec changes haven't been processed yet.

---

## Complete Examples

### Minimal Tenant

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: simple
  namespace: default
spec:
  tenantId: simple
  description: Simple tenant with no limits
```

### Production Tenant

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: production
  namespace: default
spec:
  tenantId: production
  description: Production environment tenant
  
  limits:
    ingestionRate: 100000   # 100K samples/sec
    maxSeries: 500000       # 500K active series
  
  labels:
    environment: production
    team: platform
    priority: critical
    cost-center: engineering
  
  annotations:
    contact: platform-team@example.com
    slack-channel: "#platform-alerts"
    pagerduty-service: "P123456"
    documentation: "https://wiki.company.com/tenants/production"
```

### Development Tenant

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: development
  namespace: default
spec:
  tenantId: dev
  description: Development environment tenant
  
  limits:
    ingestionRate: 5000     # 5K samples/sec
    maxSeries: 20000        # 20K active series
  
  labels:
    environment: development
    team: platform
    priority: low
```

### Team Tenant

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: team-backend
  namespace: default
spec:
  tenantId: team-backend
  description: Backend team tenant
  
  limits:
    ingestionRate: 25000
    maxSeries: 100000
  
  labels:
    team: backend
    cost-center: engineering
  
  annotations:
    contact: backend-team@example.com
    lead: alice@example.com
```

### Customer Tenant

```yaml
apiVersion: oculus.io/v1
kind: Tenant
metadata:
  name: customer-acme
  namespace: default
spec:
  tenantId: customer_acme_corp
  description: Acme Corp customer tenant
  
  limits:
    ingestionRate: 50000
    maxSeries: 200000
  
  labels:
    customer: acme-corp
    plan: enterprise
    region: us-east-1
  
  annotations:
    customer-id: "CUST-12345"
    contract-end: "2025-12-31"
    support-tier: "premium"
```

## Field Reference Table

Quick reference for all fields:

| Field | Type | Required | Default | Constraints |
|-------|------|----------|---------|-------------|
| `spec.tenantId` | string | Yes | - | 1-63 chars, alphanumeric + -_ |
| `spec.description` | string | No | `""` | - |
| `spec.limits.ingestionRate` | integer | No | - | samples/sec |
| `spec.limits.maxSeries` | integer | No | - | active series count |
| `spec.labels` | map[string]string | No | `{}` | Kubernetes labels |
| `spec.annotations` | map[string]string | No | `{}` | Kubernetes annotations |

## Validation Rules

### Creation Validation

The operator validates tenants before creation:

```yaml
# ✅ Valid
spec:
  tenantId: production

# ❌ Invalid - missing required field
spec:
  description: "Missing tenant ID"

# ❌ Invalid - tenant ID too long
spec:
  tenantId: "this-is-a-very-long-tenant-id-that-exceeds-the-maximum-allowed-length-of-sixty-three-characters"

# ❌ Invalid - invalid characters
spec:
  tenantId: "production@company"
```

### Update Validation

Tenant ID cannot be changed after creation:

```bash
# This will fail
kubectl patch tenant production -p '{"spec":{"tenantId":"new-id"}}'
# Error: tenantId is immutable
```

## kubectl Operations

### Create Tenant

```bash
kubectl apply -f tenant.yaml
```

### List Tenants

```bash
# All tenants
kubectl get tenants

# In specific namespace
kubectl get tenants -n my-namespace

# All namespaces
kubectl get tenants -A

# With labels
kubectl get tenants -l environment=production
```

### Describe Tenant

```bash
kubectl describe tenant production
```

### Get Tenant YAML

```bash
kubectl get tenant production -o yaml
```

### Update Tenant

```bash
# Edit interactively
kubectl edit tenant production

# Or apply updated YAML
kubectl apply -f tenant-updated.yaml

# Patch specific fields
kubectl patch tenant production --type=merge -p '{
  "spec": {
    "limits": {
      "ingestionRate": 150000
    }
  }
}'
```

### Delete Tenant

```bash
kubectl delete tenant production
```

!!! warning "Data Preservation"
    Deleting a tenant resource does **not** delete the tenant's data from storage.
    Data remains in S3 until cleaned up via lifecycle policies or manual deletion.

## Using Tenants

### Send Data with Tenant

All data ingestion requires the tenant header:

```bash
# Metrics
curl -X POST http://gateway.oculus.svc/prometheus/api/v1/push \
  -H "X-Scope-OrgID: production" \
  -d @metrics.pb

# Logs
curl -X POST http://gateway.oculus.svc/loki/api/v1/push \
  -H "X-Scope-OrgID: production" \
  -d @logs.json
```

### Query Data by Tenant

```bash
# Query metrics for tenant
curl -G http://gateway.oculus.svc/prometheus/api/v1/query \
  -H "X-Scope-OrgID: production" \
  --data-urlencode 'query=up'

# Query logs for tenant
curl -G http://gateway.oculus.svc/loki/api/v1/query \
  -H "X-Scope-OrgID: production" \
  --data-urlencode 'query={job="api"}'
```

## Monitoring Tenants

### Tenant Metrics

```promql
# Ingestion rate by tenant
sum by (tenant) (rate(mimir_distributor_samples_in_total[5m]))

# Active series by tenant
sum by (tenant) (mimir_ingester_active_series)

# Storage usage by tenant
sum by (tenant) (mimir_ingester_tsdb_storage_blocks_bytes)
```

### Check Tenant Status

```bash
# Get tenant status
kubectl get tenant production -o jsonpath='{.status.phase}'

# Get all tenant statuses
kubectl get tenants -o custom-columns=NAME:.metadata.name,TENANT-ID:.spec.tenantId,PHASE:.status.phase
```

## Best Practices

### Naming

- Use descriptive tenant IDs: `production`, `team-backend`, not `tenant1`
- Follow consistent naming convention across organization
- Include environment/team/customer in ID for clarity

### Limits

- Start with conservative limits
- Monitor actual usage
- Adjust limits based on metrics
- Set alerts for approaching limits

### Organization

- Use labels for grouping (environment, team, customer)
- Use annotations for metadata (contacts, links, IDs)
- Document tenant purpose in description
- Maintain tenant inventory

## Next Steps

- :material-eye: [OculusPlatform Reference](oculusplatform.md) - Platform API
- :material-account-multiple: [Multitenancy Guide](../user-guide/multitenancy.md) - Usage guide
- :material-gate: [Gateway Configuration](../user-guide/components/gateway.md) - Routing and headers

