# Deployment Investigation: Why Alloy Agent Isn't Created

## Investigation Summary

**Date:** December 1, 2025  
**Issue:** Alloy self-monitoring agent not deploying despite code fix  
**Root Cause:** Operator pod running old code, needs rebuild and restart

## Findings

### 1. OculusPlatform CR Status

```bash
kubectl get oculusplatform -A
```

**Result:**
- CR exists: `oculus-local` in namespace `oculus-operator`
- Target namespace: `oculus-01`
- Created: 3d10h ago
- Last updated: 118m ago

### 2. CR Configuration

```bash
kubectl get oculusplatform oculus-local -n oculus-operator -o yaml
```

**Key Finding:** ✅ No `selfMonitoring` field in spec
- This is expected and should work with our fix
- Our `@model_validator` should default it to enabled

### 3. Operator Pod Status

```bash
kubectl get pods -n oculus-operator
```

**Result:**
- Pod name: `oculus-operator-78c9f45795-f7dnc`
- Status: Running
- Age: **118m** (started 2 hours ago, BEFORE our code changes)
- Image: `northpowered/oculus-operator:latest`

**Problem:** The pod is running old code that doesn't include our fixes!

### 4. Alloy Resources Check

```bash
kubectl get all,serviceaccount,role,rolebinding,configmap \
  -n oculus-01 -l app.kubernetes.io/name=self-monitoring
```

**Result:** ❌ No resources found
- No ServiceAccount
- No Role/RoleBinding
- No ConfigMap
- No Deployment
- No Service

### 5. Operator Logs

```bash
kubectl logs -n oculus-operator deployment/oculus-operator --tail=50
```

**Result:**
- Only status timer logs
- NO build/reconciliation logs
- NO self-monitoring/alloy logs
- Indicates the operator hasn't reconciled the CR with new code

## Root Cause Analysis

The Alloy agent isn't being created because:

1. ✅ **Code changes are correct** (tested locally with 58/58 tests passing)
2. ✅ **Fix is implemented** (`@model_validator` for defaults)
3. ❌ **Operator pod is running OLD CODE** (started 118m ago)
4. ❌ **Docker image hasn't been rebuilt** with the new changes
5. ❌ **CR hasn't been reconciled** with the new operator code

## Solution Steps

### Option 1: Rebuild and Redeploy Operator (Recommended)

This ensures the new code is deployed:

```bash
# 1. Build new operator image
cd /Users/northpowered/projects/oculus/operator
docker build -t northpowered/oculus-operator:latest .

# 2. Push to registry (if using remote registry)
docker push northpowered/oculus-operator:latest

# 3. Restart operator deployment
kubectl rollout restart deployment -n oculus-operator oculus-operator

# 4. Watch reconciliation
kubectl logs -n oculus-operator deployment/oculus-operator -f
```

### Option 2: Quick Test (Local Development)

If using local development mode:

```bash
# 1. Delete the old operator pod
kubectl delete pod -n oculus-operator -l app=oculus-operator

# 2. Trigger reconciliation by updating the CR
kubectl annotate oculusplatform oculus-local \
  -n oculus-operator \
  reconcile-trigger="$(date +%s)" \
  --overwrite

# 3. Watch logs
kubectl logs -n oculus-operator deployment/oculus-operator -f
```

### Option 3: Force Reconciliation

Trigger a reconciliation without rebuilding:

```bash
# Add/update an annotation to trigger kopf reconciliation
kubectl patch oculusplatform oculus-local \
  -n oculus-operator \
  --type merge \
  -p '{"metadata":{"annotations":{"force-reconcile":"'$(date +%s)'"}}}'
```

**Note:** This won't work if the operator code is old!

## Verification Steps

After rebuilding and restarting the operator, verify:

### 1. Check Operator Logs

```bash
kubectl logs -n oculus-operator deployment/oculus-operator -f
```

