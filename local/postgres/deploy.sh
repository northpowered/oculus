#!/bin/bash

# Deploy PostgreSQL and pgAdmin for local development
# This script deploys PostgreSQL 16 using direct manifests and pgAdmin with Helm

set -e

NAMESPACE="dev-postgres"
PGADMIN_RELEASE="pgadmin-dev"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "📦 Creating namespace: ${NAMESPACE}"
kubectl create namespace ${NAMESPACE} --dry-run=client -o yaml | kubectl apply -f -

echo ""
echo "🐘 Deploying PostgreSQL 16..."
kubectl apply -f "${SCRIPT_DIR}/postgres.yaml" -n ${NAMESPACE}

echo "⏳ Waiting for PostgreSQL to be ready..."
kubectl wait --for=condition=ready pod -l app=postgresql -n ${NAMESPACE} --timeout=300s

echo ""
echo "🖥️  Deploying pgAdmin..."
kubectl apply -f "${SCRIPT_DIR}/pgadmin.yaml" -n ${NAMESPACE}

echo "⏳ Waiting for pgAdmin to be ready..."
kubectl wait --for=condition=ready pod -l app=pgadmin -n ${NAMESPACE} --timeout=300s

echo ""
echo "✅ Deployment complete!"
echo ""
echo "📋 Connection Details:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "PostgreSQL:"
echo "  Host: postgresql.${NAMESPACE}.svc.cluster.local"
echo "  Port: 5432"
echo "  Database: postgres"
echo "  Username: admin"
echo "  Password: password"
echo "  Postgres User: postgres"
echo "  Postgres Password: password"
echo ""
echo "pgAdmin:"
echo "  URL: http://pgadmin.localhost"
echo "  Email: admin@admin.com"
echo "  Password: password"
echo ""
echo "📝 To connect from outside the cluster:"
echo "  kubectl port-forward -n ${NAMESPACE} svc/postgresql 5432:5432"
echo ""
echo "🔍 To check status:"
echo "  kubectl get all -n ${NAMESPACE}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

