# Prompt 02: Fix Mimir Querier Worker Configuration

## Objective

Fix the Mimir Querier configuration to use `frontend_worker` instead of `worker` as the top-level field name, matching Mimir 3.0 schema.

## Problem Statement

**Current Error (mimir-querier):**
```
error loading config from /etc/mimir/mimir.yaml: Error parsing config file: yaml: unmarshal errors:
  line 12: field worker not found in type mimir.Config
```

**Current Generated Config (WRONG):**
```yaml
worker:  # ❌ WRONG field name
  frontend_address: mimir-query-frontend.oculus-01.svc.cluster.local:9095
  parallelism: 4
  grpc_client_config:
    max_send_msg_size: 104857600
```

**Expected Config (CORRECT):**
```yaml
frontend_worker:  # ✅ CORRECT field name
  frontend_address: mimir-query-frontend.oculus-01.svc.cluster.local:9095
  parallelism: 4
  grpc_client_config:
    max_send_msg_size: 104857600
```

## Official Mimir Documentation

Reference: https://grafana.com/docs/mimir/latest/configure/

The querier uses `frontend_worker` configuration block for connecting to query-frontend:

```yaml
frontend_worker:
  frontend_address: <string>
  parallelism: <int>
  grpc_client_config:
    max_send_msg_size: <int>
```

## Files to Modify

1. `operator/oculus_operator/configs/mimir/querier.py`
2. `operator/tests/test_configs/test_mimir_configs.py`

## Implementation Steps

### Step 1: Update querier.py - Rename Worker to FrontendWorker

```python
# In operator/oculus_operator/configs/mimir/querier.py

from pydantic import Field, field_serializer
# ... other imports

class MimirGRPCClientConfig(BaseConfig):
    """gRPC client configuration."""
    max_send_msg_size: int = Field(default=104857600, ge=0)


class MimirFrontendWorkerConfig(BaseConfig):
    """Frontend worker configuration for connecting to query-frontend.
    
    NOTE: This maps to 'frontend_worker' in Mimir config, NOT 'worker'.
    """
    frontend_address: str = Field(...)
    parallelism: int = Field(default=4, ge=1)
    grpc_client_config: MimirGRPCClientConfig = Field(
        default_factory=lambda: MimirGRPCClientConfig(max_send_msg_size=104857600)
    )


class MimirQuerierFullConfig(BaseConfig):
    """Complete Mimir Querier configuration."""

    # Metadata
    namespace: str = Field(..., exclude=True)

    target: Literal["querier"] = "querier"

    server: MimirServerConfig = Field(default_factory=MimirServerConfig)
    activity_tracker: MimirActivityTrackerConfig = Field(
        default_factory=MimirActivityTrackerConfig
    )

    querier: MimirQuerierSettings = Field(default_factory=MimirQuerierSettings)

    # Changed: Use frontend_worker instead of worker
    frontend_worker: MimirFrontendWorkerConfig  # Correct field name

    memberlist: MimirMemberlistConfig

    multitenancy_enabled: bool = Field(default=True)

    blocks_storage: MimirBlocksStorageConfig
    common: MimirCommonConfig
    limits: MimirLimitsConfig
```

### Step 2: Update Factory Method

```python
@classmethod
def from_oculus_spec(
    cls,
    namespace: str,
    multitenancy_enabled: bool,
    s3_endpoint: str,
    bucket_name: str,
    s3_region: str,
) -> "MimirQuerierFullConfig":
    """Create config from OculusSpec parameters."""
    return cls(
        namespace=namespace,
        multitenancy_enabled=multitenancy_enabled,
        frontend_worker=MimirFrontendWorkerConfig(  # Changed from worker
            frontend_address=f"mimir-query-frontend.{namespace}.svc.cluster.local:9095",
            parallelism=4,
        ),
        memberlist=MimirMemberlistConfig(
            node_name="mimir-querier",
            randomize_node_name=True,
            abort_if_cluster_join_fails=False,
            bind_addr=["0.0.0.0"],
            bind_port=7946,
            join_members=[f"mimir-querier.{namespace}.svc.cluster.local:7946"],
        ),
        blocks_storage=MimirBlocksStorageConfig(
            backend="s3",
            bucket_store=MimirBucketStoreConfig(sync_dir="/data/tsdb-sync"),
            s3=MimirS3Config(
                endpoint=s3_endpoint or "${S3_ENDPOINT}",
                bucket_name=bucket_name or "${MIMIR_BUCKET_NAME:-mimir-data}",
                region=s3_region or "${S3_REGION:-us-east-1}",
            ),
        ),
        common=MimirCommonConfig(
            storage=MimirStorageConfig(
                backend="s3",
                s3=MimirS3Config(
                    endpoint=s3_endpoint or "${S3_ENDPOINT}",
                    bucket_name=bucket_name or "${MIMIR_BUCKET_NAME:-mimir-data}",
                    region=s3_region or "${S3_REGION:-us-east-1}",
                ),
            ),
        ),
        limits=MimirLimitsConfig(
            max_query_parallelism=16,
            max_cache_freshness="10m",
        ),
    )
```

### Step 3: Update Tests

```python
# In tests/test_configs/test_mimir_configs.py

class TestMimirQuerierConfig:
    """Test Mimir Querier configuration."""

    def test_from_oculus_spec(self):
        """Test creating querier config from OculusSpec."""
        config = MimirQuerierFullConfig.from_oculus_spec(
            namespace="oculus-test",
            multitenancy_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="mimir-data",
            s3_region="us-east-1",
        )

        assert config.target == "querier"
        assert config.querier.max_concurrent == 16
        assert config.querier.timeout == "2m"
        # Changed: Check frontend_worker instead of worker
        assert "mimir-query-frontend.oculus-test" in config.frontend_worker.frontend_address
        assert config.frontend_worker.parallelism == 4
        assert config.limits.max_query_parallelism == 16
        assert config.limits.max_cache_freshness == "10m"

    def test_yaml_uses_frontend_worker(self):
        """Test that YAML output uses frontend_worker, not worker."""
        config = MimirQuerierFullConfig.from_oculus_spec(
            namespace="test",
            multitenancy_enabled=True,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )
        
        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)
        
        # Should have frontend_worker, NOT worker
        assert "frontend_worker" in parsed
        assert "worker" not in parsed
        assert parsed["frontend_worker"]["frontend_address"] is not None
```

## Expected Output

After fix, the mimir-querier ConfigMap should look like:

```yaml
target: querier
server:
  http_listen_port: 8080
  grpc_listen_port: 9095
  log_level: info
activity_tracker:
  filepath: /tmp/metrics-activity.log
  max_entries: 1024
querier:
  max_concurrent: 16
  timeout: 2m
frontend_worker:  # ✅ CORRECT field name
  frontend_address: mimir-query-frontend.oculus-01.svc.cluster.local:9095
  parallelism: 4
  grpc_client_config:
    max_send_msg_size: 104857600
# ... rest of config
```

## Validation

1. Run tests: `pytest tests/test_configs/test_mimir_configs.py::TestMimirQuerierConfig -v`
2. Verify YAML output uses `frontend_worker` not `worker`
3. Deploy and verify mimir-querier starts without config errors

## References

- [Mimir Querier Configuration](https://grafana.com/docs/mimir/latest/configure/#querier)
- [Mimir Frontend Worker Configuration](https://grafana.com/docs/mimir/latest/configure/#frontend_worker)

