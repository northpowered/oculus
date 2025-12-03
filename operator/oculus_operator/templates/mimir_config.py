"""
Configuration templates for Mimir microservices.
"""

import logging
from oculus_operator.templates.base import ConfigTemplate
from oculus_operator.models import OculusSpec

logger = logging.getLogger(__name__)


class MimirDistributorConfig(ConfigTemplate):
    """Mimir Distributor configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Mimir Distributor configuration."""
        consul_host = self.get_consul_host(namespace)
        s3_region = self.get_s3_region(spec)
        bucket_name = self.get_component_bucket(spec, "mimir", "mimir-data")
        multitenancy_enabled = str(self.get_multitenancy_enabled(spec)).lower()

        config = f"""target: distributor

server:
  http_listen_port: 8080
  grpc_listen_port: 9095
  log_level: info

# Activity tracker (use writable tmp directory)
activity_tracker:
  filepath: /tmp/metrics-activity.log
  max_entries: 1024

distributor:
  pool:
    health_check_ingesters: true
  ring:
    kvstore:
      store: consul
      prefix: mimir/
      consul:
        host: {consul_host}
        http_client_timeout: 20s
        consistent_reads: true

# Multi-tenancy
multitenancy_enabled: {multitenancy_enabled}

# Object storage configuration
# Bucket can be overridden via environment variable MIMIR_BUCKET_NAME
common:
  storage:
    backend: s3
    s3:
      endpoint: ${{S3_ENDPOINT}}
      bucket_name: ${{MIMIR_BUCKET_NAME:-{bucket_name}}}
      region: ${{S3_REGION:-{s3_region}}}
      insecure: true

limits:
  ingestion_rate: 10000
  ingestion_burst_size: 20000
  max_global_series_per_user: 150000
  max_global_series_per_metric: 20000
"""
        return self.substitute_namespace(config, namespace)


class MimirIngesterConfig(ConfigTemplate):
    """Mimir Ingester configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Mimir Ingester configuration."""
        consul_host = self.get_consul_host(namespace)
        s3_region = self.get_s3_region(spec)
        bucket_name = self.get_component_bucket(spec, "mimir", "mimir-data")
        multitenancy_enabled = str(self.get_multitenancy_enabled(spec)).lower()

        config = f"""target: ingester

server:
  http_listen_port: 8080
  grpc_listen_port: 9095
  log_level: info

# Activity tracker (use writable tmp directory)
activity_tracker:
  filepath: /tmp/metrics-activity.log
  max_entries: 1024

ingester:
  ring:
    kvstore:
      store: consul
      prefix: mimir/
      consul:
        host: {consul_host}
        http_client_timeout: 20s
        consistent_reads: true
    heartbeat_period: 15s
    heartbeat_timeout: 1m
    replication_factor: 1
    num_tokens: 512
    final_sleep: 0s

# Memberlist for distributed operations
memberlist:
  node_name: mimir-ingester
  randomize_node_name: true
  abort_if_cluster_join_fails: false
  bind_addr:
    - 0.0.0.0
  bind_port: 7946
  join_members:
    - mimir-ingester.{namespace}.svc.cluster.local:7946

# Multi-tenancy
multitenancy_enabled: {multitenancy_enabled}

# Blocks storage configuration (root level)
blocks_storage:
  backend: s3
  tsdb:
    dir: /data
  bucket_store:
    sync_dir: /data/tsdb-sync
  s3:
    endpoint: ${{S3_ENDPOINT}}
    bucket_name: ${{MIMIR_BUCKET_NAME:-{bucket_name}}}
    region: ${{S3_REGION:-{s3_region}}}
    insecure: true

# Object storage configuration
# Bucket can be overridden via environment variable MIMIR_BUCKET_NAME
common:
  storage:
    backend: s3
    s3:
      endpoint: ${{S3_ENDPOINT}}
      bucket_name: ${{MIMIR_BUCKET_NAME:-{bucket_name}}}
      region: ${{S3_REGION:-{s3_region}}}
      insecure: true

limits:
  ingestion_rate: 10000
  ingestion_burst_size: 20000
  max_global_series_per_user: 150000
  max_global_series_per_metric: 20000
"""
        return self.substitute_namespace(config, namespace)


class MimirQuerierConfig(ConfigTemplate):
    """Mimir Querier configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Mimir Querier configuration."""
        consul_host = self.get_consul_host(namespace)
        s3_region = self.get_s3_region(spec)
        bucket_name = self.get_component_bucket(spec, "mimir", "mimir-data")
        multitenancy_enabled = str(self.get_multitenancy_enabled(spec)).lower()

        config = f"""target: querier

server:
  http_listen_port: 8080
  grpc_listen_port: 9095
  log_level: info

# Activity tracker (use writable tmp directory)
activity_tracker:
  filepath: /tmp/metrics-activity.log
  max_entries: 1024

querier:
  max_concurrent: 16
  timeout: 2m

# Worker configuration (connect to query-frontend)
worker:
  frontend_address: mimir-query-frontend.{namespace}.svc.cluster.local:9095
  parallelism: 4
  grpc_client_config:
    max_send_msg_size: 104857600

# Memberlist for distributed operations
memberlist:
  node_name: mimir-querier
  randomize_node_name: true
  abort_if_cluster_join_fails: false
  bind_addr:
    - 0.0.0.0
  bind_port: 7946
  join_members:
    - mimir-querier.{namespace}.svc.cluster.local:7946

# Multi-tenancy
multitenancy_enabled: {multitenancy_enabled}

# Blocks storage configuration for querying
blocks_storage:
  backend: s3
  bucket_store:
    sync_dir: /data/tsdb-sync
  s3:
    endpoint: ${{S3_ENDPOINT}}
    bucket_name: ${{MIMIR_BUCKET_NAME:-{bucket_name}}}
    region: ${{S3_REGION:-{s3_region}}}
    insecure: true

# Object storage configuration
common:
  storage:
    backend: s3
    s3:
      endpoint: ${{S3_ENDPOINT}}
      bucket_name: ${{MIMIR_BUCKET_NAME:-{bucket_name}}}
      region: ${{S3_REGION:-{s3_region}}}
      insecure: true

limits:
  max_query_parallelism: 16
  max_cache_freshness: 10m
"""
        return self.substitute_namespace(config, namespace)


