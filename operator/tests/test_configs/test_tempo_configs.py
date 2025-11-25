"""Tests for Tempo configuration models."""

import pytest
import yaml
from pydantic import ValidationError

from oculus_operator.configs.tempo import (
    TempoDistributorFullConfig,
    TempoIngesterFullConfig,
    TempoQuerierFullConfig,
    TempoCompactorFullConfig,
    TempoServerConfig,
    TempoMemberlistConfig,
    TempoBlockConfig,
    TempoReceiversConfig,
    TempoMetricsGeneratorConfig,
)
from oculus_operator.configs.tempo.ingester import TempoIngesterSettings


class TestTempoBaseConfigs:
    """Test base Tempo configuration classes."""

    def test_server_config_defaults(self):
        """Test default server configuration."""
        config = TempoServerConfig()
        assert config.http_listen_port == 3200
        assert config.grpc_listen_port == 9095
        assert config.log_level == "info"

    def test_server_config_validation(self):
        """Test server port validation."""
        # Valid ports
        config = TempoServerConfig(http_listen_port=3201, grpc_listen_port=9096)
        assert config.http_listen_port == 3201

        # Invalid ports
        with pytest.raises(ValidationError):
            TempoServerConfig(http_listen_port=0)

        with pytest.raises(ValidationError):
            TempoServerConfig(grpc_listen_port=70000)

    def test_memberlist_for_namespace(self):
        """Test memberlist config generation."""
        config = TempoMemberlistConfig.for_namespace("test-ns")
        assert len(config.join_members) == 4
        assert "tempo-distributor.test-ns.svc.cluster.local:7946" in config.join_members
        assert "tempo-ingester.test-ns.svc.cluster.local:7946" in config.join_members
        assert config.bind_port == 7946


class TestTempoBlockConfig:
    """Test Tempo block configuration."""

    def test_default_values(self):
        """Test default block configuration."""
        config = TempoBlockConfig()
        assert config.bloom_filter_false_positive == 0.05

    def test_bloom_filter_validation(self):
        """Test bloom filter false positive validation."""
        # Valid false positive rate
        config = TempoBlockConfig(bloom_filter_false_positive=0.01)
        assert config.bloom_filter_false_positive == 0.01

        # Valid but warning threshold
        config = TempoBlockConfig(bloom_filter_false_positive=0.09)
        assert config.bloom_filter_false_positive == 0.09

        # Too high false positive rate
        with pytest.raises(ValidationError) as exc_info:
            TempoBlockConfig(bloom_filter_false_positive=0.2)
        assert "should be <= 0.1" in str(exc_info.value)


class TestTempoIngesterSettings:
    """Test Tempo ingester settings."""

    def test_default_values(self):
        """Test default ingester settings."""
        settings = TempoIngesterSettings()
        assert settings.max_block_duration == "5m"
        assert settings.max_block_bytes == 1073741824  # 1GB
        assert settings.trace_idle_period == "10s"
        assert settings.flush_check_period == "10s"
        assert settings.concurrent_flushes == 4

    def test_block_duration_validation(self):
        """Test block duration validation."""
        # Valid duration
        settings = TempoIngesterSettings(max_block_duration="30m")
        assert settings.max_block_duration == "30m"

        settings = TempoIngesterSettings(max_block_duration="5m")
        assert settings.max_block_duration == "5m"

        # Too short duration
        with pytest.raises(ValidationError) as exc_info:
            TempoIngesterSettings(max_block_duration="1m")
        assert "at least 5m" in str(exc_info.value)


class TestTempoReceiversConfig:
    """Test Tempo receivers configuration."""

    def test_default_receivers(self):
        """Test default receiver endpoints."""
        receivers = TempoReceiversConfig()

        # OTLP
        assert receivers.otlp.protocols.grpc.endpoint == "0.0.0.0:4317"
        assert receivers.otlp.protocols.http.endpoint == "0.0.0.0:4318"

        # Jaeger
        assert receivers.jaeger.protocols.thrift_http.endpoint == "0.0.0.0:14268"
        assert receivers.jaeger.protocols.grpc.endpoint == "0.0.0.0:14250"

        # Zipkin
        assert receivers.zipkin.endpoint == "0.0.0.0:9411"


class TestTempoMetricsGeneratorConfig:
    """Test Tempo metrics generator configuration."""

    def test_for_namespace(self):
        """Test metrics generator config generation."""
        config = TempoMetricsGeneratorConfig.for_namespace("test-ns")

        assert config.registry.external_labels["source"] == "tempo"
        assert config.registry.external_labels["cluster"] == "oculus"
        assert config.storage.path == "/var/tempo/generator/wal"
        assert len(config.storage.remote_write) == 1
        assert (
            "mimir-distributor.test-ns.svc.cluster.local:8080"
            in config.storage.remote_write[0].url
        )
        assert config.storage.remote_write[0].send_exemplars is True


