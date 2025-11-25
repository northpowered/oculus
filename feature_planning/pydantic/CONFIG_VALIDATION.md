# Configuration Validation Against Upstream Components

This document analyzes the current oculus-operator configurations against the official Grafana Mimir, Loki, Tempo, and Grafana configuration references, identifying mismatches and providing corrections.

## Reference Documentation

- **Grafana Mimir**: https://grafana.com/docs/mimir/latest/configure/
- **Grafana Loki**: https://grafana.com/docs/loki/latest/configuration/
- **Grafana Tempo**: https://grafana.com/docs/tempo/latest/configuration/
- **Grafana**: https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/

## Mimir Configuration Analysis

### Current Template: `templates/mimir_config.py`

#### Distributor Configuration

| Field | Current | Upstream Reference | Status |
|-------|---------|-------------------|--------|
| `target` | `distributor` | ✅ Valid target | OK |
| `server.http_listen_port` | `8080` | Default: 8080 | OK |
| `server.grpc_listen_port` | `9095` | Default: 9095 | OK |
| `server.log_level` | `info` | Default: info | OK |
| `activity_tracker.filepath` | `/tmp/metrics-activity.log` | Optional | OK |
| `distributor.pool.health_check_ingesters` | `true` | Default: true | OK |
| `multitenancy_enabled` | Dynamic | ✅ | OK |

**Issues Found:**
1. ⚠️ `common.storage.s3.bucket_name` - Mimir 2.x uses `bucket_name`, but some versions use `bucket`
2. ⚠️ Missing `common.storage.s3.access_key_id` and `secret_access_key` in config (uses env vars which is correct)

**Recommendations:**
- Add `http_prefix` field for API path customization
- Consider adding `usage_stats` configuration

#### Ingester Configuration

| Field | Current | Upstream Reference | Status |
|-------|---------|-------------------|--------|
| `ingester.ring.kvstore.store` | `consul` | Valid: consul, etcd, memberlist | OK |
| `ingester.ring.replication_factor` | `1` | Default: 3 | ⚠️ LOW |
| `ingester.ring.num_tokens` | `512` | Default: 128 | OK (higher is fine) |
| `blocks_storage.backend` | `s3` | Valid: s3, gcs, azure, filesystem | OK |
| `blocks_storage.tsdb.dir` | `/data` | Required | OK |

**Issues Found:**
1. ⚠️ `replication_factor: 1` - Should be 3 for production, or match replicas
2. ⚠️ Missing `blocks_storage.tsdb.block_ranges_period` - Important for compaction

**Recommendations:**
```yaml
ingester:
  ring:
    replication_factor: 3  # Match production requirements
blocks_storage:
  tsdb:
    block_ranges_period: [2h]  # Recommended
```

#### Querier Configuration

| Field | Current | Upstream Reference | Status |
|-------|---------|-------------------|--------|
| `querier.max_concurrent` | `16` | Default: 20 | OK |
| `querier.timeout` | `2m` | Default: 2m | OK |
| `frontend_worker.frontend_address` | Dynamic | ✅ Required | OK |
| `frontend_worker.parallelism` | `4` | Default: 4 | OK |

**Issues Found:**
1. ⚠️ Missing `querier.store_gateway_addresses` for direct store-gateway queries
2. ⚠️ Missing `querier.engine.max_samples` for query limits

#### Compactor Configuration

| Field | Current | Upstream Reference | Status |
|-------|---------|-------------------|--------|
| `compactor.data_dir` | `/data/compactor` | Required | OK |
| `compactor.compaction_interval` | `15m` | Default: 1h | OK (more frequent) |
| `limits.compactor_blocks_retention_period` | `24h` | Default: 0 (disabled) | OK |

**Issues Found:**
1. ⚠️ `compactor_blocks_retention_period: 24h` - Very short for production
2. ⚠️ Missing `compactor.tenant_cleanup_delay` - Important for multi-tenant

**Recommendations:**
```yaml
limits:
  compactor_blocks_retention_period: 168h  # 7 days minimum for production
```

## Loki Configuration Analysis

### Current Template: `templates/loki_config.py`

#### Common Configuration

