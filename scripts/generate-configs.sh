#!/bin/bash

# Generate component-specific ConfigMaps from central configuration
# This script reads oculus-config.yaml and generates component ConfigMaps

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
CONFIG_FILE="$PROJECT_ROOT/config/oculus-config.yaml"

if [ ! -f "$CONFIG_FILE" ]; then
    echo "Error: Configuration file not found: $CONFIG_FILE"
    exit 1
fi

# Check if yq is available
if ! command -v yq &> /dev/null; then
    echo "Error: yq is required but not installed."
    echo "Install it from: https://github.com/mikefarah/yq"
    exit 1
fi

# Component to generate (optional, if not provided, generate all)
COMPONENT=${1:-all}

echo "Generating ConfigMaps from central configuration..."
echo ""

# Read common settings
NAMESPACE=$(yq eval '.platform.namespace' "$CONFIG_FILE")
MULTITENANCY_ENABLED=$(yq eval '.multitenancy.enabled' "$CONFIG_FILE")
AUTH_ENABLED=$(yq eval '.multitenancy.auth_enabled' "$CONFIG_FILE")
TENANT_HEADER=$(yq eval '.multitenancy.tenant_header' "$CONFIG_FILE")
DEFAULT_TENANT=$(yq eval '.multitenancy.default_tenant' "$CONFIG_FILE")

S3_ENDPOINT=$(yq eval '.storage.s3.endpoint' "$CONFIG_FILE")
S3_REGION=$(yq eval '.storage.s3.region' "$CONFIG_FILE")
S3_FORCE_PATH_STYLE=$(yq eval '.storage.s3.force_path_style' "$CONFIG_FILE")

generate_mimir_config() {
    echo "Generating Mimir configuration..."
    
    BUCKET=$(yq eval '.storage.s3.buckets.mimir' "$CONFIG_FILE")
    REPLICAS=$(yq eval '.components.mimir.replicas' "$CONFIG_FILE")
    
    cat > "$PROJECT_ROOT/k8s/mimir/configmap.yaml" <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: mimir-config
  namespace: ${NAMESPACE}
data:
  mimir.yaml: |
    target: all
    
    server:
      http_listen_port: 8080
      grpc_listen_port: 9095
      log_level: info
    
    distributor:
      pool:
        health_check_ingesters: true
      ring:
        kvstore:
          store: memberlist
    
    ingester:
      lifecycler:
        ring:
          kvstore:
            store: memberlist
          replication_factor: ${REPLICAS}
        num_tokens: 512
        heartbeat_period: 5s
        interface_names:
          - eth0
          - en0
        final_sleep: 0s
      max_chunk_age: 1h
      chunk_idle_period: 1h
      chunk_target_size: 1048576
    
    querier:
      query_timeout: 2m
      engine:
        timeout: 2m
    
    query_scheduler:
      max_outstanding_requests_per_tenant: 2048
    
    frontend:
      max_outstanding_per_tenant: 2048
    
    compactor:
      compaction_interval: $(yq eval '.components.mimir.compaction.interval' "$CONFIG_FILE")
      retention_enabled: $(yq eval '.components.mimir.retention.enabled' "$CONFIG_FILE")
      retention_delete_delay: $(yq eval '.components.mimir.compaction.retention_delete_delay' "$CONFIG_FILE")
      retention_delete_worker_count: $(yq eval '.components.mimir.compaction.retention_delete_worker_count' "$CONFIG_FILE")
    
    store_gateway:
      sharding_ring:
        kvstore:
          store: memberlist
        replication_factor: ${REPLICAS}
    
    memberlist:
      join_members:
        - mimir-memberlist:7946
      bind_port: 7946
      advertise_port: 7946
    
    limits:
      ingestion_rate: $(yq eval '.components.mimir.limits.ingestion_rate' "$CONFIG_FILE")
      ingestion_burst_size: $(yq eval '.components.mimir.limits.ingestion_burst_size' "$CONFIG_FILE")
      max_global_series_per_user: $(yq eval '.components.mimir.limits.max_global_series_per_user' "$CONFIG_FILE")
      max_global_series_per_metric: $(yq eval '.components.mimir.limits.max_global_series_per_metric' "$CONFIG_FILE")
      max_chunks_per_query: $(yq eval '.components.mimir.limits.max_chunks_per_query' "$CONFIG_FILE")
      max_query_length: $(yq eval '.components.mimir.limits.max_query_length' "$CONFIG_FILE")
      max_query_parallelism: $(yq eval '.components.mimir.limits.max_query_parallelism' "$CONFIG_FILE")
      max_query_series: $(yq eval '.components.mimir.limits.max_query_series' "$CONFIG_FILE")
      max_cache_freshness_per_query: $(yq eval '.components.mimir.limits.max_cache_freshness_per_query' "$CONFIG_FILE")
      split_queries_by_interval: $(yq eval '.components.mimir.limits.split_queries_by_interval' "$CONFIG_FILE")
      per_stream_rate_limit: $(yq eval '.components.mimir.limits.per_stream_rate_limit' "$CONFIG_FILE")
      per_stream_rate_limit_burst: $(yq eval '.components.mimir.limits.per_stream_rate_limit_burst' "$CONFIG_FILE")
      ingestion_tenant_shard_size: $(yq eval '.components.mimir.limits.ingestion_tenant_shard_size' "$CONFIG_FILE")
      max_global_metrics_with_metadata_per_user: $(yq eval '.components.mimir.limits.max_global_metrics_with_metadata_per_user' "$CONFIG_FILE")
      max_global_metadata_per_metric: $(yq eval '.components.mimir.limits.max_global_metadata_per_metric' "$CONFIG_FILE")
      ruler_max_rules_per_rule_group: $(yq eval '.components.mimir.limits.ruler_max_rules_per_rule_group' "$CONFIG_FILE")
      ruler_max_rule_groups_per_tenant: $(yq eval '.components.mimir.limits.ruler_max_rule_groups_per_tenant' "$CONFIG_FILE")
    
    common:
      storage:
        backend: s3
        s3:
          endpoint: ${S3_ENDPOINT}
          bucket_name: ${BUCKET}
          region: ${S3_REGION}
          s3forcepathstyle: ${S3_FORCE_PATH_STYLE}
    
    # Multi-tenancy
    auth_enabled: ${AUTH_ENABLED}
    multitenancy_enabled: ${MULTITENANCY_ENABLED}
    
    # Authentication middleware
    server:
      http_tls_config:
        cert_file: ""
        key_file: ""
      grpc_tls_config:
        cert_file: ""
        key_file: ""
EOF
    echo "✓ Mimir configuration generated"
}

