# Deploying and Verifying the "Empty Ring" Fix

## Summary of Changes

Fixed the "Validation failed - empty ring" error by:
1. Adding memberlist port (7946) to Mimir container ports
2. Creating headless services for all Mimir StatefulSets (ingester, store-gateway, compactor)

## Deployment Steps

### 1. Build and Push Updated Operator Image

```bash
cd /Users/northpowered/projects/oculus/operator

# Build image
docker build -t oculus-operator:latest .

# Tag and push to your registry
docker tag oculus-operator:latest <your-registry>/oculus-operator:latest
docker push <your-registry>/oculus-operator:latest
```

### 2. Update Operator Deployment

```bash
# Restart the operator to pick up new code
kubectl rollout restart deployment oculus-operator -n oculus-system

# Wait for rollout
kubectl rollout status deployment oculus-operator -n oculus-system
```

### 3. Delete Old Mimir Resources

Since we're changing StatefulSet serviceName and adding new services, we need to recreate the Mimir components:

```bash
# Delete existing Mimir StatefulSets and Services
kubectl delete statefulset -n oculus-01 mimir-ingester mimir-store-gateway mimir-compactor
kubectl delete svc -n oculus-01 mimir-ingester mimir-store-gateway mimir-compactor

# The operator will automatically recreate them with the new configuration
```

### 4. Wait for Pods to be Ready

```bash
# Watch pods come up
kubectl get pods -n oculus-01 -w | grep mimir

# Wait until all mimir pods show 1/1 Running
```

## Verification Steps

### 1. Check Headless Services Exist

```bash
kubectl get svc -n oculus-01 | grep headless
```

**Expected output:**
```
mimir-compactor-headless        ClusterIP   None            <none>        8080/TCP,9095/TCP,7946/TCP   1m
mimir-ingester-headless         ClusterIP   None            <none>        8080/TCP,9095/TCP,7946/TCP   1m
mimir-store-gateway-headless    ClusterIP   None            <none>        8080/TCP,9095/TCP,7946/TCP   1m
```

### 2. Verify Memberlist Port is Open

```bash
kubectl exec -n oculus-01 mimir-ingester-0 -- netstat -tuln | grep 7946
```

**Expected output:**
```
tcp6       0      0 :::7946                 :::*                    LISTEN
```

### 3. Check Memberlist Cluster Formation

```bash
# Check ingester logs for successful memberlist join
kubectl logs -n oculus-01 mimir-ingester-0 | grep -E "memberlist|ring|ACTIVE"

# Should see logs like:
# - "memberlist: joined cluster"
# - "instance added to ring"
# - "ingester is ACTIVE in the ring"
```

### 4. Verify Ring is Populated

```bash
# Query the ingester ring
kubectl exec -n oculus-01 mimir-ingester-0 -- wget -qO- http://localhost:8080/ring
```

**Expected output should include:**
- Ingester instances listed
- State: ACTIVE
- Non-zero token count

### 5. Check Store-Gateway Ring

```bash
kubectl logs -n oculus-01 mimir-store-gateway-0 | grep -E "ring|ACTIVE"
```

**Expected logs:**
```
store-gateway is JOINING in the ring
waiting until store-gateway ring topology is stable
store-gateway is ACTIVE in the ring
```

### 6. Test Grafana Connection

1. Open Grafana UI
2. Navigate to: **Configuration > Data Sources > Mimir**
3. Click **Save & Test**

**Expected result:** ✅ "Data source is working"

### 7. Test Query Execution

In Grafana Explore:
1. Select **Mimir** datasource
2. Enter query: `up`
3. Run query

**Expected result:** Results should load without "empty ring" error

## Troubleshooting

### If Headless Services Don't Appear

```bash
# Check operator logs
kubectl logs -n oculus-system deployment/oculus-operator --tail=50

# Look for errors creating services
```

### If Pods Can't Resolve Headless Service DNS

```bash
# Test DNS resolution from inside pod
kubectl exec -n oculus-01 mimir-ingester-0 -- nslookup mimir-ingester-0.mimir-ingester-headless.oculus-01.svc.cluster.local

# Should return pod IP address
```

### If Memberlist Still Fails

```bash
# Check if port 7946 is blocked by network policy
kubectl get networkpolicies -n oculus-01

# Check if port is exposed in pod
kubectl get pod -n oculus-01 mimir-ingester-0 -o jsonpath='{.spec.containers[0].ports}' | jq .
```

### If Ring Still Empty

```bash
# Check all component logs
kubectl logs -n oculus-01 mimir-ingester-0 --tail=100
kubectl logs -n oculus-01 mimir-distributor-<pod-name> --tail=100
kubectl logs -n oculus-01 mimir-querier-<pod-name> --tail=100

# Look for:
# - "ring doesn't exist in KV store yet" (should disappear after startup)
# - "instance added to ring"
# - "ACTIVE in the ring"
```

## Expected Timeline

- Pod creation: ~30 seconds
- Memberlist cluster formation: ~10 seconds
- Ring population: ~30 seconds
- Store-gateway ACTIVE: ~60 seconds (waits for ring stability)
- **Total time: ~2-3 minutes** from deployment to fully operational

## Success Criteria

✅ All checks pass:
1. Headless services exist
2. Memberlist port (7946) is listening
3. Memberlist cluster formed successfully
4. Ring shows ACTIVE instances
5. Grafana datasource connection works
6. Grafana queries return results without "empty ring" error

## Rollback Procedure

If issues persist:

```bash
# Revert to previous operator version
kubectl set image deployment/oculus-operator -n oculus-system oculus-operator=<previous-image>

# Delete and recreate Mimir components
kubectl delete statefulset -n oculus-01 mimir-ingester mimir-store-gateway mimir-compactor
kubectl delete svc -n oculus-01 mimir-ingester mimir-store-gateway mimir-compactor mimir-ingester-headless mimir-store-gateway-headless mimir-compactor-headless

# Wait for operator to recreate with old config
```

