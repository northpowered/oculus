#!/bin/bash

# Oculus Platform Deployment Script with MinIO
# This script deploys the Oculus observability platform with MinIO for local S3 storage

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "=========================================="
echo "Oculus Observability Platform Deployment"
echo "         (with MinIO for local S3)"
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

# Deploy MinIO first
echo "Step 1/7: Deploying MinIO (local S3 storage)..."
kubectl apply -k "$PROJECT_ROOT/k8s/minio/"
wait_for_pods "minio" "app=minio" 300

# Wait for MinIO buckets to be created
echo ""
echo "Waiting for MinIO buckets to be created..."
kubectl wait --for=condition=complete job/minio-create-buckets -n minio --timeout=120s || {
    echo "Warning: Bucket creation job may still be running"
    kubectl logs -n minio job/minio-create-buckets || true
}

# Deploy namespace
echo ""
echo "Step 2/7: Creating namespace..."
kubectl apply -f "$PROJECT_ROOT/k8s/namespace.yaml"

# Update secrets with MinIO credentials
echo ""
echo "Step 3/7: Configuring components for MinIO..."

# Update Mimir secret
kubectl create secret generic mimir-secret \
    --from-literal=S3_ACCESS_KEY_ID=minioadmin \
    --from-literal=S3_SECRET_ACCESS_KEY=minioadmin \
    --from-literal=S3_ENDPOINT=minio.oculus.svc.cluster.local:9000 \
    -n oculus \
    --dry-run=client -o yaml | kubectl apply -f -

# Update Loki secret
kubectl create secret generic loki-secret \
    --from-literal=S3_ACCESS_KEY_ID=minioadmin \
    --from-literal=S3_SECRET_ACCESS_KEY=minioadmin \
    --from-literal=S3_ENDPOINT=minio.oculus.svc.cluster.local:9000 \
    -n oculus \
    --dry-run=client -o yaml | kubectl apply -f -

# Update Tempo secret
kubectl create secret generic tempo-secret \
    --from-literal=S3_ACCESS_KEY_ID=minioadmin \
    --from-literal=S3_SECRET_ACCESS_KEY=minioadmin \
    --from-literal=S3_ENDPOINT=minio.oculus.svc.cluster.local:9000 \
    -n oculus \
    --dry-run=client -o yaml | kubectl apply -f -

# Update ConfigMaps for MinIO
echo ""
echo "Updating ConfigMaps for MinIO endpoints..."

# Update Mimir config
kubectl patch configmap mimir-config -n oculus --type merge -p '{
  "data": {
    "mimir.yaml": "target: all\n\nserver:\n  http_listen_port: 8080\n  grpc_listen_port: 9095\n  log_level: info\n\ndistributor:\n  pool:\n    health_check_ingesters: true\n  ring:\n    kvstore:\n      store: memberlist\n\ningester:\n  lifecycler:\n    ring:\n      kvstore:\n        store: memberlist\n      replication_factor: 3\n    num_tokens: 512\n    heartbeat_period: 5s\n    interface_names:\n      - eth0\n      - en0\n    final_sleep: 0s\n  max_chunk_age: 1h\n  chunk_idle_period: 1h\n  chunk_target_size: 1048576\n  max_chunk_age: 1h\n\nquerier:\n  query_timeout: 2m\n  engine:\n    timeout: 2m\n\nquery_scheduler:\n  max_outstanding_requests_per_tenant: 2048\n\nfrontend:\n  max_outstanding_per_tenant: 2048\n\ncompactor:\n  compaction_interval: 1h\n  retention_enabled: true\n  retention_delete_delay: 2h\n  retention_delete_worker_count: 150\n\nstore_gateway:\n  sharding_ring:\n    kvstore:\n      store: memberlist\n    replication_factor: 3\n\nmemberlist:\n  join_members:\n    - mimir-memberlist:7946\n  bind_port: 7946\n  advertise_port: 7946\n\nlimits:\n  ingestion_rate: 10000\n  ingestion_burst_size: 20000\n  max_global_series_per_user: 150000\n  max_global_series_per_metric: 20000\n  max_chunks_per_query: 2000000\n  max_query_length: 721h\n  max_query_parallelism: 32\n  max_query_series: 500\n  max_cache_freshness_per_query: 10m\n  split_queries_by_interval: 15m\n  per_stream_rate_limit: 3MB\n  per_stream_rate_limit_burst: 15MB\n  ingestion_tenant_shard_size: 0\n  max_global_metrics_with_metadata_per_user: 10000\n  max_global_metadata_per_metric: 100\n  ruler_max_rules_per_rule_group: 20\n  ruler_max_rule_groups_per_tenant: 70\n\ncommon:\n  storage:\n    backend: s3\n    s3:\n      endpoint: minio.minio.svc.cluster.local:9000\n      bucket_name: mimir-data\n      region: us-east-1\n      s3forcepathstyle: true\n\nauth_enabled: false\nmultitenancy_enabled: false\n"
  }
}' || echo "Note: You may need to manually update mimir-config ConfigMap"

# Deploy Mimir
echo ""
echo "Step 4/7: Deploying Grafana Mimir..."
kubectl apply -f "$PROJECT_ROOT/k8s/mimir/"
wait_for_pods "oculus" "app=mimir" 600

# Deploy Loki
echo ""
echo "Step 5/7: Deploying Grafana Loki..."
kubectl apply -f "$PROJECT_ROOT/k8s/loki/"
wait_for_pods "oculus" "app=loki" 600

# Deploy Tempo
echo ""
echo "Step 6/7: Deploying Grafana Tempo..."
kubectl apply -f "$PROJECT_ROOT/k8s/tempo/"
wait_for_pods "oculus" "app=tempo" 600

# Deploy Grafana
echo ""
echo "Step 7/7: Deploying Grafana..."
kubectl apply -f "$PROJECT_ROOT/k8s/grafana/"
wait_for_pods "oculus" "app=grafana" 300

echo ""
echo "=========================================="
echo "Deployment Complete!"
echo "=========================================="
echo ""
echo "MinIO Console:"
echo "  kubectl port-forward -n minio svc/minio 9001:9001"
echo "  Then open http://localhost:9001"
echo "  Credentials: minioadmin/minioadmin"
echo ""
echo "Grafana:"
echo "  kubectl port-forward -n oculus svc/grafana 3000:3000"
echo "  Then open http://localhost:3000 in your browser"
echo "  Default credentials: admin/admin"
echo ""
echo "To check the status of all components:"
echo "  kubectl get pods -n oculus"
echo "  kubectl get pods -n minio"
echo ""

