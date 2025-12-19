# Prompt 05: Testing and Validation

## Objective

Verify that the replication factor fix works correctly across all components with different replica counts.

## Unit Tests

### Run Existing Tests

```bash
# Test all config models
pytest operator/tests/test_configs/ -v

# Test specific components
pytest operator/tests/test_configs/test_loki_configs.py -v
pytest operator/tests/test_configs/test_mimir_configs.py -v
```

### Expected Results

All tests should pass with the following behavior:
- Default `replication_factor` = 3 (when no explicit replicas parameter passed)
- Custom `replication_factor` = replica count (when passed explicitly)

## Integration Testing

### Test Scenario 1: Default Configuration (replicas=3)

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-test
spec:
  namespace: oculus-test
  loki:
    enabled: true
    replicas: 3  # Default
  mimir:
    enabled: true
    replicas: 3  # Default
```

**Expected**: All configs should have `replication_factor: 3`

### Test Scenario 2: Single Replica (replicas=1)

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-dev
spec:
  namespace: oculus-dev
  loki:
    enabled: true
    replicas: 1  # Dev environment
  mimir:
    enabled: true
    replicas: 1
```

**Expected**: All configs should have `replication_factor: 1`

### Test Scenario 3: High Availability (replicas=5)

```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-prod
spec:
  namespace: oculus-prod
  loki:
    enabled: true
    replicas: 5  # Production HA
  mimir:
    enabled: true
    replicas: 5
```

**Expected**: All configs should have `replication_factor: 5`

## Verification Steps

### 1. Check Generated ConfigMaps

```bash
# Deploy test configuration
kubectl apply -f examples/tests/oculus-platform.yaml

# Check Loki configs
kubectl get configmap -n oculus-test loki-distributor-config -o yaml | grep replication_factor
kubectl get configmap -n oculus-test loki-ingester-config -o yaml | grep replication_factor
kubectl get configmap -n oculus-test loki-querier-config -o yaml | grep replication_factor
kubectl get configmap -n oculus-test loki-query-frontend-config -o yaml | grep replication_factor
kubectl get configmap -n oculus-test loki-compactor-config -o yaml | grep replication_factor

# Check Mimir configs
kubectl get configmap -n oculus-test mimir-distributor-config -o yaml | grep replication_factor
kubectl get configmap -n oculus-test mimir-ingester-config -o yaml | grep replication_factor
kubectl get configmap -n oculus-test mimir-querier-config -o yaml | grep replication_factor
```

### 2. Verify Ring Membership

After deployment, check that all replicas register correctly:

```bash
# Check Loki ring
kubectl exec -n oculus-test loki-ingester-0 -- wget -q -O- http://localhost:3100/ring | grep -E "tokens|replication_factor"

# Check Mimir ring
kubectl exec -n oculus-test mimir-ingester-0 -- wget -q -O- http://localhost:8080/ingester/ring | grep -E "tokens|replication_factor"
```

Expected: Number of registered instances should match replica count.

### 3. Test Data Replication

```bash
# Push test data
curl -X POST http://gateway.oculus-test.svc.cluster.local/loki/api/v1/push \
  -H "Content-Type: application/json" \
  -d '{"streams": [{"stream": {"job": "test"}, "values": [["1234567890000000000", "test log"]]}]}'

# Query from different instances
for i in 0 1 2; do
  kubectl exec -n oculus-test loki-ingester-$i -- \
    wget -q -O- "http://localhost:3100/loki/api/v1/query?query={job=\"test\"}"
done
```

Expected: Data should be replicated across RF instances.

## Performance Testing

### Test Replica Count Impact

Test with different replica counts and measure:
- Write throughput
- Query latency
- Storage overhead
- Network bandwidth

## Rollback Plan

If issues are found:

1. **Immediate**: Set `replicas: 1` in CRD to revert to single-replica behavior
2. **Code rollback**: Revert commits and redeploy operator
3. **Data recovery**: RF changes don't affect existing data, only new writes

## Known Limitations

1. **Changing RF requires restart**: Existing pods need to restart to pick up new configuration
2. **Data resharding**: Changing RF may cause data resharding in the ring
3. **Minimum RF**: No enforcement of minimum RF for production (e.g., RF >= 3)
4. **RF vs Replicas**: RF should typically be <= replicas for optimal distribution

## Success Criteria

- [ ] All unit tests pass
- [ ] Generated configs contain correct `replication_factor` values
- [ ] Ring membership shows correct number of instances
- [ ] Data replication works as expected
- [ ] Performance is acceptable across all replica counts
- [ ] Documentation is updated

