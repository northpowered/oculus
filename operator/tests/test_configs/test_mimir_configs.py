"""Tests for Mimir configuration models."""

import pytest
import yaml
from pydantic import ValidationError

from oculus_operator.configs.mimir import (
    MimirDistributorFullConfig,
    MimirIngesterFullConfig,
    MimirQuerierFullConfig,
    MimirQueryFrontendFullConfig,
    MimirStoreGatewayFullConfig,
    MimirCompactorFullConfig,
    MimirLimitsConfig,
    MimirServerConfig,
    MimirActivityTrackerConfig,
)


class TestMimirBaseConfigs:
    """Test base configuration classes."""

    def test_server_config_defaults(self):
        """Test default server configuration."""
        config = MimirServerConfig()
        assert config.http_listen_port == 8080
        assert config.grpc_listen_port == 9095
        assert config.log_level == "info"

    def test_server_config_validation(self):
        """Test server port validation."""
        # Valid ports
        config = MimirServerConfig(http_listen_port=9000, grpc_listen_port=9096)
        assert config.http_listen_port == 9000

        # Invalid ports
        with pytest.raises(ValidationError):
            MimirServerConfig(http_listen_port=0)

        with pytest.raises(ValidationError):
            MimirServerConfig(grpc_listen_port=70000)

    def test_activity_tracker_config(self):
        """Test activity tracker configuration."""
        config = MimirActivityTrackerConfig()
        assert config.filepath == "/tmp/metrics-activity.log"
        assert config.max_entries == 1024


class TestMimirLimitsConfig:
    """Test Mimir limits configuration."""

    def test_default_values(self):
        """Test default limit values."""
        limits = MimirLimitsConfig()
        assert limits.ingestion_rate == 10000
        assert limits.ingestion_burst_size == 20000
        assert limits.max_global_series_per_user == 150000
        assert limits.max_global_series_per_metric == 20000

    def test_burst_size_validation(self):
        """Test burst size validation."""
        # Valid: burst >= rate
        limits = MimirLimitsConfig(ingestion_rate=5000, ingestion_burst_size=10000)
        assert limits.ingestion_burst_size == 10000

        # Invalid: burst < rate
        with pytest.raises(ValidationError) as exc_info:
            MimirLimitsConfig(ingestion_rate=10000, ingestion_burst_size=5000)
        assert "ingestion_burst_size must be >= ingestion_rate" in str(exc_info.value)

    def test_optional_fields(self):
        """Test optional limit fields."""
        limits = MimirLimitsConfig(
            max_query_parallelism=32,
            max_cache_freshness="15m",
            compactor_blocks_retention_period="48h",
        )
        assert limits.max_query_parallelism == 32
        assert limits.max_cache_freshness == "15m"
        assert limits.compactor_blocks_retention_period == "48h"


class TestMimirDistributorConfig:
    """Test Mimir Distributor configuration."""

    def test_from_oculus_spec(self):
        """Test creating distributor config from OculusSpec."""
        config = MimirDistributorFullConfig.from_oculus_spec(
            namespace="oculus-test",
            multitenancy_enabled=True,
            s3_endpoint="http://minio.oculus-test.svc.cluster.local:9000",
            bucket_name="mimir-data",
            s3_region="us-east-1",
        )

        assert config.target == "distributor"
        assert config.multitenancy_enabled is True
        assert "consul.oculus-test" in config.distributor.ring.kvstore.consul.host
        assert config.common.storage.backend == "s3"
        assert config.common.storage.s3.endpoint == "http://minio.oculus-test.svc.cluster.local:9000"

    def test_to_yaml(self):
        """Test YAML serialization."""
        config = MimirDistributorFullConfig.from_oculus_spec(
            namespace="oculus-test",
            multitenancy_enabled=True,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )

        yaml_output = config.to_yaml()
        assert "target: distributor" in yaml_output
        assert "multitenancy_enabled: true" in yaml_output
        assert "health_check_ingesters: true" in yaml_output

        # Verify it's valid YAML
        parsed = yaml.safe_load(yaml_output)
        assert parsed["target"] == "distributor"
        assert parsed["server"]["http_listen_port"] == 8080

    def test_to_dict(self):
        """Test dictionary serialization."""
        config = MimirDistributorFullConfig.from_oculus_spec(
            namespace="oculus-test",
            multitenancy_enabled=False,
            s3_endpoint="http://minio:9000",
            bucket_name="test-bucket",
            s3_region="eu-west-1",
        )

        config_dict = config.to_dict()
        assert config_dict["target"] == "distributor"
        assert config_dict["multitenancy_enabled"] is False
        assert "namespace" not in config_dict  # Excluded field

    def test_distributor_ring_has_no_replication_factor(self):
        """Distributor ring should NOT have replication_factor, num_tokens, final_sleep."""
        config = MimirDistributorFullConfig.from_oculus_spec(
            namespace="test",
            multitenancy_enabled=True,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )
        
        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)
        
        distributor_ring = parsed["distributor"]["ring"]
        
        # These should NOT be present
        assert "replication_factor" not in distributor_ring
        assert "num_tokens" not in distributor_ring
        assert "final_sleep" not in distributor_ring
        
        # These SHOULD be present
        assert "kvstore" in distributor_ring
        assert "heartbeat_period" in distributor_ring
        assert "heartbeat_timeout" in distributor_ring