| Field | Current | Upstream Reference | Status |
|-------|---------|-------------------|--------|
| `auth_enabled` | Dynamic | ✅ | OK |
| `server.http_listen_port` | `3100` | Default: 3100 | OK |
| `server.grpc_listen_port` | `9096` | Default: 9095 | ⚠️ Non-standard |
| `common.path_prefix` | `/loki` | Required | OK |
| `common.replication_factor` | `3` | Default: 3 | OK |

**Issues Found:**
1. ⚠️ `grpc_listen_port: 9096` - Non-standard, typically 9095
2. ⚠️ `common.ring.instance_addr: 127.0.0.1` - Should be pod IP for clustering

**Recommendations:**
```yaml
common:
  ring:
    instance_addr: ${POD_IP}  # Use pod IP for proper clustering
```

#### Schema Configuration

| Field | Current | Upstream Reference | Status |
|-------|---------|-------------------|--------|
| `schema_config.configs[0].from` | `2020-10-24` | Required date | OK |
| `schema_config.configs[0].store` | `tsdb` | Valid: boltdb-shipper, tsdb | OK |
| `schema_config.configs[0].object_store` | `s3` | Valid: s3, gcs, azure | OK |
| `schema_config.configs[0].schema` | `v13` | Latest: v13 | OK |
| `schema_config.configs[0].index.period` | `24h` | Default: 24h | OK |

**Issues Found:**
None - Schema configuration looks correct.

#### Storage Configuration

| Field | Current | Upstream Reference | Status |
|-------|---------|-------------------|--------|
| `common.storage.s3.bucketnames` | Dynamic | Required | OK |
| `common.storage.s3.s3forcepathstyle` | Dynamic | Required for MinIO | OK |
| `storage_config.tsdb_shipper.active_index_directory` | `/loki/tsdb-index` | Required | OK |
| `storage_config.tsdb_shipper.cache_location` | `/loki/tsdb-cache` | Required | OK |

**Issues Found:**
1. ⚠️ Ingester has `storage_config.filesystem.directory: /loki/chunks` - May conflict with S3

**Recommendations:**
```yaml
# Remove filesystem config when using S3
storage_config:
  tsdb_shipper:
    shared_store: s3  # Ensure this is set for all components
```

#### Limits Configuration

| Field | Current | Upstream Reference | Status |
|-------|---------|-------------------|--------|
| `limits_config.reject_old_samples` | `true` | Default: true | OK |
| `limits_config.reject_old_samples_max_age` | `168h` | Default: 168h (1 week) | OK |
| `limits_config.ingestion_rate_mb` | `16` | Default: 4 | OK (higher) |
| `limits_config.ingestion_burst_size_mb` | `32` | Default: 6 | OK (higher) |
| `limits_config.per_stream_rate_limit` | `3MB` | Default: 3MB | OK |
| `limits_config.per_stream_rate_limit_burst` | `15MB` | Default: 15MB | OK |

**Issues Found:**
None - Limits look appropriate.

## Tempo Configuration Analysis

### Current Template: `templates/tempo_config.py`

#### Distributor Configuration

| Field | Current | Upstream Reference | Status |
|-------|---------|-------------------|--------|
| `server.http_listen_port` | `3200` | Default: 3200 | OK |
| `server.grpc_listen_port` | `9095` | Default: 9095 | OK |
| `distributor.receivers.otlp.protocols.grpc.endpoint` | `0.0.0.0:4317` | Default | OK |
| `distributor.receivers.otlp.protocols.http.endpoint` | `0.0.0.0:4318` | Default | OK |
| `distributor.receivers.jaeger.protocols.thrift_http.endpoint` | `0.0.0.0:14268` | Default | OK |
| `distributor.receivers.zipkin.endpoint` | `0.0.0.0:9411` | Default | OK |

**Issues Found:**
1. ⚠️ Missing `distributor.log_received_spans.enabled` for debugging
2. ⚠️ Memberlist join uses short names without namespace suffix

**Recommendations:**
```yaml
memberlist:
  join_members:
    - tempo-distributor.${NAMESPACE}.svc.cluster.local:7946
    - tempo-ingester.${NAMESPACE}.svc.cluster.local:7946
```

#### Storage Configuration

