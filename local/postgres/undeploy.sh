#!/bin/bash

# Undeploy PostgreSQL and pgAdmin from local development environment

set -e

NAMESPACE="dev-postgres"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "🗑️  Removing deployments..."

echo "Deleting PostgreSQL and pgAdmin resources..."
kubectl delete -f "${SCRIPT_DIR}/pgadmin.yaml" -n ${NAMESPACE} --ignore-not-found=true
kubectl delete -f "${SCRIPT_DIR}/postgres.yaml" -n ${NAMESPACE} --ignore-not-found=true

echo ""
read -p "⚠️  Do you want to delete the namespace '${NAMESPACE}' and all PVCs? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Deleting namespace ${NAMESPACE}..."
    kubectl delete namespace ${NAMESPACE} --timeout=60s
    echo "✅ Namespace deleted"
else
    echo "ℹ️  Namespace preserved. To delete manually:"
    echo "   kubectl delete namespace ${NAMESPACE}"
fi

echo ""
echo "✅ Cleanup complete!"