class TestTempoDistributorConfig:
    """Test Tempo Distributor configuration."""

    def test_from_oculus_spec(self):
        """Test creating distributor config from OculusSpec."""
        config = TempoDistributorFullConfig.from_oculus_spec(
            namespace="oculus-test",
            s3_endpoint="http://minio.oculus-test.svc.cluster.local:9000",
            bucket_name="tempo-data",
            s3_region="us-east-1",
        )

        assert config.storage.trace.backend == "s3"
        assert config.storage.trace.s3.bucket == "tempo-data"
        assert len(config.memberlist.join_members) == 4
        assert config.distributor.receivers is not None

    def test_to_yaml(self):
        """Test YAML serialization."""
        config = TempoDistributorFullConfig.from_oculus_spec(
            namespace="oculus-test",
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${TEMPO_BUCKET_NAME:-tempo-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )

        yaml_output = config.to_yaml()
        assert "server:" in yaml_output
        assert "distributor:" in yaml_output
        assert "memberlist:" in yaml_output
        assert "storage:" in yaml_output
        assert "metrics_generator:" in yaml_output

        # Verify it's valid YAML
        parsed = yaml.safe_load(yaml_output)
        assert parsed["server"]["http_listen_port"] == 3200

    def test_receivers_in_config(self):
        """Test that receivers are included in distributor config."""
        config = TempoDistributorFullConfig.from_oculus_spec(
            namespace="test",
            s3_endpoint="http://minio:9000",
            bucket_name="tempo-data",
            s3_region="us-east-1",
        )

        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)

        assert "distributor" in parsed
        assert "receivers" in parsed["distributor"]
        assert "otlp" in parsed["distributor"]["receivers"]
        assert "jaeger" in parsed["distributor"]["receivers"]
        assert "zipkin" in parsed["distributor"]["receivers"]


class TestTempoIngesterConfig:
    """Test Tempo Ingester configuration."""

    def test_from_oculus_spec(self):
        """Test creating ingester config from OculusSpec."""
        config = TempoIngesterFullConfig.from_oculus_spec(
            namespace="oculus-test",
            s3_endpoint="http://minio:9000",
            bucket_name="tempo-data",
            s3_region="us-east-1",
        )

        assert config.storage.trace.backend == "s3"
        assert config.ingester.max_block_duration == "5m"
        assert config.ingester.max_block_bytes == 1073741824

    def test_ingester_settings(self):
        """Test ingester-specific settings."""
        config = TempoIngesterFullConfig.from_oculus_spec(
            namespace="test",
            s3_endpoint="http://minio:9000",
            bucket_name="tempo-data",
            s3_region="us-east-1",
        )

        assert config.ingester.trace_idle_period == "10s"
        assert config.ingester.flush_check_period == "10s"
        assert config.ingester.concurrent_flushes == 4


class TestTempoQuerierConfig:
    """Test Tempo Querier configuration."""

    def test_from_oculus_spec(self):
        """Test creating querier config from OculusSpec."""
        config = TempoQuerierFullConfig.from_oculus_spec(
            namespace="oculus-test",
            s3_endpoint="http://minio:9000",
            bucket_name="tempo-data",
            s3_region="us-east-1",
        )

        assert config.storage.trace.backend == "s3"
        assert config.querier.max_concurrent_queries == 20

    def test_querier_settings(self):
        """Test querier-specific settings."""
        config = TempoQuerierFullConfig.from_oculus_spec(
            namespace="test",
            s3_endpoint="http://minio:9000",
            bucket_name="tempo-data",
            s3_region="us-east-1",
        )

        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)

        assert "querier" in parsed
        assert parsed["querier"]["max_concurrent_queries"] == 20


class TestTempoCompactorConfig:
    """Test Tempo Compactor configuration."""

    def test_from_oculus_spec(self):
        """Test creating compactor config from OculusSpec."""
        config = TempoCompactorFullConfig.from_oculus_spec(
            namespace="oculus-test",
            s3_endpoint="http://minio:9000",
            bucket_name="tempo-data",
            s3_region="us-east-1",
        )

        assert config.storage.trace.backend == "s3"
        assert config.compactor.compaction.block_retention == "336h"
        assert config.compactor.compaction.compacted_block_retention == "1h"

    def test_compaction_settings(self):
        """Test compaction-specific settings."""
        config = TempoCompactorFullConfig.from_oculus_spec(
            namespace="test",
            s3_endpoint="http://minio:9000",
            bucket_name="tempo-data",
            s3_region="us-east-1",
        )

        assert config.compactor.compaction.retention_concurrency == 10
        assert config.compactor.compaction.max_compaction_objects == 1000000
        assert config.compactor.compaction.max_block_bytes == 1073741824


