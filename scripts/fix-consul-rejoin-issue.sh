#!/bin/bash
# Fix Consul "server rejoin age too old" issue by resetting cluster state
# This script safely resets Consul while preserving other components

set -e

NAMESPACE="${1:-oculus-01}"

echo "=========================================="
echo "Consul Cluster Reset for Namespace: $NAMESPACE"
echo "=========================================="
echo ""
echo "This will:"
echo "  1. Scale down Consul StatefulSet to 0"
echo "  2. Delete stale PVCs (cluster state data)"
echo "  3. Scale up Consul StatefulSet to 3"
echo "  4. Wait for Consul cluster to bootstrap"
echo "  5. Wait for dependent components (Loki/Mimir) to recover"
echo ""
read -p "Continue? (yes/no): " confirm
if [ "$confirm" != "yes" ]; then
    echo "Aborted."
    exit 1
fi

echo ""
echo "Step 1: Scaling down Consul StatefulSet..."
kubectl scale statefulset consul -n "$NAMESPACE" --replicas=0

echo "Waiting for Consul pods to terminate..."
kubectl wait --for=delete pod -l app=consul -n "$NAMESPACE" --timeout=120s || true

echo ""
echo "Step 2: Deleting stale Consul PVCs..."
kubectl delete pvc -n "$NAMESPACE" data-consul-0 data-consul-1 data-consul-2

echo ""
echo "Step 3: Scaling up Consul StatefulSet..."
kubectl scale statefulset consul -n "$NAMESPACE" --replicas=3

echo ""
echo "Step 4: Waiting for Consul pods to be ready..."
for i in 0 1 2; do
    echo "  Waiting for consul-$i..."
    kubectl wait --for=condition=ready pod/consul-$i -n "$NAMESPACE" --timeout=300s || {
        echo "WARNING: consul-$i did not become ready. Check logs with:"
        echo "  kubectl logs -n $NAMESPACE consul-$i --tail=50"
    }
done

echo ""
echo "Step 5: Checking Consul cluster health..."
sleep 10  # Give Consul time to form cluster

# Check if Consul is responding
consul_pod="consul-0"
kubectl exec -n "$NAMESPACE" "$consul_pod" -- consul members || {
    echo "WARNING: Could not query Consul cluster members. Checking logs..."
    kubectl logs -n "$NAMESPACE" "$consul_pod" --tail=30
}

echo ""
echo "Step 6: Monitoring dependent component recovery..."
echo "Watching Loki and Mimir pods (Ctrl+C to exit when stable)..."
kubectl get pods -n "$NAMESPACE" -l 'app in (loki,mimir)' -w

echo ""
echo "=========================================="
echo "Consul cluster reset complete!"
echo "=========================================="
echo ""
echo "To verify cluster health:"
echo "  kubectl exec -n $NAMESPACE consul-0 -- consul members"
echo ""
echo "To check component status:"
echo "  kubectl get pods -n $NAMESPACE"
echo ""

