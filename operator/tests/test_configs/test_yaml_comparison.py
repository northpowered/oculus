"""Compare YAML output from Pydantic models vs. templates."""

import yaml
from oculus_operator.templates.mimir_config import (
    MimirDistributorConfig as TemplateDistributorConfig,
    MimirIngesterConfig as TemplateIngesterConfig,
    MimirQuerierConfig as TemplateQuerierConfig,
    MimirQueryFrontendConfig as TemplateQueryFrontendConfig,
    MimirStoreGatewayConfig as TemplateStoreGatewayConfig,
    MimirCompactorConfig as TemplateCompactorConfig,
)
from oculus_operator.configs.mimir import (
    MimirDistributorFullConfig,
    MimirIngesterFullConfig,
    MimirQuerierFullConfig,
    MimirQueryFrontendFullConfig,
    MimirStoreGatewayFullConfig,
    MimirCompactorFullConfig,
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


class TestDistributorYAMLComparison:
    """Compare distributor YAML output."""

    def test_distributor_structure_match(self):
        """Test that distributor config structures match."""
        spec = create_test_spec()
        namespace = "oculus-test"

        # Old template approach
        old_template = TemplateDistributorConfig()
        old_yaml = old_template.render(namespace, spec)
        old_parsed = yaml.safe_load(old_yaml)

        # New Pydantic approach
        new_config = MimirDistributorFullConfig.from_oculus_spec(
            namespace=namespace,
            multitenancy_enabled=spec.multitenancy.enabled,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )
        new_yaml = new_config.to_yaml()
        new_parsed = yaml.safe_load(new_yaml)

        # Compare key sections
        assert old_parsed["target"] == new_parsed["target"]
        assert old_parsed["server"] == new_parsed["server"]
        assert old_parsed["activity_tracker"] == new_parsed["activity_tracker"]
        assert old_parsed["multitenancy_enabled"] == new_parsed["multitenancy_enabled"]

        # Check distributor section
        assert "distributor" in new_parsed
        assert "pool" in new_parsed["distributor"]
        assert "ring" in new_parsed["distributor"]

        # Check common storage
        assert "common" in new_parsed
        assert "storage" in new_parsed["common"]
        assert new_parsed["common"]["storage"]["backend"] == "s3"

        # Check limits
        assert "limits" in new_parsed
        assert new_parsed["limits"]["ingestion_rate"] == 10000


class TestIngesterYAMLComparison:
    """Compare ingester YAML output."""

    def test_ingester_structure_match(self):
        """Test that ingester config structures match."""
        spec = create_test_spec()
        namespace = "oculus-test"

        # Old template approach
        old_template = TemplateIngesterConfig()
        old_yaml = old_template.render(namespace, spec)
        old_parsed = yaml.safe_load(old_yaml)

        # New Pydantic approach
        new_config = MimirIngesterFullConfig.from_oculus_spec(
            namespace=namespace,
            multitenancy_enabled=spec.multitenancy.enabled,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )
        new_yaml = new_config.to_yaml()
        new_parsed = yaml.safe_load(new_yaml)

        # Compare key sections
        assert old_parsed["target"] == new_parsed["target"]
        assert old_parsed["server"] == new_parsed["server"]
        assert old_parsed["multitenancy_enabled"] == new_parsed["multitenancy_enabled"]

        # Check ingester ring
        assert "ingester" in new_parsed
        assert "ring" in new_parsed["ingester"]
        assert new_parsed["ingester"]["ring"]["replication_factor"] == 1
        assert new_parsed["ingester"]["ring"]["num_tokens"] == 512

        # Check memberlist
        assert "memberlist" in new_parsed
        assert new_parsed["memberlist"]["node_name"] == "mimir-ingester"
        assert new_parsed["memberlist"]["bind_port"] == 7946

        # Check blocks_storage
        assert "blocks_storage" in new_parsed
        assert new_parsed["blocks_storage"]["tsdb"]["dir"] == "/data"


class TestQuerierYAMLComparison:
    """Compare querier YAML output."""

    def test_querier_structure_match(self):
        """Test that querier config structures match."""
        spec = create_test_spec()
        namespace = "oculus-test"

        # Old template approach
        old_template = TemplateQuerierConfig()
        old_yaml = old_template.render(namespace, spec)
        old_parsed = yaml.safe_load(old_yaml)

        # New Pydantic approach
        new_config = MimirQuerierFullConfig.from_oculus_spec(
            namespace=namespace,
            multitenancy_enabled=spec.multitenancy.enabled,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )
        new_yaml = new_config.to_yaml()
        new_parsed = yaml.safe_load(new_yaml)

        # Compare key sections
        assert old_parsed["target"] == new_parsed["target"]
        assert old_parsed["server"] == new_parsed["server"]

        # Check querier settings
        assert "querier" in new_parsed
        assert new_parsed["querier"]["max_concurrent"] == 16
        assert new_parsed["querier"]["timeout"] == "2m"

        # Check frontend_worker
        assert "frontend_worker" in new_parsed
        assert new_parsed["frontend_worker"]["parallelism"] == 4


class TestQueryFrontendYAMLComparison:
    """Compare query frontend YAML output."""

    def test_query_frontend_structure_match(self):
        """Test that query frontend config structures match."""
        spec = create_test_spec()
        namespace = "oculus-test"

        # Old template approach
        old_template = TemplateQueryFrontendConfig()
        old_yaml = old_template.render(namespace, spec)
        old_parsed = yaml.safe_load(old_yaml)

        # New Pydantic approach
        new_config = MimirQueryFrontendFullConfig.from_oculus_spec(
            namespace=namespace,
            multitenancy_enabled=spec.multitenancy.enabled,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )
        new_yaml = new_config.to_yaml()
        new_parsed = yaml.safe_load(new_yaml)

        # Compare key sections
        assert old_parsed["target"] == new_parsed["target"]
        assert old_parsed["server"] == new_parsed["server"]
        assert old_parsed["multitenancy_enabled"] == new_parsed["multitenancy_enabled"]

        # Check frontend settings
        assert "frontend" in new_parsed
        assert new_parsed["frontend"]["query_stats_enabled"] is True


class TestStoreGatewayYAMLComparison:
    """Compare store gateway YAML output."""

    def test_store_gateway_structure_match(self):
        """Test that store gateway config structures match."""
        spec = create_test_spec()
        namespace = "oculus-test"

        # Old template approach
        old_template = TemplateStoreGatewayConfig()
        old_yaml = old_template.render(namespace, spec)
        old_parsed = yaml.safe_load(old_yaml)

        # New Pydantic approach
        new_config = MimirStoreGatewayFullConfig.from_oculus_spec(
            namespace=namespace,
            multitenancy_enabled=spec.multitenancy.enabled,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )
        new_yaml = new_config.to_yaml()
        new_parsed = yaml.safe_load(new_yaml)

        # Compare key sections
        assert old_parsed["target"] == new_parsed["target"]
        assert old_parsed["server"] == new_parsed["server"]

        # Check store_gateway
        assert "store_gateway" in new_parsed
        assert "sharding_ring" in new_parsed["store_gateway"]
        assert new_parsed["store_gateway"]["sharding_ring"]["replication_factor"] == 1


class TestCompactorYAMLComparison:
    """Compare compactor YAML output."""

    def test_compactor_structure_match(self):
        """Test that compactor config structures match."""
        spec = create_test_spec()
        namespace = "oculus-test"

        # Old template approach
        old_template = TemplateCompactorConfig()
        old_yaml = old_template.render(namespace, spec)
        old_parsed = yaml.safe_load(old_yaml)

        # New Pydantic approach
        new_config = MimirCompactorFullConfig.from_oculus_spec(
            namespace=namespace,
            multitenancy_enabled=spec.multitenancy.enabled,
            s3_endpoint="${S3_ENDPOINT}",
            bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
            s3_region="${S3_REGION:-us-east-1}",
        )
        new_yaml = new_config.to_yaml()
        new_parsed = yaml.safe_load(new_yaml)

        # Compare key sections
        assert old_parsed["target"] == new_parsed["target"]
        assert old_parsed["server"] == new_parsed["server"]

        # Check compactor settings
        assert "compactor" in new_parsed
        assert new_parsed["compactor"]["data_dir"] == "/data/compactor"
        assert new_parsed["compactor"]["compaction_interval"] == "15m"
        assert new_parsed["compactor"]["cleanup_interval"] == "15m"

        # Check retention period in limits
        assert "limits" in new_parsed
        assert new_parsed["limits"]["compactor_blocks_retention_period"] == "24h"

