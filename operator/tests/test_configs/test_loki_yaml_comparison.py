"""Compare YAML output from Loki Pydantic models vs. templates."""

import yaml
from oculus_operator.templates.loki_config import (
    LokiDistributorConfig as TemplateLokiDistributorConfig,
    LokiIngesterConfig as TemplateLokiIngesterConfig,
    LokiQuerierConfig as TemplateLokiQuerierConfig,
    LokiQueryFrontendConfig as TemplateLokiQueryFrontendConfig,
    LokiCompactorConfig as TemplateLokiCompactorConfig,
)
from oculus_operator.configs.loki import (
    LokiDistributorFullConfig,
    LokiIngesterFullConfig,
    LokiQuerierFullConfig,
    LokiQueryFrontendFullConfig,
    LokiCompactorFullConfig,
)
from oculus_operator.models import OculusSpec, S3StorageConfig, StorageConfig, MultitenancyConfig


def create_test_spec() -> OculusSpec:
    """Create a test OculusSpec for comparison."""
    return OculusSpec(
        storage=StorageConfig(
            s3=S3StorageConfig(
                endpoint="http://minio.oculus-test.svc.cluster.local:9000",
                region="us-east-1",
            ),
        ),
        multitenancy=MultitenancyConfig(
            enabled=True,
        ),
    )


class TestLokiDistributorYAMLComparison:
    """Compare Loki distributor YAML output."""

    def test_distributor_structure_match(self):
        """Test that distributor config structures match."""
        spec = create_test_spec()
        namespace = "oculus-test"

        # Old template approach
        old_template = TemplateLokiDistributorConfig()
        old_yaml = old_template.render(namespace, spec)
        old_parsed = yaml.safe_load(old_yaml)

        # New Pydantic approach
        new_config = LokiDistributorFullConfig.from_oculus_spec(
            namespace=namespace,
            auth_enabled=spec.multitenancy.enabled,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${LOKI_BUCKET_NAME:-loki-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )
        new_yaml = new_config.to_yaml()
        new_parsed = yaml.safe_load(new_yaml)

        # Compare key sections
        assert old_parsed["auth_enabled"] == new_parsed["auth_enabled"]
        assert old_parsed["server"] == new_parsed["server"]

        # Check common section
        assert "common" in new_parsed
        assert "path_prefix" in new_parsed["common"]
        assert new_parsed["common"]["path_prefix"] == "/loki"

        # Check schema_config
        assert "schema_config" in new_parsed
        assert "configs" in new_parsed["schema_config"]
        assert len(new_parsed["schema_config"]["configs"]) > 0

        # Check storage_config
        assert "storage_config" in new_parsed
        assert "tsdb_shipper" in new_parsed["storage_config"]

        # Check limits_config
        assert "limits_config" in new_parsed


class TestLokiIngesterYAMLComparison:
    """Compare Loki ingester YAML output."""

    def test_ingester_structure_match(self):
        """Test that ingester config structures match."""
        spec = create_test_spec()
        namespace = "oculus-test"

        # Old template approach
        old_template = TemplateLokiIngesterConfig()
        old_yaml = old_template.render(namespace, spec)
        old_parsed = yaml.safe_load(old_yaml)

        # New Pydantic approach
        new_config = LokiIngesterFullConfig.from_oculus_spec(
            namespace=namespace,
            auth_enabled=spec.multitenancy.enabled,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${LOKI_BUCKET_NAME:-loki-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )
        new_yaml = new_config.to_yaml()
        new_parsed = yaml.safe_load(new_yaml)

        # Compare key sections
        assert old_parsed["auth_enabled"] == new_parsed["auth_enabled"]
        assert old_parsed["server"] == new_parsed["server"]

        # Check storage_config with filesystem
        assert "storage_config" in new_parsed
        assert "filesystem" in new_parsed["storage_config"]
        assert new_parsed["storage_config"]["filesystem"]["directory"] == "/loki/chunks"

        # Check limits_config
        assert "limits_config" in new_parsed
        assert new_parsed["limits_config"]["max_streams_per_user"] == 10000


class TestLokiQuerierYAMLComparison:
    """Compare Loki querier YAML output."""

    def test_querier_structure_match(self):
        """Test that querier config structures match."""
        spec = create_test_spec()
        namespace = "oculus-test"

        # Old template approach
        old_template = TemplateLokiQuerierConfig()
        old_yaml = old_template.render(namespace, spec)
        old_parsed = yaml.safe_load(old_yaml)

        # New Pydantic approach
        new_config = LokiQuerierFullConfig.from_oculus_spec(
            namespace=namespace,
            auth_enabled=spec.multitenancy.enabled,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${LOKI_BUCKET_NAME:-loki-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )
        new_yaml = new_config.to_yaml()
        new_parsed = yaml.safe_load(new_yaml)

        # Compare key sections
        assert old_parsed["auth_enabled"] == new_parsed["auth_enabled"]
        assert old_parsed["server"] == new_parsed["server"]

        # Check limits_config
        assert "limits_config" in new_parsed
        assert new_parsed["limits_config"]["max_query_length"] == "721h"
        assert new_parsed["limits_config"]["max_query_parallelism"] == 32


class TestLokiQueryFrontendYAMLComparison:
    """Compare Loki query frontend YAML output."""

    def test_query_frontend_structure_match(self):
        """Test that query frontend config structures match."""
        spec = create_test_spec()
        namespace = "oculus-test"

        # Old template approach
        old_template = TemplateLokiQueryFrontendConfig()
        old_yaml = old_template.render(namespace, spec)
        old_parsed = yaml.safe_load(old_yaml)

        # New Pydantic approach
        new_config = LokiQueryFrontendFullConfig.from_oculus_spec(
            namespace=namespace,
            auth_enabled=spec.multitenancy.enabled,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${LOKI_BUCKET_NAME:-loki-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )
        new_yaml = new_config.to_yaml()
        new_parsed = yaml.safe_load(new_yaml)

        # Compare key sections
        assert old_parsed["auth_enabled"] == new_parsed["auth_enabled"]
        assert old_parsed["server"] == new_parsed["server"]

        # Check storage_config
        assert "storage_config" in new_parsed
        assert new_parsed["storage_config"]["tsdb_shipper"]["shared_store"] == "s3"


class TestLokiCompactorYAMLComparison:
    """Compare Loki compactor YAML output."""

    def test_compactor_structure_match(self):
        """Test that compactor config structures match."""
        spec = create_test_spec()
        namespace = "oculus-test"

        # Old template approach
        old_template = TemplateLokiCompactorConfig()
        old_yaml = old_template.render(namespace, spec)
        old_parsed = yaml.safe_load(old_yaml)

        # New Pydantic approach
        new_config = LokiCompactorFullConfig.from_oculus_spec(
            namespace=namespace,
            auth_enabled=spec.multitenancy.enabled,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${LOKI_BUCKET_NAME:-loki-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )
        new_yaml = new_config.to_yaml()
        new_parsed = yaml.safe_load(new_yaml)

        # Compare key sections
        assert old_parsed["auth_enabled"] == new_parsed["auth_enabled"]
        assert old_parsed["server"] == new_parsed["server"]

        # Check compactor section
        assert "compactor" in new_parsed
        assert new_parsed["compactor"]["working_directory"] == "/loki/compactor"
        assert new_parsed["compactor"]["shared_store"] == "s3"
        assert new_parsed["compactor"]["retention_enabled"] is True

