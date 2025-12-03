# Quick Action: Deploy Self-Monitoring Fix

## Problem Identified

✅ **Code is fixed** - All tests passing (58/58)  
❌ **Operator not updated** - Pod running old code from 118m ago  
❌ **Alloy not deployed** - No self-monitoring resources in cluster

## Solution: Rebuild and Redeploy Operator

### Quick Commands

```bash
# Navigate to operator directory
cd /Users/northpowered/projects/oculus/operator

# Build new operator image (includes our self-monitoring fix)
make build

# If using remote registry, push it
make build-push

# Restart the operator to pick up new code
kubectl rollout restart deployment -n oculus-operator oculus-operator

# Watch the reconciliation happen
kubectl logs -n oculus-operator deployment/oculus-operator -f
```

### What to Look For in Logs

After restart, you should see:

```
🚀 Starting resource generation for namespace: oculus-01
...
🔍 Building Self-Monitoring (Alloy)...
  ✅ Built 6 Self-Monitoring resources
...
✨ Total resources built: XX
```

### Verify Alloy Deployment

```bash
# Check self-monitoring resources
kubectl get all -n oculus-01 -l app.kubernetes.io/name=self-monitoring

# Expected output:
# NAME                                          READY   STATUS    RESTARTS   AGE
# pod/oculus-self-monitoring-xxxxxxxxxx-xxxxx   1/1     Running   0          xxs
#
# NAME                                 TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)     AGE
# service/oculus-self-monitoring       ClusterIP   10.x.x.x        <none>        12345/TCP   xxs
#
# NAME                                     READY   UP-TO-DATE   AVAILABLE   AGE
# deployment.apps/oculus-self-monitoring   1/1     1            1           xxs
```

### Check Alloy Pod

```bash
# View Alloy pod logs
kubectl logs -n oculus-01 -l app.kubernetes.io/name=self-monitoring

# Should show:
# - Alloy starting
# - Configuration loaded
# - Targets discovered
# - Scraping metrics
# - Forwarding to Mimir/Loki
```

### Verify River Configuration

```bash
# View the generated River config
kubectl get configmap oculus-self-monitoring-config -n oculus-01 -o yaml
```

## Alternative: Force Rebuild Without Cache

If the build doesn't pick up changes:

```bash
cd /Users/northpowered/projects/oculus/operator

# Force rebuild without cache
docker build -t northpowered/oculus-operator:latest . --no-cache

# If pushed to registry
docker push northpowered/oculus-operator:latest

# Delete the old pod to force pull new image
kubectl delete pod -n oculus-operator -l app=oculus-operator
```

## Troubleshooting

### If Resources Still Don't Appear

1. **Check operator logs for errors:**
   ```bash
   kubectl logs -n oculus-operator deployment/oculus-operator --tail=100
   ```

2. **Check if AlloyBuilder is registered:**
   ```bash
   kubectl logs -n oculus-operator deployment/oculus-operator | grep -i alloy
   ```

3. **Verify the CR was reconciled:**
   ```bash
   kubectl get oculusplatform oculus-local -n oculus-operator -o json | jq '.status'
   ```

### If Gateway is Disabled

Self-monitoring requires Gateway. Check:

```bash
kubectl get oculusplatform oculus-local -n oculus-operator -o jsonpath='{.spec.gateway.enabled}'
```

Should return: `true`

## Expected Timeline

1. **Build:** 2-5 minutes
2. **Push:** 1-2 minutes (if using remote registry)
3. **Restart:** 10-30 seconds
4. **Reconciliation:** 10-30 seconds
5. **Alloy ready:** 10-20 seconds

**Total:** ~5-10 minutes from start to finish

## Success Criteria

✅ Operator pod restarted with new image  
✅ Operator logs show self-monitoring build  
✅ 6 self-monitoring resources created  
✅ Alloy pod running in oculus-01 namespace  
✅ Alloy discovering targets  
✅ Metrics flowing to Mimir  
✅ Logs flowing to Loki  

---

**Ready to Deploy?** Run:

```bash
cd /Users/northpowered/projects/oculus/operator && make build && kubectl rollout restart deployment -n oculus-operator oculus-operator
```

Then watch:

```bash
kubectl logs -n oculus-operator deployment/oculus-operator -f
```