generate_loki_config() {
    echo "Generating Loki configuration..."
    
    BUCKET=$(yq eval '.storage.s3.buckets.loki' "$CONFIG_FILE")
    REPLICAS=$(yq eval '.components.loki.replicas' "$CONFIG_FILE")
    
    cat > "$PROJECT_ROOT/k8s/loki/configmap.yaml" <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: loki-config
  namespace: ${NAMESPACE}
data:
  loki.yaml: |
    auth_enabled: ${AUTH_ENABLED}
    multitenancy_enabled: ${MULTITENANCY_ENABLED}
    
    server:
      http_listen_port: 3100
      grpc_listen_port: 9096
      log_level: info
    
    common:
      path_prefix: /loki
      storage:
        filesystem:
          chunks_directory: /loki/chunks
          rules_directory: /loki/rules
      replication_factor: ${REPLICAS}
      ring:
        instance_addr: 127.0.0.1
        kvstore:
          store: memberlist
    
    schema_config:
      configs:
        - from: 2020-10-24
          store: tsdb
          object_store: s3
          schema: v13
          index:
            prefix: index_
            period: 24h
    
    storage_config:
      tsdb_shipper:
        active_index_directory: /loki/tsdb-index
        cache_location: /loki/tsdb-cache
        cache_ttl: 24h
        query_ready_num_days: 7
      filesystem:
        directory: /loki/chunks
      s3:
        endpoint: ${S3_ENDPOINT}
        bucketnames: ${BUCKET}
        region: ${S3_REGION}
        s3forcepathstyle: ${S3_FORCE_PATH_STYLE}
    
    limits_config:
      reject_old_samples: $(yq eval '.components.loki.limits.reject_old_samples' "$CONFIG_FILE")
      reject_old_samples_max_age: $(yq eval '.components.loki.limits.reject_old_samples_max_age' "$CONFIG_FILE")
      ingestion_rate_mb: $(yq eval '.components.loki.limits.ingestion_rate_mb' "$CONFIG_FILE")
      ingestion_burst_size_mb: $(yq eval '.components.loki.limits.ingestion_burst_size_mb' "$CONFIG_FILE")
      per_stream_rate_limit: $(yq eval '.components.loki.limits.per_stream_rate_limit' "$CONFIG_FILE")
      per_stream_rate_limit_burst: $(yq eval '.components.loki.limits.per_stream_rate_limit_burst' "$CONFIG_FILE")
      max_query_length: $(yq eval '.components.loki.limits.max_query_length' "$CONFIG_FILE")
      max_query_parallelism: $(yq eval '.components.loki.limits.max_query_parallelism' "$CONFIG_FILE")
      max_streams_per_user: $(yq eval '.components.loki.limits.max_streams_per_user' "$CONFIG_FILE")
      max_line_size: $(yq eval '.components.loki.limits.max_line_size' "$CONFIG_FILE")
      max_query_series: $(yq eval '.components.loki.limits.max_query_series' "$CONFIG_FILE")
    
    compactor:
      working_directory: /loki/compactor
      shared_store: s3
      compaction_interval: $(yq eval '.components.loki.compaction.interval' "$CONFIG_FILE")
      retention_enabled: $(yq eval '.components.loki.retention.enabled' "$CONFIG_FILE")
      retention_delete_delay: $(yq eval '.components.loki.compaction.retention_delete_delay' "$CONFIG_FILE")
      retention_delete_worker_count: $(yq eval '.components.loki.compaction.retention_delete_worker_count' "$CONFIG_FILE")
    
    memberlist:
      join_members:
        - loki-memberlist:7946
      bind_port: 7946
      advertise_port: 7946
EOF
    echo "✓ Loki configuration generated"
}

