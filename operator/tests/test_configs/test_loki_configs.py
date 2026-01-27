"""Tests for Loki configuration models."""

import pytest
import yaml
from pydantic import ValidationError

from oculus_operator.configs.loki import (
    LokiDistributorFullConfig,
    LokiIngesterFullConfig,
    LokiQuerierFullConfig,
    LokiQueryFrontendFullConfig,
    LokiCompactorFullConfig,
    LokiLimitsConfig,
    LokiServerConfig,
    LokiSchemaConfig,
    LokiSchemaEntry,
    LokiIndexConfig,
)


class TestLokiBaseConfigs:
    """Test base Loki configuration classes."""

    def test_server_config_defaults(self):
        """Test default server configuration."""
        config = LokiServerConfig()
        assert config.http_listen_port == 3100
        assert config.grpc_listen_port == 9096
        assert config.log_level == "info"

    def test_server_config_validation(self):
        """Test server port validation."""
        # Valid ports
        config = LokiServerConfig(http_listen_port=3200, grpc_listen_port=9097)
        assert config.http_listen_port == 3200

        # Invalid ports
        with pytest.raises(ValidationError):
            LokiServerConfig(http_listen_port=0)

        with pytest.raises(ValidationError):
            LokiServerConfig(grpc_listen_port=70000)


class TestLokiSchemaConfig:
    """Test Loki schema configuration."""

    def test_default_schema(self):
        """Test default schema configuration."""
        schema = LokiSchemaConfig.default_schema()
        assert len(schema.configs) == 1
        assert schema.configs[0].schema_version == "v13"
        assert schema.configs[0].store == "tsdb"
        assert schema.configs[0].object_store == "s3"

    def test_schema_entry_with_alias(self):
        """Test schema entry with 'from' field alias."""
        entry = LokiSchemaEntry(
            from_date="2020-10-24",
            store="tsdb",
            object_store="s3",
            schema="v13",
        )
        assert entry.from_date == "2020-10-24"

        # Test YAML serialization uses 'from'
        schema_config = LokiSchemaConfig(configs=[entry])
        yaml_output = schema_config.to_yaml()
        parsed = yaml.safe_load(yaml_output)
        assert "from" in parsed["configs"][0]
        assert parsed["configs"][0]["from"] == "2020-10-24"

    def test_index_config(self):
        """Test index configuration."""
        index = LokiIndexConfig(prefix="index_", period="24h")
        assert index.prefix == "index_"
        assert index.period == "24h"


class TestLokiLimitsConfig:
    """Test Loki limits configuration."""

    def test_default_values(self):
        """Test default limit values."""
        limits = LokiLimitsConfig()
        assert limits.reject_old_samples is True
        assert limits.reject_old_samples_max_age == "168h"
        assert limits.ingestion_rate_mb == 16
        assert limits.ingestion_burst_size_mb == 32
        assert limits.per_stream_rate_limit == "3MB"
        assert limits.per_stream_rate_limit_burst == "15MB"

    def test_duration_validation(self):
        """Test duration format validation."""
        # Valid durations
        limits = LokiLimitsConfig(
            reject_old_samples_max_age="168h",
            max_query_length="721h",
        )
        assert limits.reject_old_samples_max_age == "168h"
        assert limits.max_query_length == "721h"

        # Valid duration formats
        for duration in ["60s", "30m", "24h", "7d"]:
            limits = LokiLimitsConfig(reject_old_samples_max_age=duration)
            assert limits.reject_old_samples_max_age == duration

        # Invalid duration
        with pytest.raises(ValidationError) as exc_info:
            LokiLimitsConfig(reject_old_samples_max_age="invalid")
        assert "Duration must be in format" in str(exc_info.value)

    def test_size_validation(self):
        """Test size format validation."""
        # Valid sizes
        limits = LokiLimitsConfig(
            per_stream_rate_limit="5MB",
            per_stream_rate_limit_burst="20MB",
            max_line_size="256KB",
        )
        assert limits.per_stream_rate_limit == "5MB"
        assert limits.max_line_size == "256KB"

        # Valid size formats
        for size in ["1B", "256KB", "3MB", "1GB", "1TB"]:
            limits = LokiLimitsConfig(per_stream_rate_limit=size)
            assert limits.per_stream_rate_limit == size

        # Invalid size
        with pytest.raises(ValidationError) as exc_info:
            LokiLimitsConfig(per_stream_rate_limit="invalid")
        assert "Size must be in format" in str(exc_info.value)

    def test_optional_fields(self):
        """Test optional limit fields."""
        limits = LokiLimitsConfig(
            max_streams_per_user=10000,
            max_query_parallelism=32,
            max_query_series=500,
        )
        assert limits.max_streams_per_user == 10000
        assert limits.max_query_parallelism == 32
        assert limits.max_query_series == 500