class TestMimirIngesterConfig:
    """Test Mimir Ingester configuration."""

    def test_from_oculus_spec(self):
        """Test creating ingester config from OculusSpec."""
        config = MimirIngesterFullConfig.from_oculus_spec(
            namespace="oculus-test",
            multitenancy_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="mimir-data",
            s3_region="us-east-1",
        )

        assert config.target == "ingester"
        assert config.multitenancy_enabled is True
        assert config.ingester.ring.replication_factor == 3  # Default from parameter
        assert config.ingester.ring.num_tokens == 512
        assert config.memberlist.node_name == "mimir-ingester"
        assert config.blocks_storage.backend == "s3"
        assert config.blocks_storage.tsdb.dir == "/data"

    def test_memberlist_config(self):
        """Test memberlist configuration."""
        config = MimirIngesterFullConfig.from_oculus_spec(
            namespace="test-ns",
            multitenancy_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="mimir-data",
            s3_region="us-east-1",
        )

        assert config.memberlist.randomize_node_name is True
        assert config.memberlist.bind_port == 7946
        assert "mimir-ingester.test-ns.svc.cluster.local:7946" in config.memberlist.join_members


class TestMimirQuerierConfig:
    """Test Mimir Querier configuration."""

    def test_from_oculus_spec(self):
        """Test creating querier config from OculusSpec."""
        config = MimirQuerierFullConfig.from_oculus_spec(
            namespace="oculus-test",
            multitenancy_enabled=True,
            s3_endpoint="http://mimir:9000",
            bucket_name="mimir-data",
            s3_region="us-east-1",
        )

        assert config.target == "querier"
        assert config.querier.max_concurrent == 16
        assert config.querier.timeout == "2m"
        # Mimir 3.0 uses frontend_worker.scheduler_address
        assert "mimir-query-scheduler.oculus-test" in (
            config.frontend_worker.scheduler_address
        )
        assert config.limits.max_query_parallelism == 16
        assert config.limits.max_cache_freshness == "10m"

    def test_frontend_worker_scheduler_address(self):
        """Test frontend worker scheduler address configuration."""
        config = MimirQuerierFullConfig.from_oculus_spec(
            namespace="test-ns",
            multitenancy_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="mimir-data",
            s3_region="us-east-1",
        )

        # Scheduler address should be in frontend_worker section
        assert config.frontend_worker.scheduler_address is not None
        assert "mimir-query-scheduler" in (
            config.frontend_worker.scheduler_address
        )

    def test_yaml_uses_frontend_worker_scheduler_address(self):
        """Test YAML uses frontend_worker.scheduler_address (Mimir 3.0)."""
        config = MimirQuerierFullConfig.from_oculus_spec(
            namespace="test",
            multitenancy_enabled=True,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )

        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)

        # Mimir 3.0 uses 'frontend_worker.scheduler_address'
        assert "frontend_worker" in parsed
        assert "scheduler_address" in parsed["frontend_worker"]
        # Should contain query-scheduler, not query-frontend
        assert "query-scheduler" in (
            parsed["frontend_worker"]["scheduler_address"]
        )


class TestMimirQueryFrontendConfig:
    """Test Mimir Query Frontend configuration."""

    def test_from_oculus_spec(self):
        """Test creating query frontend config from OculusSpec."""
        config = MimirQueryFrontendFullConfig.from_oculus_spec(
            namespace="oculus-test",
            multitenancy_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="mimir-data",
            s3_region="us-east-1",
        )

        assert config.target == "query-frontend"
        assert config.frontend.query_stats_enabled is True
        assert config.multitenancy_enabled is True

    def test_minimal_config(self):
        """Test that query frontend has minimal required config."""
        config = MimirQueryFrontendFullConfig.from_oculus_spec(
            namespace="test",
            multitenancy_enabled=False,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )

        yaml_output = config.to_yaml()
        # Query frontend should have fewer sections than other components
        assert "memberlist" not in yaml_output
        assert "blocks_storage" not in yaml_output


class TestMimirStoreGatewayConfig:
    """Test Mimir Store Gateway configuration."""

    def test_from_oculus_spec(self):
        """Test creating store gateway config from OculusSpec."""
        config = MimirStoreGatewayFullConfig.from_oculus_spec(
            namespace="oculus-test",
            multitenancy_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="mimir-data",
            s3_region="us-east-1",
        )

        assert config.target == "store-gateway"
        assert config.store_gateway.sharding_ring.replication_factor == 3  # Default from model
        assert config.store_gateway.sharding_ring.wait_stability_min_duration == "1m"
        assert config.memberlist.node_name == "mimir-store-gateway"
        assert config.blocks_storage.bucket_store.sync_dir == "/data/tsdb-sync"

    def test_sharding_ring_config(self):
        """Test sharding ring configuration."""
        config = MimirStoreGatewayFullConfig.from_oculus_spec(
            namespace="test-ns",
            multitenancy_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="mimir-data",
            s3_region="us-east-1",
        )

        assert config.store_gateway.sharding_ring.kvstore.store == "consul"
        assert "consul.test-ns" in config.store_gateway.sharding_ring.kvstore.consul.host


