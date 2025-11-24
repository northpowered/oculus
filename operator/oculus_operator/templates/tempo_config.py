"""
Configuration templates for Tempo microservices.
"""

import logging
from oculus_operator.templates.base import ConfigTemplate
from oculus_operator.models import OculusSpec

logger = logging.getLogger(__name__)


class TempoDistributorConfig(ConfigTemplate):
    """Tempo Distributor configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Tempo Distributor configuration."""
        s3_region = self.get_s3_region(spec)
        bucket_name = self.get_component_bucket(spec, "tempo", "tempo-data")

        config = f"""server:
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

memberlist:
  join_members:
    - tempo-distributor:7946
    - tempo-ingester:7946
    - tempo-querier:7946
    - tempo-compactor:7946
  bind_port: 7946

# Object storage configuration
# Bucket can be overridden via environment variable TEMPO_BUCKET_NAME
storage:
  trace:
    backend: s3
    s3:
      bucket: ${{TEMPO_BUCKET_NAME:-{bucket_name}}}
      endpoint: ${{S3_ENDPOINT}}
      region: ${{S3_REGION:-{s3_region}}}
      insecure: true
    pool:
      max_workers: 100
      queue_depth: 10000
    block:
      bloom_filter_false_positive: .05
    wal:
      path: /var/tempo/wal

metrics_generator:
  registry:
    external_labels:
      source: tempo
      cluster: oculus
  storage:
    path: /var/tempo/generator/wal
    remote_write:
      - url: http://mimir-distributor:8080/api/v1/push
        send_exemplars: true

# Multi-tenancy: Tempo uses tenant ID from X-Scope-OrgID header
"""
        return self.substitute_namespace(config, namespace)


class TempoIngesterConfig(ConfigTemplate):
    """Tempo Ingester configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Tempo Ingester configuration."""
        s3_region = self.get_s3_region(spec)
        bucket_name = self.get_component_bucket(spec, "tempo", "tempo-data")

        config = f"""server:
  http_listen_port: 3200
  grpc_listen_port: 9095
  log_level: info

ingester:
  max_block_duration: 5m
  max_block_bytes: 1073741824
  trace_idle_period: 10s
  flush_check_period: 10s

memberlist:
  join_members:
    - tempo-distributor:7946
    - tempo-ingester:7946
    - tempo-querier:7946
    - tempo-compactor:7946
  bind_port: 7946

# Object storage configuration
# Bucket can be overridden via environment variable TEMPO_BUCKET_NAME
storage:
  trace:
    backend: s3
    s3:
      bucket: ${{TEMPO_BUCKET_NAME:-{bucket_name}}}
      endpoint: ${{S3_ENDPOINT}}
      region: ${{S3_REGION:-{s3_region}}}
      insecure: true
    pool:
      max_workers: 100
      queue_depth: 10000
    block:
      bloom_filter_false_positive: .05
    wal:
      path: /var/tempo/wal

# Multi-tenancy: Tempo uses tenant ID from X-Scope-OrgID header
"""
        return self.substitute_namespace(config, namespace)


class TempoQuerierConfig(ConfigTemplate):
    """Tempo Querier configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Tempo Querier configuration."""
        s3_region = self.get_s3_region(spec)
        bucket_name = self.get_component_bucket(spec, "tempo", "tempo-data")

        config = f"""server:
  http_listen_port: 3200
  grpc_listen_port: 9095
  log_level: info

querier:
  max_concurrent_queries: 20

memberlist:
  join_members:
    - tempo-distributor:7946
    - tempo-ingester:7946
    - tempo-querier:7946
    - tempo-compactor:7946
  bind_port: 7946

# Object storage configuration
# Bucket can be overridden via environment variable TEMPO_BUCKET_NAME
storage:
  trace:
    backend: s3
    s3:
      bucket: ${{TEMPO_BUCKET_NAME:-{bucket_name}}}
      endpoint: ${{S3_ENDPOINT}}
      region: ${{S3_REGION:-{s3_region}}}
      insecure: true
    pool:
      max_workers: 100
      queue_depth: 10000
    block:
      bloom_filter_false_positive: .05
    wal:
      path: /var/tempo/wal

# Multi-tenancy: Tempo uses tenant ID from X-Scope-OrgID header
"""
        return self.substitute_namespace(config, namespace)


class TempoCompactorConfig(ConfigTemplate):
    """Tempo Compactor configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Tempo Compactor configuration."""
        s3_region = self.get_s3_region(spec)
        bucket_name = self.get_component_bucket(spec, "tempo", "tempo-data")

        config = f"""server:
  http_listen_port: 3200
  grpc_listen_port: 9095
  log_level: info

compactor:
  compaction:
    block_retention: 336h
    compacted_block_retention: 1h
    retention_concurrency: 10
    max_compaction_objects: 1000000
    max_block_bytes: 1073741824

memberlist:
  join_members:
    - tempo-distributor:7946
    - tempo-ingester:7946
    - tempo-querier:7946
    - tempo-compactor:7946
  bind_port: 7946

# Object storage configuration
# Bucket can be overridden via environment variable TEMPO_BUCKET_NAME
storage:
  trace:
    backend: s3
    s3:
      bucket: ${{TEMPO_BUCKET_NAME:-{bucket_name}}}
      endpoint: ${{S3_ENDPOINT}}
      region: ${{S3_REGION:-{s3_region}}}
      insecure: true
    pool:
      max_workers: 100
      queue_depth: 10000
    block:
      bloom_filter_false_positive: .05
    wal:
      path: /var/tempo/wal

# Multi-tenancy: Tempo uses tenant ID from X-Scope-OrgID header
"""
        return self.substitute_namespace(config, namespace)