class MimirQueryFrontendConfig(ConfigTemplate):
    """Mimir Query Frontend configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Mimir Query Frontend configuration."""
        s3_region = self.get_s3_region(spec)
        bucket_name = self.get_component_bucket(spec, "mimir", "mimir-data")
        multitenancy_enabled = str(self.get_multitenancy_enabled(spec)).lower()

        config = f"""target: query-frontend

server:
  http_listen_port: 8080
  grpc_listen_port: 9095
  log_level: info

# Activity tracker (use writable tmp directory)
activity_tracker:
  filepath: /tmp/metrics-activity.log
  max_entries: 1024

frontend:
  query_stats_enabled: true

# Multi-tenancy
multitenancy_enabled: {multitenancy_enabled}

# Object storage configuration
# Bucket can be overridden via environment variable MIMIR_BUCKET_NAME
common:
  storage:
    backend: s3
    s3:
      endpoint: ${{S3_ENDPOINT}}
      bucket_name: ${{MIMIR_BUCKET_NAME:-{bucket_name}}}
      region: ${{S3_REGION:-{s3_region}}}
"""
        return self.substitute_namespace(config, namespace)


class MimirStoreGatewayConfig(ConfigTemplate):
    """Mimir Store Gateway configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Mimir Store Gateway configuration."""
        consul_host = self.get_consul_host(namespace)
        s3_region = self.get_s3_region(spec)
        bucket_name = self.get_component_bucket(spec, "mimir", "mimir-data")
        multitenancy_enabled = str(self.get_multitenancy_enabled(spec)).lower()

        config = f"""target: store-gateway

server:
  http_listen_port: 8080
  grpc_listen_port: 9095
  log_level: info

# Activity tracker (use writable tmp directory)
activity_tracker:
  filepath: /tmp/metrics-activity.log
  max_entries: 1024

store_gateway:
  sharding_ring:
    kvstore:
      store: consul
      prefix: mimir/
      consul:
        host: {consul_host}
        http_client_timeout: 20s
        consistent_reads: true
    wait_stability_min_duration: 1m
    replication_factor: 1

# Memberlist for distributed operations
memberlist:
  node_name: mimir-store-gateway
  randomize_node_name: true
  abort_if_cluster_join_fails: false
  bind_addr:
    - 0.0.0.0
  bind_port: 7946
  join_members:
    - mimir-store-gateway.{namespace}.svc.cluster.local:7946

# Multi-tenancy
multitenancy_enabled: {multitenancy_enabled}

# Blocks storage configuration for store-gateway
blocks_storage:
  backend: s3
  bucket_store:
    sync_dir: /data/tsdb-sync
  s3:
    endpoint: ${{S3_ENDPOINT}}
    bucket_name: ${{MIMIR_BUCKET_NAME:-{bucket_name}}}
    region: ${{S3_REGION:-{s3_region}}}
    insecure: true

# Object storage configuration
common:
  storage:
    backend: s3
    s3:
      endpoint: ${{S3_ENDPOINT}}
      bucket_name: ${{MIMIR_BUCKET_NAME:-{bucket_name}}}
      region: ${{S3_REGION:-{s3_region}}}
      insecure: true

limits:
  max_cache_freshness: 10m
"""
        return self.substitute_namespace(config, namespace)


class MimirCompactorConfig(ConfigTemplate):
    """Mimir Compactor configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Mimir Compactor configuration."""
        consul_host = self.get_consul_host(namespace)
        s3_region = self.get_s3_region(spec)
        bucket_name = self.get_component_bucket(spec, "mimir", "mimir-data")
        multitenancy_enabled = str(self.get_multitenancy_enabled(spec)).lower()

        config = f"""target: compactor

server:
  http_listen_port: 8080
  grpc_listen_port: 9095
  log_level: info

# Activity tracker (use writable tmp directory)
activity_tracker:
  filepath: /tmp/metrics-activity.log
  max_entries: 1024

compactor:
  sharding_ring:
    kvstore:
      store: consul
      prefix: mimir/
      consul:
        host: {consul_host}
        http_client_timeout: 20s
        consistent_reads: true
    heartbeat_period: 15s
    heartbeat_timeout: 1m
    wait_stability_min_duration: 1m

  # Compaction configuration
  data_dir: /data/compactor
  compaction_interval: 15m
  cleanup_interval: 15m
  tenant_cleanup_delay: 0s

# Multi-tenancy
multitenancy_enabled: {multitenancy_enabled}

# Blocks storage configuration for compactor
blocks_storage:
  backend: s3
  s3:
    endpoint: ${{S3_ENDPOINT}}
    bucket_name: ${{MIMIR_BUCKET_NAME:-{bucket_name}}}
    region: ${{S3_REGION:-{s3_region}}}
    insecure: true

# Retention settings moved to limits block
limits:
  compactor_blocks_retention_period: 24h

# Object storage configuration
common:
  storage:
    backend: s3
    s3:
      endpoint: ${{S3_ENDPOINT}}
      bucket_name: ${{MIMIR_BUCKET_NAME:-{bucket_name}}}
      region: ${{S3_REGION:-{s3_region}}}
      insecure: true
"""
        return self.substitute_namespace(config, namespace)