class TestYAMLOutputStructure:
    """Test that YAML output matches expected structure."""

    def test_distributor_yaml_structure(self):
        """Test distributor YAML structure."""
        config = TempoDistributorFullConfig.from_oculus_spec(
            namespace="test",
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${TEMPO_BUCKET_NAME:-tempo-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )

        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)

        # Verify structure matches Tempo expectations
        assert "server" in parsed
        assert "distributor" in parsed
        assert "memberlist" in parsed
        assert "storage" in parsed
        assert "metrics_generator" in parsed

        # Check storage.trace hierarchy
        assert "trace" in parsed["storage"]
        assert "backend" in parsed["storage"]["trace"]
        assert "s3" in parsed["storage"]["trace"]

    def test_no_none_values_in_yaml(self):
        """Test that None values are excluded from YAML output."""
        config = TempoDistributorFullConfig.from_oculus_spec(
            namespace="test",
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${TEMPO_BUCKET_NAME:-tempo-data}",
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
        config = TempoDistributorFullConfig.from_oculus_spec(
            namespace="test",
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${TEMPO_BUCKET_NAME:-tempo-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )

        yaml_output = config.to_yaml()
        # Environment variable placeholders should be preserved
        assert "${S3_ENDPOINT}" in yaml_output
        assert "${TEMPO_BUCKET_NAME:-tempo-data}" in yaml_output
        assert "${S3_REGION:-us-east-1}" in yaml_output

    def test_static_values_used(self):
        """Test that static values are used when provided."""
        config = TempoDistributorFullConfig.from_oculus_spec(
            namespace="test",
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
            TempoServerConfig(
                http_listen_port=3200,
                grpc_listen_port=9095,
                unknown_field="should_fail",
            )
        assert "extra" in str(exc_info.value).lower() or "forbidden" in str(exc_info.value).lower()


class TestTempoSpecificFeatures:
    """Test Tempo-specific configuration features."""

    def test_bucket_field_name(self):
        """Test that Tempo uses 'bucket' (not 'bucket_name' or 'bucketnames')."""
        config = TempoDistributorFullConfig.from_oculus_spec(
            namespace="test",
            s3_endpoint="http://minio:9000",
            bucket_name="test-bucket",
            s3_region="us-east-1",
        )

        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)

        # Tempo uses 'bucket' (singular, no underscore)
        assert "bucket" in parsed["storage"]["trace"]["s3"]
        assert parsed["storage"]["trace"]["s3"]["bucket"] == "test-bucket"

    def test_storage_trace_hierarchy(self):
        """Test that Tempo uses storage.trace hierarchy."""
        config = TempoDistributorFullConfig.from_oculus_spec(
            namespace="test",
            s3_endpoint="http://minio:9000",
            bucket_name="test-bucket",
            s3_region="us-east-1",
        )

        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)

        # Tempo uses storage.trace hierarchy
        assert "storage" in parsed
        assert "trace" in parsed["storage"]
        assert "backend" in parsed["storage"]["trace"]

    def test_receivers_only_in_distributor(self):
        """Test that receivers only appear in distributor config."""
        distributor = TempoDistributorFullConfig.from_oculus_spec(
            namespace="test",
            s3_endpoint="http://minio:9000",
            bucket_name="test-bucket",
            s3_region="us-east-1",
        )

        ingester = TempoIngesterFullConfig.from_oculus_spec(
            namespace="test",
            s3_endpoint="http://minio:9000",
            bucket_name="test-bucket",
            s3_region="us-east-1",
        )

        dist_yaml = yaml.safe_load(distributor.to_yaml())
        ing_yaml = yaml.safe_load(ingester.to_yaml())

        # Distributor has receivers
        assert "distributor" in dist_yaml
        assert "receivers" in dist_yaml["distributor"]

        # Ingester doesn't have distributor section
        assert "distributor" not in ing_yaml

    def test_metrics_generator_only_in_distributor(self):
        """Test that metrics_generator only appears in distributor config."""
        distributor = TempoDistributorFullConfig.from_oculus_spec(
            namespace="test",
            s3_endpoint="http://minio:9000",
            bucket_name="test-bucket",
            s3_region="us-east-1",
        )

        ingester = TempoIngesterFullConfig.from_oculus_spec(
            namespace="test",
            s3_endpoint="http://minio:9000",
            bucket_name="test-bucket",
            s3_region="us-east-1",
        )

        dist_yaml = yaml.safe_load(distributor.to_yaml())
        ing_yaml = yaml.safe_load(ingester.to_yaml())

        # Distributor has metrics_generator
        assert "metrics_generator" in dist_yaml

        # Ingester doesn't have metrics_generator
        assert "metrics_generator" not in ing_yaml