Look for:
```
🚀 Starting resource generation for namespace: oculus-01
...
🔍 Building Self-Monitoring (Alloy)...
  ✅ Built 6 Self-Monitoring resources
```

### 2. Check Alloy Resources

```bash
# Check all self-monitoring resources
kubectl get all -n oculus-01 -l app.kubernetes.io/name=self-monitoring

# Should show:
# - deployment.apps/oculus-self-monitoring
# - service/oculus-self-monitoring
# - pod/oculus-self-monitoring-xxxxx
```

### 3. Check Alloy Pod

```bash
kubectl get pods -n oculus-01 -l app.kubernetes.io/name=self-monitoring

# Should show:
# NAME                                      READY   STATUS    RESTARTS   AGE
# oculus-self-monitoring-xxxxxxxxxx-xxxxx   1/1     Running   0          xxs
```

### 4. Check Alloy Logs

```bash
kubectl logs -n oculus-01 deployment/oculus-self-monitoring
```

Should show Alloy starting and discovering targets.

### 5. Check ConfigMap

```bash
kubectl get configmap oculus-self-monitoring-config -n oculus-01 -o yaml
```

Should contain the River configuration.

## Expected Resources After Fix

Once the operator is redeployed with new code, these resources should be created:

### In Namespace: oculus-01

1. **ServiceAccount:** `oculus-self-monitoring`
2. **Role:** `oculus-self-monitoring` (namespace-scoped)
3. **RoleBinding:** `oculus-self-monitoring`
4. **ConfigMap:** `oculus-self-monitoring-config` (contains River config)
5. **Deployment:** `oculus-self-monitoring` (1 replica by default)
6. **Service:** `oculus-self-monitoring` (port 12345)

### Labels

All resources will have:
```yaml
labels:
  app.kubernetes.io/name: self-monitoring
  app.kubernetes.io/component: alloy
  app.kubernetes.io/part-of: oculus
  app.kubernetes.io/managed-by: oculus-operator
```

## Timeline

1. **3d10h ago:** OculusPlatform CR created
2. **118m ago:** Operator pod started (with OLD code)
3. **Now:** Code changes made, operator NOT yet updated
4. **Next:** Rebuild operator image and restart

## Checklist for Deployment

- [ ] Rebuild operator Docker image
- [ ] Push image to registry (if needed)
- [ ] Restart operator deployment
- [ ] Watch operator logs for reconciliation
- [ ] Verify self-monitoring resources created
- [ ] Check Alloy pod is running
- [ ] Verify Alloy is discovering targets
- [ ] Confirm metrics/logs are flowing

## Additional Notes

### Why the Fix Works

Our `@model_validator` fix ensures that when the CR is parsed without a `selfMonitoring` field:

```python
@model_validator(mode='after')
def set_self_monitoring_defaults(self) -> 'OculusSpec':
    """Set default self_monitoring if not provided."""
    if self.self_monitoring is None:
        self.self_monitoring = SelfMonitoringConfig(enabled=True)
    return self
```

This creates a `SelfMonitoringConfig` object with `enabled=True`, so:
- `AlloyBuilder._is_enabled()` returns `True`
- `AlloyBuilder.build_all()` generates resources
- Resources are applied to the cluster

### Why It's Not Working Yet

The operator pod in the cluster is running code from 118 minutes ago (before our changes). It needs to be rebuilt and restarted to pick up the new model validator.

## Recommended Action

**Rebuild and redeploy the operator immediately:**

```bash
cd /Users/northpowered/projects/oculus
make operator-deploy
```

Or manually:

```bash
cd /Users/northpowered/projects/oculus/operator
docker build -t northpowered/oculus-operator:latest .
docker push northpowered/oculus-operator:latest
kubectl rollout restart deployment -n oculus-operator oculus-operator
```

---

**Status:** 🔴 **AWAITING OPERATOR REDEPLOY**  
**Code Status:** ✅ Fixed and tested  
**Cluster Status:** ❌ Running old code  
**Action Required:** Rebuild and restart operator