| Field | Current | Upstream Reference | Status |
|-------|---------|-------------------|--------|
| `storage.trace.backend` | `s3` | Valid: s3, gcs, azure | OK |
| `storage.trace.s3.bucket` | Dynamic | Required | OK |
| `storage.trace.pool.max_workers` | `100` | Default: 100 | OK |
| `storage.trace.pool.queue_depth` | `10000` | Default: 10000 | OK |
| `storage.trace.block.bloom_filter_false_positive` | `.05` | Default: 0.01 | ⚠️ Higher |
| `storage.trace.wal.path` | `/var/tempo/wal` | Required | OK |

**Issues Found:**
1. ⚠️ `bloom_filter_false_positive: .05` - Higher than default (0.01), may reduce query accuracy
2. ⚠️ Missing `storage.trace.local.path` for local block storage

**Recommendations:**
```yaml
storage:
  trace:
    block:
      bloom_filter_false_positive: 0.01  # Use default for better accuracy
    local:
      path: /var/tempo/blocks  # Required for block storage
```

#### Ingester Configuration

| Field | Current | Upstream Reference | Status |
|-------|---------|-------------------|--------|
| `ingester.max_block_duration` | `5m` | Default: 30m | ⚠️ Very short |
| `ingester.max_block_bytes` | `1073741824` (1GB) | Default: 1GB | OK |
| `ingester.trace_idle_period` | `10s` | Default: 10s | OK |
| `ingester.flush_check_period` | `10s` | Default: 10s | OK |

**Issues Found:**
1. ⚠️ `max_block_duration: 5m` - Very short, will create many small blocks
2. ⚠️ Missing `ingester.concurrent_flushes` configuration

**Recommendations:**
```yaml
ingester:
  max_block_duration: 30m  # Default, reduces block count
  concurrent_flushes: 4     # Allow parallel flushing
```

## Grafana Configuration Analysis

### Current Template: `templates/grafana_config.py`

#### Server Configuration

| Field | Current | Upstream Reference | Status |
|-------|---------|-------------------|--------|
| `[server].domain` | Dynamic | Optional | OK |
| `[server].root_url` | Dynamic | Required for reverse proxy | OK |
| `[server].serve_from_sub_path` | `false` | Default: false | OK |

**Issues Found:**
1. ⚠️ Hardcoded `admin_password = admin` - Security risk

**Recommendations:**
```ini
[security]
admin_user = ${GF_SECURITY_ADMIN_USER:-admin}
admin_password = ${GF_SECURITY_ADMIN_PASSWORD}  # From secret
secret_key = ${GF_SECURITY_SECRET_KEY}          # From secret
```

#### Datasources Configuration

| Field | Current | Upstream Reference | Status |
|-------|---------|-------------------|--------|
| Mimir datasource | ✅ Configured | Required | OK |
| Loki datasource | ✅ Configured | Required | OK |
| Tempo datasource | ✅ Configured | Required | OK |

**Issues Found:**
1. ⚠️ Datasource URLs use short service names without namespace
2. ⚠️ Missing multi-tenant header configuration for datasources

**Recommendations:**
```yaml
datasources:
  - name: Mimir
    type: prometheus
    url: http://mimir-query-frontend.${NAMESPACE}.svc.cluster.local:8080
    jsonData:
      httpHeaderName1: X-Scope-OrgID
    secureJsonData:
      httpHeaderValue1: ${TENANT_ID}
```

## Summary of Critical Issues

### High Priority Fixes

1. **Mimir Ingester**: Increase `replication_factor` from 1 to 3
2. **Mimir Compactor**: Increase `compactor_blocks_retention_period` from 24h to 168h+
3. **Grafana Security**: Remove hardcoded credentials, use environment variables
4. **Service Discovery**: Use fully qualified service names with namespace

### Medium Priority Fixes

1. **Loki Ring**: Use pod IP instead of localhost for `instance_addr`
2. **Tempo Ingester**: Increase `max_block_duration` from 5m to 30m
3. **Tempo Storage**: Reduce `bloom_filter_false_positive` to 0.01
4. **All Components**: Add namespace to memberlist join addresses

### Low Priority Improvements

1. Add more granular limits configurations
2. Add usage stats configurations
3. Add tracing configurations for observability components
4. Add custom labels for better resource identification

## Validation Checklist

When implementing Pydantic models, validate each field against:

- [ ] Default value matches upstream
- [ ] Type is correct (string, int, bool, duration)
- [ ] Required/optional status matches
- [ ] Enum values match upstream options
- [ ] Nested structures match upstream schema
- [ ] Field names match exactly (case-sensitive)

