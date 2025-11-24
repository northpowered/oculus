"""
Configuration templates for Loki microservices.
"""

import logging
from oculus_operator.templates.base import ConfigTemplate
from oculus_operator.models import OculusSpec

logger = logging.getLogger(__name__)


class LokiDistributorConfig(ConfigTemplate):
    """Loki Distributor configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Loki Distributor configuration."""
        consul_host = self.get_consul_host(namespace)
        s3_region = self.get_s3_region(spec)
        s3_force_path_style = str(self.get_s3_force_path_style(spec)).lower()
        bucket_name = self.get_component_bucket(spec, "loki", "loki-data")
        auth_enabled = str(self.get_auth_enabled(spec)).lower()

        config = f"""auth_enabled: {auth_enabled}

server:
  http_listen_port: 3100
  grpc_listen_port: 9096
  log_level: info

common:
  path_prefix: /loki
  storage:
    s3:
      endpoint: ${{S3_ENDPOINT}}
      bucketnames: ${{LOKI_BUCKET_NAME:-{bucket_name}}}
      region: ${{S3_REGION:-{s3_region}}}
      s3forcepathstyle: ${{S3_FORCE_PATH_STYLE:-{s3_force_path_style}}}
      insecure: true
  replication_factor: 3
  ring:
    instance_addr: 127.0.0.1
    kvstore:
      store: consul
      consul:
        host: {consul_host}
        http_client_timeout: 20s
        consistent_reads: true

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
    shared_store: s3

limits_config:
  reject_old_samples: true
  reject_old_samples_max_age: 168h
  ingestion_rate_mb: 16
  ingestion_burst_size_mb: 32
  per_stream_rate_limit: 3MB
  per_stream_rate_limit_burst: 15MB
"""
        return self.substitute_namespace(config, namespace)


class LokiIngesterConfig(ConfigTemplate):
    """Loki Ingester configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Loki Ingester configuration."""
        consul_host = self.get_consul_host(namespace)
        s3_region = self.get_s3_region(spec)
        s3_force_path_style = str(self.get_s3_force_path_style(spec)).lower()
        bucket_name = self.get_component_bucket(spec, "loki", "loki-data")
        auth_enabled = str(self.get_auth_enabled(spec)).lower()

        config = f"""auth_enabled: {auth_enabled}

server:
  http_listen_port: 3100
  grpc_listen_port: 9096
  log_level: info

common:
  path_prefix: /loki
  storage:
    s3:
      endpoint: ${{S3_ENDPOINT}}
      bucketnames: ${{LOKI_BUCKET_NAME:-{bucket_name}}}
      region: ${{S3_REGION:-{s3_region}}}
      s3forcepathstyle: ${{S3_FORCE_PATH_STYLE:-{s3_force_path_style}}}
      insecure: true
  replication_factor: 3
  ring:
    instance_addr: 127.0.0.1
    kvstore:
      store: consul
      consul:
        host: {consul_host}
        http_client_timeout: 20s
        consistent_reads: true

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

limits_config:
  reject_old_samples: true
  reject_old_samples_max_age: 168h
  ingestion_rate_mb: 16
  ingestion_burst_size_mb: 32
  per_stream_rate_limit: 3MB
  per_stream_rate_limit_burst: 15MB
  max_streams_per_user: 10000
  max_line_size: 256KB
"""
        return self.substitute_namespace(config, namespace)


class LokiQuerierConfig(ConfigTemplate):
    """Loki Querier configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Loki Querier configuration."""
        consul_host = self.get_consul_host(namespace)
        s3_region = self.get_s3_region(spec)
        s3_force_path_style = str(self.get_s3_force_path_style(spec)).lower()
        bucket_name = self.get_component_bucket(spec, "loki", "loki-data")
        auth_enabled = str(self.get_auth_enabled(spec)).lower()

        config = f"""auth_enabled: {auth_enabled}

server:
  http_listen_port: 3100
  grpc_listen_port: 9096
  log_level: info

common:
  path_prefix: /loki
  storage:
    s3:
      endpoint: ${{S3_ENDPOINT}}
      bucketnames: ${{LOKI_BUCKET_NAME:-{bucket_name}}}
      region: ${{S3_REGION:-{s3_region}}}
      s3forcepathstyle: ${{S3_FORCE_PATH_STYLE:-{s3_force_path_style}}}
      insecure: true
  replication_factor: 3
  ring:
    instance_addr: 127.0.0.1
    kvstore:
      store: consul
      consul:
        host: {consul_host}
        http_client_timeout: 20s
        consistent_reads: true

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

limits_config:
  max_query_length: 721h
  max_query_parallelism: 32
  max_query_series: 500
"""
        return self.substitute_namespace(config, namespace)


class LokiQueryFrontendConfig(ConfigTemplate):
    """Loki Query Frontend configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Loki Query Frontend configuration."""
        s3_region = self.get_s3_region(spec)
        s3_force_path_style = str(self.get_s3_force_path_style(spec)).lower()
        bucket_name = self.get_component_bucket(spec, "loki", "loki-data")
        auth_enabled = str(self.get_auth_enabled(spec)).lower()

        config = f"""auth_enabled: {auth_enabled}

server:
  http_listen_port: 3100
  grpc_listen_port: 9096
  log_level: info

common:
  path_prefix: /loki
  storage:
    s3:
      endpoint: ${{S3_ENDPOINT}}
      bucketnames: ${{LOKI_BUCKET_NAME:-{bucket_name}}}
      region: ${{S3_REGION:-{s3_region}}}
      s3forcepathstyle: ${{S3_FORCE_PATH_STYLE:-{s3_force_path_style}}}
      insecure: true
  replication_factor: 3
  ring:
    instance_addr: 127.0.0.1
    kvstore:
      store: consul
      consul:
        host: {self.get_consul_host(namespace)}
        http_client_timeout: 20s
        consistent_reads: true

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
    shared_store: s3

limits_config:
  max_query_length: 721h
  max_query_parallelism: 32
  max_query_series: 500
"""
        return self.substitute_namespace(config, namespace)


class LokiCompactorConfig(ConfigTemplate):
    """Loki Compactor configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Loki Compactor configuration."""
        consul_host = self.get_consul_host(namespace)
        s3_region = self.get_s3_region(spec)
        s3_force_path_style = str(self.get_s3_force_path_style(spec)).lower()
        bucket_name = self.get_component_bucket(spec, "loki", "loki-data")
        auth_enabled = str(self.get_auth_enabled(spec)).lower()

        config = f"""auth_enabled: {auth_enabled}

server:
  http_listen_port: 3100
  grpc_listen_port: 9096
  log_level: info

common:
  path_prefix: /loki
  storage:
    s3:
      endpoint: ${{S3_ENDPOINT}}
      bucketnames: ${{LOKI_BUCKET_NAME:-{bucket_name}}}
      region: ${{S3_REGION:-{s3_region}}}
      s3forcepathstyle: ${{S3_FORCE_PATH_STYLE:-{s3_force_path_style}}}
      insecure: true
  replication_factor: 3
  ring:
    instance_addr: 127.0.0.1
    kvstore:
      store: consul
      consul:
        host: {consul_host}
        http_client_timeout: 20s
        consistent_reads: true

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
  filesystem:
    directory: /loki/chunks

compactor:
  working_directory: /loki/compactor
  shared_store: s3
  compaction_interval: 10m
  retention_enabled: true
  retention_delete_delay: 2h
  retention_delete_worker_count: 150
"""
        return self.substitute_namespace(config, namespace)