class TestLokiDistributorConfig:
    """Test Loki Distributor configuration."""

    def test_from_oculus_spec(self):
        """Test creating distributor config from OculusSpec."""
        config = LokiDistributorFullConfig.from_oculus_spec(
            namespace="oculus-test",
            auth_enabled=True,
            s3_endpoint="http://minio.oculus-test.svc.cluster.local:9000",
            bucket_name="loki-data",
            s3_region="us-east-1",
        )

        assert config.auth_enabled is True
        assert "consul.oculus-test" in config.common.ring.kvstore.consul.host
        assert config.common.path_prefix == "/loki"
        assert config.common.storage.s3.bucketnames == "loki-data"
        assert config.common.replication_factor == 3

    def test_to_yaml(self):
        """Test YAML serialization."""
        config = LokiDistributorFullConfig.from_oculus_spec(
            namespace="oculus-test",
            auth_enabled=True,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${LOKI_BUCKET_NAME:-loki-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )

        yaml_output = config.to_yaml()
        assert "auth_enabled: true" in yaml_output
        assert "schema_config:" in yaml_output
        assert "storage_config:" in yaml_output
        assert "limits_config:" in yaml_output

        # Verify it's valid YAML
        parsed = yaml.safe_load(yaml_output)
        assert parsed["auth_enabled"] is True
        assert parsed["server"]["http_listen_port"] == 3100

    def test_to_dict(self):
        """Test dictionary serialization."""
        config = LokiDistributorFullConfig.from_oculus_spec(
            namespace="oculus-test",
            auth_enabled=False,
            s3_endpoint="http://minio:9000",
            bucket_name="test-bucket",
            s3_region="eu-west-1",
        )

        config_dict = config.to_dict()
        assert config_dict["auth_enabled"] is False
        assert "namespace" not in config_dict  # Excluded field


class TestLokiIngesterConfig:
    """Test Loki Ingester configuration."""

    def test_from_oculus_spec(self):
        """Test creating ingester config from OculusSpec."""
        config = LokiIngesterFullConfig.from_oculus_spec(
            namespace="oculus-test",
            auth_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="loki-data",
            s3_region="us-east-1",
        )

        assert config.auth_enabled is True
        assert config.storage_config.filesystem is not None
        assert config.storage_config.filesystem.directory == "/loki/chunks"
        assert config.storage_config.tsdb_shipper.cache_ttl == "24h"
        assert config.storage_config.tsdb_shipper.query_ready_num_days == 7
        assert config.limits_config.max_streams_per_user == 10000
        assert config.limits_config.max_line_size == "256KB"


class TestLokiQuerierConfig:
    """Test Loki Querier configuration."""

    def test_from_oculus_spec(self):
        """Test creating querier config from OculusSpec."""
        config = LokiQuerierFullConfig.from_oculus_spec(
            namespace="oculus-test",
            auth_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="loki-data",
            s3_region="us-east-1",
        )

        assert config.auth_enabled is True
        assert config.limits_config.max_query_length == "721h"
        assert config.limits_config.max_query_parallelism == 32
        assert config.limits_config.max_query_series == 500


class TestLokiQueryFrontendConfig:
    """Test Loki Query Frontend configuration."""

    def test_from_oculus_spec(self):
        """Test creating query frontend config from OculusSpec."""
        config = LokiQueryFrontendFullConfig.from_oculus_spec(
            namespace="oculus-test",
            auth_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="loki-data",
            s3_region="us-east-1",
        )

        assert config.auth_enabled is True
        assert config.storage_config.tsdb_shipper.shared_store == "s3"
        assert config.limits_config.max_query_length == "721h"


class TestLokiCompactorConfig:
    """Test Loki Compactor configuration."""

    def test_from_oculus_spec(self):
        """Test creating compactor config from OculusSpec."""
        config = LokiCompactorFullConfig.from_oculus_spec(
            namespace="oculus-test",
            auth_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="loki-data",
            s3_region="us-east-1",
        )

        assert config.auth_enabled is True
        assert config.compactor.working_directory == "/loki/compactor"
        assert config.compactor.shared_store == "s3"
        assert config.compactor.compaction_interval == "10m"
        assert config.compactor.retention_enabled is True
        assert config.compactor.retention_delete_delay == "2h"
        assert config.compactor.retention_delete_worker_count == 150

    def test_compactor_settings(self):
        """Test compactor settings."""
        config = LokiCompactorFullConfig.from_oculus_spec(
            namespace="test",
            auth_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="loki-data",
            s3_region="us-east-1",
        )

        assert config.compactor.retention_enabled is True
        assert config.storage_config.filesystem is not None


class TestYAMLOutputStructure:
    """Test that YAML output matches expected structure."""

    def test_distributor_yaml_structure(self):
        """Test distributor YAML structure."""
        config = LokiDistributorFullConfig.from_oculus_spec(
            namespace="test",
            auth_enabled=True,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${LOKI_BUCKET_NAME:-loki-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )

        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)

        # Verify structure matches Loki expectations
        assert "auth_enabled" in parsed
        assert "server" in parsed
        assert "common" in parsed
        assert "schema_config" in parsed
        assert "storage_config" in parsed
        assert "limits_config" in parsed
        assert parsed["auth_enabled"] is True

    def test_ingester_yaml_structure(self):
        """Test ingester YAML structure."""
        config = LokiIngesterFullConfig.from_oculus_spec(
            namespace="test",
            auth_enabled=True,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${LOKI_BUCKET_NAME:-loki-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )

        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)

        assert "storage_config" in parsed
        assert "filesystem" in parsed["storage_config"]
        assert parsed["storage_config"]["filesystem"]["directory"] == "/loki/chunks"

    def test_no_none_values_in_yaml(self):
        """Test that None values are excluded from YAML output."""
        config = LokiDistributorFullConfig.from_oculus_spec(
            namespace="test",
            auth_enabled=True,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${LOKI_BUCKET_NAME:-loki-data}",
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
        config = LokiDistributorFullConfig.from_oculus_spec(
            namespace="test",
            auth_enabled=True,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${LOKI_BUCKET_NAME:-loki-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )

        yaml_output = config.to_yaml()
        # Environment variable placeholders should be preserved
        assert "${S3_ENDPOINT}" in yaml_output
        assert "${LOKI_BUCKET_NAME:-loki-data}" in yaml_output
        assert "${S3_REGION:-us-east-1}" in yaml_output

    def test_static_values_used(self):
        """Test that static values are used when provided."""
        config = LokiDistributorFullConfig.from_oculus_spec(
            namespace="test",
            auth_enabled=True,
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
            LokiServerConfig(
                http_listen_port=3100,
                grpc_listen_port=9096,
                unknown_field="should_fail",
            )
        assert "extra" in str(exc_info.value).lower() or "forbidden" in str(exc_info.value).lower()

    def test_required_fields(self):
        """Test that required fields are enforced."""
        from oculus_operator.configs.loki.common import LokiConsulConfig

        # consul.host is required
        with pytest.raises(ValidationError):
            LokiConsulConfig()

        # Should work with required field
        config = LokiConsulConfig(host="consul.test.svc:8500")
        assert config.host == "consul.test.svc:8500"


class TestLokiSpecificFeatures:
    """Test Loki-specific configuration features."""

    def test_bucketnames_plural(self):
        """Test that Loki uses 'bucketnames' (plural)."""
        config = LokiDistributorFullConfig.from_oculus_spec(
            namespace="test",
            auth_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="test-bucket",
            s3_region="us-east-1",
        )

        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)

        # Loki uses 'bucketnames' (plural)
        assert "bucketnames" in parsed["common"]["storage"]["s3"]
        assert parsed["common"]["storage"]["s3"]["bucketnames"] == "test-bucket"

    def test_s3forcepathstyle_no_underscores(self):
        """Test that Loki uses 's3forcepathstyle' (no underscores)."""
        config = LokiDistributorFullConfig.from_oculus_spec(
            namespace="test",
            auth_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="test-bucket",
            s3_region="us-east-1",
            s3_force_path_style=True,
        )

        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)

        # Loki uses 's3forcepathstyle' (no underscores)
        assert "s3forcepathstyle" in parsed["common"]["storage"]["s3"]
        assert parsed["common"]["storage"]["s3"]["s3forcepathstyle"] is True

    def test_auth_enabled_field(self):
        """Test that Loki uses 'auth_enabled' instead of 'multitenancy_enabled'."""
        config = LokiDistributorFullConfig.from_oculus_spec(
            namespace="test",
            auth_enabled=False,
            s3_endpoint="http://minio:9000",
            bucket_name="test-bucket",
            s3_region="us-east-1",
        )

        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)

        # Loki uses 'auth_enabled'
        assert "auth_enabled" in parsed
        assert parsed["auth_enabled"] is False
        # Ensure it's not using Mimir's field name
        assert "multitenancy_enabled" not in parsed

