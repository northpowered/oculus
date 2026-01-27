#!/bin/bash

# Oculus Platform Undeployment Script
# This script removes the Oculus observability platform from a Kubernetes cluster

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "=========================================="
echo "Oculus Observability Platform Removal"
echo "=========================================="
echo ""

# Check if kubectl is available
if ! command -v kubectl &> /dev/null; then
    echo "Error: kubectl is not installed or not in PATH"
    exit 1
fi

# Confirmation
read -p "Are you sure you want to remove the Oculus platform? This will delete all data! (yes/no): " confirm
if [ "$confirm" != "yes" ]; then
    echo "Aborted."
    exit 0
fi

# Remove components
echo "Removing Grafana..."
kubectl delete -f "$PROJECT_ROOT/k8s/grafana/" --ignore-not-found=true || true

echo "Removing Tempo..."
kubectl delete -f "$PROJECT_ROOT/k8s/tempo/" --ignore-not-found=true || true

echo "Removing Loki..."
kubectl delete -f "$PROJECT_ROOT/k8s/loki/" --ignore-not-found=true || true

echo "Removing Mimir..."
kubectl delete -f "$PROJECT_ROOT/k8s/mimir/" --ignore-not-found=true || true

echo "Removing storage classes..."
kubectl delete -f "$PROJECT_ROOT/k8s/storage/" --ignore-not-found=true || true

echo "Removing namespace..."
kubectl delete namespace oculus --ignore-not-found=true || true

echo ""
echo "=========================================="
echo "Removal Complete!"
echo "=========================================="
echo ""
echo "Note: Persistent volumes may still exist."
echo "To remove them, delete the PVCs manually:"
echo "  kubectl get pvc -n oculus"
echo "  kubectl delete pvc <pvc-name> -n oculus"
echo ""

