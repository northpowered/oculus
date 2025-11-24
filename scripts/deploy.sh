#!/bin/bash

# Oculus Platform Deployment Script
# This script deploys the Oculus observability platform to a Kubernetes cluster

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "=========================================="
echo "Oculus Observability Platform Deployment"
echo "=========================================="
echo ""

# Check if kubectl is available
if ! command -v kubectl &> /dev/null; then
    echo "Error: kubectl is not installed or not in PATH"
    exit 1
fi

# Check if kustomize is available (optional)
USE_KUSTOMIZE=false
if command -v kustomize &> /dev/null; then
    USE_KUSTOMIZE=true
    echo "✓ kustomize found"
else
    echo "⚠ kustomize not found, will use kubectl apply directly"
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

# Deploy namespace
echo "Step 1/6: Creating namespace..."
kubectl apply -f "$PROJECT_ROOT/k8s/namespace.yaml"

# Deploy storage
echo ""
echo "Step 2/6: Deploying storage classes..."
kubectl apply -f "$PROJECT_ROOT/k8s/storage/storage-class.yaml"

# Deploy Mimir
echo ""
echo "Step 3/6: Deploying Grafana Mimir..."
if [ "$USE_KUSTOMIZE" = true ]; then
    kubectl apply -k "$PROJECT_ROOT/k8s/mimir/"
else
    kubectl apply -f "$PROJECT_ROOT/k8s/mimir/"
fi
wait_for_pods "oculus" "app=mimir" 600

# Deploy Loki
echo ""
echo "Step 4/6: Deploying Grafana Loki..."
if [ "$USE_KUSTOMIZE" = true ]; then
    kubectl apply -k "$PROJECT_ROOT/k8s/loki/"
else
    kubectl apply -f "$PROJECT_ROOT/k8s/loki/"
fi
wait_for_pods "oculus" "app=loki" 600

# Deploy Tempo
echo ""
echo "Step 5/6: Deploying Grafana Tempo..."
if [ "$USE_KUSTOMIZE" = true ]; then
    kubectl apply -k "$PROJECT_ROOT/k8s/tempo/"
else
    kubectl apply -f "$PROJECT_ROOT/k8s/tempo/"
fi
wait_for_pods "oculus" "app=tempo" 600

# Deploy Grafana
echo ""
echo "Step 6/6: Deploying Grafana..."
if [ "$USE_KUSTOMIZE" = true ]; then
    kubectl apply -k "$PROJECT_ROOT/k8s/grafana/"
else
    kubectl apply -f "$PROJECT_ROOT/k8s/grafana/"
fi
wait_for_pods "oculus" "app=grafana" 300

echo ""
echo "=========================================="
echo "Deployment Complete!"
echo "=========================================="
echo ""
echo "To access Grafana, run:"
echo "  kubectl port-forward -n oculus svc/grafana 3000:3000"
echo ""
echo "Then open http://localhost:3000 in your browser"
echo "Default credentials: admin/admin"
echo ""
echo "To check the status of all components:"
echo "  kubectl get pods -n oculus"
echo ""

