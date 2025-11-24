#!/bin/bash

# Oculus Platform Deployment Script - Microservices Mode with Consul
# This script deploys the Oculus observability platform in microservice mode

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "=========================================="
echo "Oculus Observability Platform Deployment"
echo "      (Microservices Mode with Consul)"
echo "=========================================="
echo ""

# Check if kubectl is available
if ! command -v kubectl &> /dev/null; then
    echo "Error: kubectl is not installed or not in PATH"
    exit 1
fi

# Function to wait for pods to be ready
wait_for_pods() {
    local namespace=$1
    local label=$2
    local timeout=${3:-300}
    
    echo "Waiting for pods with label $label in namespace $namespace to be ready..."
    kubectl wait --for=condition=ready pod \
        -l "$label" \
        -n "$namespace" \
        --timeout="${timeout}s" || {
        echo "Warning: Some pods may not be ready yet"
        kubectl get pods -n "$namespace" -l "$label"
    }
}

# Deploy Consul first (required for service discovery)
echo "Step 1/6: Deploying Consul (service discovery)..."
kubectl apply -k "$PROJECT_ROOT/k8s/consul/"
wait_for_pods "consul" "app=consul" 300

# Wait for Consul to be ready
echo ""
echo "Waiting for Consul cluster to be ready..."
sleep 10
kubectl exec -n oculus consul-0 -- consul members || {
    echo "Warning: Consul cluster may not be fully formed yet"
}

# Deploy namespace
echo ""
echo "Step 2/6: Creating namespace..."
kubectl apply -f "$PROJECT_ROOT/k8s/namespace.yaml"

# Deploy secrets (if using external S3)
echo ""
echo "Step 3/6: Deploying secrets..."
if [ -f "$PROJECT_ROOT/k8s/mimir/secret.yaml" ]; then
    kubectl apply -f "$PROJECT_ROOT/k8s/mimir/secret.yaml"
    kubectl apply -f "$PROJECT_ROOT/k8s/loki/secret.yaml"
    kubectl apply -f "$PROJECT_ROOT/k8s/tempo/secret.yaml"
else
    echo "Warning: Secrets not found. Please create them before deploying components."
fi

# Deploy Mimir microservices
echo ""
echo "Step 4/6: Deploying Grafana Mimir (microservices mode)..."
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/rbac.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/distributor-configmap.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/ingester-configmap.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/querier-configmap.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/query-frontend-configmap.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/store-gateway-configmap.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/compactor-configmap.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/distributor-deployment.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/distributor-service.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/ingester-statefulset.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/ingester-service.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/querier-deployment.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/querier-service.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/query-frontend-deployment.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/query-frontend-service.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/store-gateway-statefulset.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/store-gateway-service.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/compactor-statefulset.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/compactor-service.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/microservices-service.yaml"
wait_for_pods "oculus" "app=mimir" 600

# Deploy Loki microservices
echo ""
echo "Step 5/6: Deploying Grafana Loki (microservices mode)..."
kubectl apply -f "$PROJECT_ROOT/k8s/loki/rbac.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/loki/distributor-configmap.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/loki/ingester-configmap.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/loki/querier-configmap.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/loki/query-frontend-configmap.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/loki/compactor-configmap.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/loki/distributor-deployment.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/loki/distributor-service.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/loki/ingester-statefulset.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/loki/ingester-service.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/loki/querier-deployment.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/loki/querier-service.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/loki/query-frontend-deployment.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/loki/query-frontend-service.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/loki/compactor-statefulset.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/loki/compactor-service.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/loki/microservices-service.yaml"
wait_for_pods "oculus" "app=loki" 600

# Deploy Tempo microservices
echo ""
echo "Step 6/6: Deploying Grafana Tempo (microservices mode)..."
kubectl apply -f "$PROJECT_ROOT/k8s/tempo/rbac.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/tempo/distributor-configmap.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/tempo/ingester-configmap.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/tempo/querier-configmap.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/tempo/compactor-configmap.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/tempo/distributor-deployment.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/tempo/distributor-service.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/tempo/ingester-statefulset.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/tempo/ingester-service.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/tempo/querier-deployment.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/tempo/querier-service.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/tempo/compactor-statefulset.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/tempo/compactor-service.yaml"
kubectl apply -f "$PROJECT_ROOT/k8s/tempo/microservices-service.yaml"
wait_for_pods "oculus" "app=tempo" 600

# Deploy Grafana
echo ""
echo "Deploying Grafana..."
kubectl apply -f "$PROJECT_ROOT/k8s/grafana/"
wait_for_pods "oculus" "app=grafana" 300

echo ""
echo "=========================================="
echo "Deployment Complete!"
echo "=========================================="
echo ""
echo "Consul UI:"
echo "  kubectl port-forward -n oculus svc/consul-ui 8500:8500"
echo "  Then open http://localhost:8500"
echo ""
echo "Grafana:"
echo "  kubectl port-forward -n oculus svc/grafana 3000:3000"
echo "  Then open http://localhost:3000 in your browser"
echo "  Default credentials: admin/admin"
echo ""
echo "To check the status of all components:"
echo "  kubectl get pods -n oculus"
echo "  kubectl get pods -n oculus -l app=consul"
echo ""
echo "Microservices deployed:"
echo "  Mimir: distributor, ingester, querier, query-frontend, store-gateway, compactor"
echo "  Loki: distributor, ingester, querier, query-frontend, compactor"
echo "  Tempo: distributor, ingester, querier, compactor"
echo ""