generate_tempo_config() {
    echo "Generating Tempo configuration..."
    
    BUCKET=$(yq eval '.storage.s3.buckets.tempo' "$CONFIG_FILE")
    
    cat > "$PROJECT_ROOT/k8s/tempo/configmap.yaml" <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: tempo-config
  namespace: ${NAMESPACE}
data:
  tempo.yaml: |
    server:
      http_listen_port: 3200
      grpc_listen_port: 9095
      log_level: info
    
    distributor:
      receivers:
        otlp:
          protocols:
            grpc:
              endpoint: 0.0.0.0:4317
            http:
              endpoint: 0.0.0.0:4318
        jaeger:
          protocols:
            thrift_http:
              endpoint: 0.0.0.0:14268
            grpc:
              endpoint: 0.0.0.0:14250
        zipkin:
          endpoint: 0.0.0.0:9411
    
    ingester:
      max_block_duration: $(yq eval '.components.tempo.ingester.max_block_duration' "$CONFIG_FILE")
      max_block_bytes: $(yq eval '.components.tempo.ingester.max_block_bytes' "$CONFIG_FILE")
      trace_idle_period: $(yq eval '.components.tempo.ingester.trace_idle_period' "$CONFIG_FILE")
      flush_check_period: $(yq eval '.components.tempo.ingester.flush_check_period' "$CONFIG_FILE")
    
    compactor:
      compaction:
        block_retention: $(yq eval '.components.tempo.retention.block_retention' "$CONFIG_FILE")
        compacted_block_retention: $(yq eval '.components.tempo.retention.compacted_block_retention' "$CONFIG_FILE")
        retention_concurrency: $(yq eval '.components.tempo.compaction.retention_concurrency' "$CONFIG_FILE")
        max_compaction_objects: $(yq eval '.components.tempo.compaction.max_compaction_objects' "$CONFIG_FILE")
        max_block_bytes: $(yq eval '.components.tempo.compaction.max_block_bytes' "$CONFIG_FILE")
    
    querier:
      max_concurrent_queries: $(yq eval '.components.tempo.querier.max_concurrent_queries' "$CONFIG_FILE")
      query_timeout: $(yq eval '.components.tempo.querier.query_timeout' "$CONFIG_FILE")
    
    storage:
      trace:
        backend: s3
        s3:
          bucket: ${BUCKET}
          endpoint: ${S3_ENDPOINT}
          region: ${S3_REGION}
        pool:
          max_workers: 100
          queue_depth: 10000
        block:
          bloom_filter_false_positive: .05
          index_downsample_bytes: 1000000
          encoding: zstd
        wal:
          path: /var/tempo/wal
          truncate_frequency: 1h
    
    metrics_generator:
      registry:
        external_labels:
          source: tempo
          cluster: $(yq eval '.platform.cluster' "$CONFIG_FILE")
      storage:
        path: /var/tempo/generator/wal
        remote_write:
          - url: http://mimir:8080/api/v1/push
            send_exemplars: true
    
    # Multi-tenancy: Tempo uses tenant ID from headers
    # Tenant ID is extracted from the ${TENANT_HEADER} header
EOF
    echo "✓ Tempo configuration generated"
}

# Generate configurations
case "$COMPONENT" in
    mimir)
        generate_mimir_config
        ;;
    loki)
        generate_loki_config
        ;;
    tempo)
        generate_tempo_config
        ;;
    all)
        generate_mimir_config
        generate_loki_config
        generate_tempo_config
        echo ""
        echo "All configurations generated successfully!"
        ;;
    *)
        echo "Error: Unknown component: $COMPONENT"
        echo "Usage: $0 [mimir|loki|tempo|all]"
        exit 1
        ;;
esac