class TestMimirCompactorConfig:
    """Test Mimir Compactor configuration."""

    def test_from_oculus_spec(self):
        """Test creating compactor config from OculusSpec."""
        config = MimirCompactorFullConfig.from_oculus_spec(
            namespace="oculus-test",
            multitenancy_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="mimir-data",
            s3_region="us-east-1",
        )

        assert config.target == "compactor"
        assert config.compactor.data_dir == "/data/compactor"
        assert config.compactor.compaction_interval == "15m"
        assert config.compactor.cleanup_interval == "15m"
        assert config.compactor.tenant_cleanup_delay == "0s"
        assert config.limits.compactor_blocks_retention_period == "24h"

    def test_compactor_sharding_ring(self):
        """Test compactor sharding ring configuration."""
        config = MimirCompactorFullConfig.from_oculus_spec(
            namespace="test-ns",
            multitenancy_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="mimir-data",
            s3_region="us-east-1",
        )

        ring = config.compactor.sharding_ring
        assert ring.heartbeat_period == "15s"
        assert ring.heartbeat_timeout == "1m"
        assert ring.wait_stability_min_duration == "1m"


class TestYAMLOutputStructure:
    """Test that YAML output matches expected structure."""

    def test_distributor_yaml_structure(self):
        """Test distributor YAML structure."""
        config = MimirDistributorFullConfig.from_oculus_spec(
            namespace="test",
            multitenancy_enabled=True,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )

        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)

        # Verify structure matches Mimir expectations
        assert "target" in parsed
        assert "server" in parsed
        assert "activity_tracker" in parsed
        assert "distributor" in parsed
        assert "common" in parsed
        assert "limits" in parsed
        assert parsed["target"] == "distributor"

    def test_ingester_yaml_structure(self):
        """Test ingester YAML structure."""
        config = MimirIngesterFullConfig.from_oculus_spec(
            namespace="test",
            multitenancy_enabled=True,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )

        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)

        assert "target" in parsed
        assert "ingester" in parsed
        assert "memberlist" in parsed
        assert "blocks_storage" in parsed
        assert parsed["blocks_storage"]["tsdb"]["dir"] == "/data"

    def test_no_none_values_in_yaml(self):
        """Test that None values are excluded from YAML output."""
        config = MimirDistributorFullConfig.from_oculus_spec(
            namespace="test",
            multitenancy_enabled=True,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )

        yaml_output = config.to_yaml()
        # None values should be excluded
        assert "null" not in yaml_output.lower()
        assert "none" not in yaml_output.lower()


class TestS3ConfigEnvironmentVariables:
    """Test S3 configuration with environment variable placeholders."""

    def test_env_var_placeholders_preserved(self):
        """Test that environment variable placeholders are preserved."""
        config = MimirDistributorFullConfig.from_oculus_spec(
            namespace="test",
            multitenancy_enabled=True,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )

        yaml_output = config.to_yaml()
        # Environment variable placeholders should be preserved
        assert "${S3_ENDPOINT}" in yaml_output
        assert "${MIMIR_BUCKET_NAME:-mimir-data}" in yaml_output
        assert "${S3_REGION:-us-east-1}" in yaml_output

    def test_static_values_used(self):
        """Test that static values are used when provided."""
        config = MimirDistributorFullConfig.from_oculus_spec(
            namespace="test",
            multitenancy_enabled=True,
            s3_endpoint="http://minio.test.svc.cluster.local:9000",
            bucket_name="my-bucket",
            s3_region="eu-west-1",
        )

        yaml_output = config.to_yaml()
        assert "http://minio.test.svc.cluster.local:9000" in yaml_output
        assert "my-bucket" in yaml_output
        assert "eu-west-1" in yaml_output


class TestConfigValidation:
    """Test configuration validation."""

    def test_extra_fields_forbidden(self):
        """Test that extra fields are not allowed."""
        with pytest.raises(ValidationError) as exc_info:
            MimirServerConfig(
                http_listen_port=8080,
                grpc_listen_port=9095,
                unknown_field="should_fail",
            )
        assert "extra" in str(exc_info.value).lower() or "forbidden" in str(exc_info.value).lower()

    def test_required_fields(self):
        """Test that required fields are enforced."""
        from oculus_operator.configs.mimir.common import MimirConsulConfig

        # consul.host is required
        with pytest.raises(ValidationError):
            MimirConsulConfig()

        # Should work with required field
        config = MimirConsulConfig(host="consul.test.svc:8500")
        assert config.host == "consul.test.svc:8500"

