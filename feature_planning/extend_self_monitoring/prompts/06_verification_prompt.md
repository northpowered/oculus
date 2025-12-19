# Prompt 06: Verification and Testing

## Objective

Verify that the extended self-monitoring feature is working correctly by testing label propagation and Alloy discovery.

## Prerequisites

- Kubernetes cluster with Oculus operator deployed
- kubectl access to the cluster
- OculusPlatform CRD deployed

## Test 1: Verify Pod Labels

Deploy an OculusPlatform and check pod labels:

```bash
# Create test OculusPlatform
kubectl apply -f - <<EOF
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: oculus-test
spec:
  namespace: oculus-test
  storage:
    s3:
      endpoint: minio.oculus-test.svc.cluster.local:9000
      accessKeyId: minioadmin
      secretAccessKey: minioadmin
      forcePathStyle: true
  mimir:
    enabled: true
    replicas: 1
  loki:
    enabled: true
    replicas: 1
  selfMonitoring:
    enabled: true
EOF

# Wait for pods to be created
kubectl wait --for=condition=ready pod -l app.kubernetes.io/part-of=oculus -n oculus-test --timeout=300s

# Check Mimir labels
kubectl get pods -n oculus-test -l app=mimir -o jsonpath='{.items[0].metadata.labels}' | jq .

# Expected output should include:
# "oculus.io/cluster": "oculus-test"
# "oculus.io/component": "mimir"
# "oculus.io/role": "metrics"
```

## Test 2: Verify Alloy Configuration

Check the generated Alloy configuration:

```bash
# Get Alloy ConfigMap
kubectl get configmap oculus-self-monitoring-config -n oculus-test -o jsonpath='{.data.config\.river}'

# Should contain:
# - Header with "Cluster: oculus-test"
# - Relabeling rules for oculus_cluster, oculus_role, oculus_component
# - Static labels with oculus_cluster in log processing
```

## Test 3: Verify Metrics Labels

Port-forward to Alloy and check discovered targets:

```bash
# Port-forward to Alloy
kubectl port-forward -n oculus-test svc/oculus-self-monitoring 12345:12345 &

# Check targets
curl -s http://localhost:12345/api/v1/targets | jq '.data.activeTargets[] | {labels: .labels}'

# Each target should have:
# - oculus_cluster
# - oculus_role
# - oculus_component
```

## Test 4: Query Metrics by Label

If you have access to Grafana/Mimir:

```promql
# All metrics from the test cluster
{oculus_cluster="oculus-test"}

# Only metrics components
{oculus_role="metrics"}

# Specific component
{oculus_component="mimir", oculus_microservice="distributor"}
```

## Test 5: Query Logs by Label

If you have access to Grafana/Loki:

```logql
# All logs from the test cluster
{oculus_cluster="oculus-test"}

# Filter by role
{oculus_role="metrics"}

# Specific component logs
{oculus_component="mimir"}
```

## Cleanup

```bash
kubectl delete oculusplatform oculus-test
kubectl delete namespace oculus-test
```

## Common Issues

### Labels Not Present on Pods

1. Check operator logs for errors during resource generation
2. Verify component builder is receiving cluster_name
3. Check if get_base_labels() is being called correctly

### Alloy Not Discovering Components

1. Check Alloy config for correct relabeling rules
2. Verify pods have `app.kubernetes.io/part-of: oculus` label
3. Check RBAC - Alloy needs pod list/watch permissions

### Metrics Missing oculus_* Labels

1. Verify relabeling rules in Alloy config
2. Check that the label names match (underscores vs dots)
3. Verify the target is being scraped (check Alloy UI)

