# Agent Prompt: Fix Memberlist Go Template Syntax

## Context

Multiple Mimir components (Querier, Store Gateway) are failing to start because the memberlist configuration contains invalid Go template syntax that cannot be parsed as valid YAML.

## Current Error

**Querier & Store Gateway**:
```
error loading config from /etc/mimir/mimir.yaml: Error parsing config file: can't unmarshal common config: yaml: invalid map key: map[string]interface {}{".Env.HOSTNAME":interface {}(nil)}
```

## Objective

Replace invalid Go template syntax `{{ .Env.HOSTNAME }}` with proper environment variable syntax `${HOSTNAME}` in all Mimir component configurations that use memberlist.

## File to Modify

`operator/oculus_operator/templates/mimir_config.py`

## Problem Analysis

### What's Wrong

The current configuration uses:
```yaml
memberlist:
  node_name: {{ .Env.HOSTNAME }}
```

**Why this fails**:
1. `{{` is interpreted by YAML parser as the start of a flow mapping (dict/map)
2. `.Env.HOSTNAME` is not valid YAML key syntax
3. This is **Go template syntax**, not environment variable syntax
4. The ConfigMap contains this **literally**, it's not being processed as a template

### Correct Syntax

According to [Mimir documentation on environment variables](https://grafana.com/docs/mimir/latest/configure/about-configurations/#use-environment-variables-in-the-configuration):

When using `-config.expand-env=true` (which we are), environment variables should be referenced as:
- `${VAR_NAME}` - Standard syntax (recommended)
- `$VAR_NAME` - Short syntax
- `${VAR_NAME:-default}` - With default value

**Correct configuration**:
```yaml
memberlist:
  node_name: ${HOSTNAME}
```

This will be expanded **at runtime** by Mimir when it loads the config.

### Alternative: Use randomize_node_name

If hostname is not critical:
```yaml
memberlist:
  node_name: mimir-querier  # Static prefix
  randomize_node_name: true  # Mimir adds random suffix
```

## Implementation Steps

### Step 1: Identify All Affected Components

Search for all uses of `{{ .Env.HOSTNAME }}` in `mimir_config.py`:

```bash
grep -n "{{ .Env.HOSTNAME }}" /Users/northpowered/projects/oculus/operator/oculus_operator/templates/mimir_config.py
```

**Expected components**:
- MimirQuerierConfig
- MimirStoreGatewayConfig
- MimirIngesterConfig (if it has memberlist)
- MimirCompactorConfig (if it has memberlist)

### Step 2: Fix Each Component

For each component configuration class, find the memberlist block and replace:

**Before** (Invalid):
```python
memberlist:
  node_name: {{ .Env.HOSTNAME }}
  randomize_node_name: false
```

**After** (Fixed - Option 1: Environment Variable):
```python
memberlist:
  node_name: ${{HOSTNAME}}
  randomize_node_name: false
```

**After** (Fixed - Option 2: Randomized Name - Simpler):
```python
memberlist:
  node_name: mimir-{microservice}  # e.g., "mimir-querier"
  randomize_node_name: true
```

**Recommendation**: Use **Option 2** (randomized name) because:
- Simpler - no environment variable needed
- More reliable - doesn't depend on HOSTNAME being set
- Sufficient for memberlist functionality
- Aligns with how Distributor and Query Frontend work (they're running successfully)

### Step 3: Implement Fix in Code

#### Example Fix for Querier:

Locate `MimirQuerierConfig.render()` method and find the memberlist section:

```python
# Memberlist for distributed operations
memberlist:
  node_name: ${{HOSTNAME}}  # Changed from {{ .Env.HOSTNAME }}
  randomize_node_name: false
  abort_if_cluster_join_fails: false
  bind_addr:
    - 0.0.0.0
  bind_port: 7946
  join_members:
    - consul.{namespace}.svc.cluster.local:7946
```

Or use the simpler approach:

```python
# Memberlist for distributed operations
memberlist:
  node_name: mimir-querier
  randomize_node_name: true  # Let Mimir add unique suffix
  abort_if_cluster_join_fails: false
  bind_addr:
    - 0.0.0.0
  bind_port: 7946
  join_members:
    - consul.{namespace}.svc.cluster.local:7946
```

#### Apply Same Fix to All Components

Repeat for:
- `MimirStoreGatewayConfig`
- `MimirIngesterConfig` (if has memberlist)
- `MimirCompactorConfig` (if has memberlist)

### Step 4: Verify Distributor/Query Frontend Config

Check why these components are working:

```bash
kubectl -n oculus-01 get configmap mimir-distributor-config -o yaml | grep -A 10 "memberlist"
```

They likely either:
- Don't have the problematic `{{ .Env.HOSTNAME }}` syntax
- Use `randomize_node_name: true`
- Use a different approach

**Learn from what's working!**

### Step 5: Rebuild and Deploy

```bash
# Rebuild operator
cd /Users/northpowered/projects/oculus/operator
make build

# Delete old ConfigMaps
kubectl -n oculus-01 delete configmap mimir-querier-config
kubectl -n oculus-01 delete configmap mimir-store-gateway-config
kubectl -n oculus-01 delete configmap mimir-ingester-config  # Will also need ingester fix

# Restart operator
kubectl -n oculus-operator delete pod -l app=oculus-operator

# Wait for operator
sleep 15

# Trigger reconciliation
kubectl -n oculus-operator annotate oculusplatforms.oculus.io oculus-local \
  force-reconcile="$(date +%s)" --overwrite

# Delete pods to pick up new config
kubectl -n oculus-01 delete pod -l microservice=querier,component=mimir
kubectl -n oculus-01 delete pod mimir-store-gateway-0
```

### Step 6: Verify the Fix

```bash
# Wait for pods to restart
sleep 20

# Check pod status
kubectl -n oculus-01 get pods | grep -E "mimir-(querier|store-gateway)"

# Check for parse errors
kubectl -n oculus-01 logs -l microservice=querier,component=mimir --tail=30 | grep -i "error\|parse"
kubectl -n oculus-01 logs mimir-store-gateway-0 --tail=30 | grep -i "error\|parse"

# Check for successful startup
kubectl -n oculus-01 logs -l microservice=querier,component=mimir --tail=30 | grep "Application started"
kubectl -n oculus-01 logs mimir-store-gateway-0 --tail=30 | grep "Application started"
```

## Expected Success Output

**Querier logs**:
```
level=info msg="Starting application" version="(version=2.15.0, ...)"
level=info msg="server listening on addresses" http=[::]:8080 grpc=[::]:9095
level=info msg=starting module=querier-service
level=info msg="Application started"
```

**Store Gateway logs**:
```
level=info msg="Starting application" version="(version=2.15.0, ...)"
level=info msg="server listening on addresses" http=[::]:8080 grpc=[::]:9095
level=info msg=starting module=store-gateway
level=info msg="Application started"
```

**No errors about**:
- `invalid map key`
- `can't unmarshal`
- `.Env.HOSTNAME`

## Verification Checklist

- [ ] All instances of `{{ .Env.HOSTNAME }}` replaced
- [ ] No YAML parse errors in querier logs
- [ ] No YAML parse errors in store gateway logs
- [ ] Querier pod status is `Running`
- [ ] Store gateway pod status is `Running`
- [ ] Querier logs show "Application started"
- [ ] Store gateway logs show "Application started"
- [ ] Query frontend shows queriers connected (within 30s)

## Verification Commands

```bash
# Comprehensive check
echo "=== POD STATUS ===" && \
kubectl -n oculus-01 get pods | grep -E "mimir-(querier|store-gateway)" && \
echo -e "\n=== QUERIER LOGS ===" && \
kubectl -n oculus-01 logs -l microservice=querier,component=mimir --tail=20 && \
echo -e "\n=== STORE GATEWAY LOGS ===" && \
kubectl -n oculus-01 logs mimir-store-gateway-0 --tail=20
```

## Troubleshooting

### If still getting parse errors

1. **Verify ConfigMap was regenerated**:
   ```bash
   kubectl -n oculus-01 get configmap mimir-querier-config -o yaml | grep -A 5 "memberlist:"
   ```
   
   Should show:
   ```yaml
   memberlist:
     node_name: ${HOSTNAME}  # or mimir-querier
   ```
   
   Should NOT show:
   ```yaml
   memberlist:
     node_name: {{ .Env.HOSTNAME }}  # Old, broken syntax
   ```

2. **Check Python f-string escaping**:
   In the Python code, if using `$`, you may need to escape it:
   ```python
   config = f"""
   memberlist:
     node_name: ${{HOSTNAME}}  # Double {{ to escape in f-string
   """
   ```

3. **Verify operator image updated**:
   ```bash
   kubectl -n oculus-operator exec -it $(kubectl -n oculus-operator get pod -l app=oculus-operator -o name) -- \
     grep -A 5 "memberlist:" /app/oculus_operator/templates/mimir_config.py
   ```

### If environment variable not expanding

If using `${HOSTNAME}` but it's not being expanded:

1. **Verify `-config.expand-env=true` flag** in container args
2. **Check if HOSTNAME env var is set** in container:
   ```bash
   kubectl -n oculus-01 exec mimir-querier-xxx -- env | grep HOSTNAME
   ```
3. **Consider using randomize_node_name instead** (simpler)

## Related Documentation

- [Mimir Configuration: Environment Variables](https://grafana.com/docs/mimir/latest/configure/about-configurations/#use-environment-variables-in-the-configuration)
- [Mimir Memberlist Configuration](https://grafana.com/docs/mimir/latest/configure/configuration-parameters/#memberlist)
- [Python f-string escaping](https://docs.python.org/3/reference/lexical_analysis.html#f-strings)

## Next Steps

After this fix is verified and both Querier and Store Gateway are running, proceed to:
- [`02_fix_ingester_tsdb.md`](./02_fix_ingester_tsdb.md) - Fix ingester TSDB configuration

