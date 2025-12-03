"""Tests for Grafana configuration models."""

import pytest
import yaml
from pydantic import ValidationError

from oculus_operator.configs.grafana import (
    GrafanaFullConfig,
    GrafanaServerConfig,
    GrafanaDatasourcesConfig,
    GrafanaDatasourceConfig,
    GrafanaJsonDataConfig,
    GrafanaPathsConfig,
    GrafanaSecurityConfig,
)


class TestGrafanaPathsConfig:
    """Test Grafana paths configuration."""

    def test_default_values(self):
        """Test default path values."""
        config = GrafanaPathsConfig()
        assert config.data == "/var/lib/grafana/data"
        assert config.logs == "/var/log/grafana"
        assert config.plugins == "/var/lib/grafana/plugins"
        assert config.provisioning == "/etc/grafana/provisioning"


class TestGrafanaServerConfig:
    """Test Grafana server configuration."""

    def test_required_domain(self):
        """Test that domain is required."""
        with pytest.raises(ValidationError):
            GrafanaServerConfig()

    def test_with_domain(self):
        """Test server config with domain."""
        config = GrafanaServerConfig(domain="grafana.example.com")
        assert config.domain == "grafana.example.com"
        assert config.http_port == 3000
        assert config.protocol == "http"
        assert config.serve_from_sub_path is False

    def test_port_validation(self):
        """Test port validation."""
        # Valid port
        config = GrafanaServerConfig(domain="test.com", http_port=8080)
        assert config.http_port == 8080

        # Invalid ports
        with pytest.raises(ValidationError):
            GrafanaServerConfig(domain="test.com", http_port=0)

        with pytest.raises(ValidationError):
            GrafanaServerConfig(domain="test.com", http_port=70000)


class TestGrafanaSecurityConfig:
    """Test Grafana security configuration."""

    def test_default_env_vars(self):
        """Test that security uses environment variables by default."""
        config = GrafanaSecurityConfig()
        assert "${GF_SECURITY_ADMIN_USER" in config.admin_user
        assert "${GF_SECURITY_ADMIN_PASSWORD}" in config.admin_password
        assert "${GF_SECURITY_SECRET_KEY}" in config.secret_key


class TestGrafanaFullConfig:
    """Test complete Grafana configuration."""

    def test_from_oculus_spec_default(self):
        """Test creating config with defaults."""
        config = GrafanaFullConfig.from_oculus_spec(namespace="oculus")
        assert config.server.domain == "grafana.oculus.local"
        assert config.server.serve_from_sub_path is False
        assert config.server.root_url == "%(protocol)s://%(domain)s:%(http_port)s/"

    def test_from_oculus_spec_with_domain(self):
        """Test creating config with custom domain."""
        config = GrafanaFullConfig.from_oculus_spec(
            namespace="oculus", domain="grafana.example.com"
        )
        assert config.server.domain == "grafana.example.com"

    def test_from_oculus_spec_with_subpath(self):
        """Test creating config with subpath."""
        config = GrafanaFullConfig.from_oculus_spec(
            namespace="oculus", subpath="/grafana"
        )
        assert config.server.serve_from_sub_path is True
        assert "/grafana/" in config.server.root_url

    def test_to_ini(self):
        """Test INI serialization."""
        config = GrafanaFullConfig.from_oculus_spec(namespace="oculus")
        ini_output = config.to_ini()

        # Check section headers
        assert "[paths]" in ini_output
        assert "[server]" in ini_output
        assert "[database]" in ini_output
        assert "[session]" in ini_output
        assert "[analytics]" in ini_output
        assert "[log]" in ini_output
        assert "[security]" in ini_output
        assert "[users]" in ini_output
        assert "[auth.anonymous]" in ini_output

        # Check some values
        assert "data = /var/lib/grafana/data" in ini_output
        assert "domain = grafana.oculus.local" in ini_output
        assert "type = sqlite3" in ini_output

    def test_ini_boolean_formatting(self):
        """Test that booleans are lowercase in INI."""
        config = GrafanaFullConfig.from_oculus_spec(namespace="oculus")
        ini_output = config.to_ini()

        # Check boolean formatting
        assert "serve_from_sub_path = false" in ini_output
        assert "allow_sign_up = false" in ini_output
        assert "check_for_updates = true" in ini_output
        assert "reporting_enabled = false" in ini_output

    def test_ini_no_none_values(self):
        """Test that None values are excluded from INI."""
        config = GrafanaFullConfig.from_oculus_spec(namespace="oculus")
        ini_output = config.to_ini()

        # None values should not appear
        assert "None" not in ini_output
        assert "null" not in ini_output.lower()


class TestGrafanaDatasourceConfig:
    """Test Grafana datasource configuration."""

    def test_mimir_datasource(self):
        """Test Mimir datasource creation."""
        ds = GrafanaDatasourceConfig(
            name="Mimir",
            type="prometheus",
            url="http://mimir:8080",
            isDefault=True,
        )
        assert ds.name == "Mimir"
        assert ds.type == "prometheus"
        assert ds.access == "proxy"
        assert ds.isDefault is True

    def test_datasource_with_json_data(self):
        """Test datasource with jsonData."""
        ds = GrafanaDatasourceConfig(
            name="Loki",
            type="loki",
            url="http://loki:3100",
            jsonData=GrafanaJsonDataConfig(maxLines=1000),
        )
        assert ds.jsonData.maxLines == 1000


class TestGrafanaDatasourcesConfig:
    """Test Grafana datasources provisioning configuration."""

    def test_for_namespace(self):
        """Test creating datasources for a namespace."""
        config = GrafanaDatasourcesConfig.for_namespace(
            namespace="oculus", multitenancy_enabled=False
        )

        assert config.apiVersion == 1
        assert len(config.datasources) == 3

        # Check datasource names
        ds_names = [ds.name for ds in config.datasources]
        assert "Mimir" in ds_names
        assert "Loki" in ds_names
        assert "Tempo" in ds_names

    def test_mimir_datasource_settings(self):
        """Test Mimir datasource settings."""
        # Test with gateway (default)
        config_gateway = GrafanaDatasourcesConfig.for_namespace(
            namespace="oculus", multitenancy_enabled=False, use_gateway=True
        )
        mimir_gateway = next(ds for ds in config_gateway.datasources if ds.name == "Mimir")
        assert mimir_gateway.type == "prometheus"
        assert mimir_gateway.isDefault is True
        assert "oculus-gateway.oculus.svc.cluster.local" in mimir_gateway.url
        assert mimir_gateway.jsonData.httpMethod == "POST"
        assert mimir_gateway.jsonData.prometheusType == "mimir"
        assert mimir_gateway.jsonData.httpHeaderName1 == "X-Scope-OrgID"
        assert mimir_gateway.secureJsonData.httpHeaderValue1 == "default"
        
        # Test with direct connection
        config_direct = GrafanaDatasourcesConfig.for_namespace(
            namespace="oculus", multitenancy_enabled=False, use_gateway=False
        )
        mimir_direct = next(ds for ds in config_direct.datasources if ds.name == "Mimir")
        assert "mimir-query-frontend.oculus.svc.cluster.local:8080" in mimir_direct.url
        assert mimir_direct.jsonData.prometheusType == "mimir"

    def test_loki_datasource_settings(self):
        """Test Loki datasource settings."""
        config = GrafanaDatasourcesConfig.for_namespace(
            namespace="oculus", multitenancy_enabled=False, use_gateway=False
        )

        loki = next(ds for ds in config.datasources if ds.name == "Loki")
        assert loki.type == "loki"
        assert "loki-query-frontend.oculus.svc.cluster.local:3100" in loki.url
        assert loki.jsonData.maxLines == 1000

    def test_tempo_datasource_settings(self):
        """Test Tempo datasource settings."""
        config = GrafanaDatasourcesConfig.for_namespace(
            namespace="oculus", multitenancy_enabled=False, use_gateway=False
        )

        tempo = next(ds for ds in config.datasources if ds.name == "Tempo")
        assert tempo.type == "tempo"
        assert tempo.uid == "tempo"
        assert "tempo-querier.oculus.svc.cluster.local:3200" in tempo.url
        assert tempo.jsonData.httpMethod == "GET"

    def test_tempo_traces_to_logs(self):
        """Test Tempo traces to logs correlation."""
        config = GrafanaDatasourcesConfig.for_namespace(
            namespace="oculus", multitenancy_enabled=False
        )

        tempo = next(ds for ds in config.datasources if ds.name == "Tempo")
        assert tempo.jsonData.tracesToLogsV2 is not None
        assert tempo.jsonData.tracesToLogsV2.datasourceUid == "loki"
        assert "job" in tempo.jsonData.tracesToLogsV2.tags
        assert "namespace" in tempo.jsonData.tracesToLogsV2.tags

    def test_tempo_traces_to_metrics(self):
        """Test Tempo traces to metrics correlation."""
        config = GrafanaDatasourcesConfig.for_namespace(
            namespace="oculus", multitenancy_enabled=False
        )

        tempo = next(ds for ds in config.datasources if ds.name == "Tempo")
        assert tempo.jsonData.tracesToMetrics is not None
        assert tempo.jsonData.tracesToMetrics.datasourceUid == "mimir"
        assert len(tempo.jsonData.tracesToMetrics.queries) > 0

    def test_mimir_exemplars(self):
        """Test Mimir exemplar configuration."""
        config = GrafanaDatasourcesConfig.for_namespace(
            namespace="oculus", multitenancy_enabled=False
        )

        mimir = next(ds for ds in config.datasources if ds.name == "Mimir")
        assert mimir.jsonData.exemplarTraceIdDestinations is not None
        assert len(mimir.jsonData.exemplarTraceIdDestinations) == 1
        assert mimir.jsonData.exemplarTraceIdDestinations[0].datasourceUid == "tempo"

    def test_multitenancy_headers(self):
        """Test multitenancy header configuration."""
        config = GrafanaDatasourcesConfig.for_namespace(
            namespace="oculus", multitenancy_enabled=True, default_tenant="default"
        )

        # Mimir always has tenant header set to "default"
        mimir = next(ds for ds in config.datasources if ds.name == "Mimir")
        assert mimir.jsonData.httpHeaderName1 == "X-Scope-OrgID"
        assert mimir.secureJsonData is not None
        assert mimir.secureJsonData.httpHeaderValue1 == "default"

        # Loki and Tempo use environment variable format when multitenancy enabled
        for ds in config.datasources:
            if ds.name in ["Loki", "Tempo"]:
                assert ds.jsonData.httpHeaderName1 == "X-Scope-OrgID"
                assert ds.secureJsonData is not None
                assert "DEFAULT_TENANT_ID" in ds.secureJsonData.httpHeaderValue1

    def test_multitenancy_disabled(self):
        """Test tenant header behavior when multitenancy disabled."""
        config = GrafanaDatasourcesConfig.for_namespace(
            namespace="oculus", multitenancy_enabled=False
        )

        # Mimir ALWAYS has tenant header set to "default"
        mimir = next(ds for ds in config.datasources if ds.name == "Mimir")
        assert mimir.jsonData.httpHeaderName1 == "X-Scope-OrgID"
        assert mimir.secureJsonData is not None
        assert mimir.secureJsonData.httpHeaderValue1 == "default"

        # Loki and Tempo should NOT have headers when multitenancy disabled
        for ds in config.datasources:
            if ds.name in ["Loki", "Tempo"]:
                # These should not have tenant headers when multitenancy disabled
                assert ds.jsonData.httpHeaderName1 is None or ds.secureJsonData is None

    def test_to_yaml(self):
        """Test YAML serialization."""
        config = GrafanaDatasourcesConfig.for_namespace(
            namespace="oculus", multitenancy_enabled=False
        )

        yaml_output = config.to_yaml()
        assert "apiVersion: 1" in yaml_output
        assert "datasources:" in yaml_output

        # Verify it's valid YAML
        parsed = yaml.safe_load(yaml_output)
        assert parsed["apiVersion"] == 1
        assert len(parsed["datasources"]) == 3

    def test_yaml_structure(self):
        """Test that YAML maintains proper structure."""
        config = GrafanaDatasourcesConfig.for_namespace(
            namespace="oculus", multitenancy_enabled=False
        )

        yaml_output = config.to_yaml()
        parsed = yaml.safe_load(yaml_output)

        # Check Mimir structure
        mimir = next(ds for ds in parsed["datasources"] if ds["name"] == "Mimir")
        assert "jsonData" in mimir
        assert "exemplarTraceIdDestinations" in mimir["jsonData"]

        # Check Tempo structure
        tempo = next(ds for ds in parsed["datasources"] if ds["name"] == "Tempo")
        assert "jsonData" in tempo
        assert "tracesToLogsV2" in tempo["jsonData"]
        assert "tracesToMetrics" in tempo["jsonData"]


class TestGrafanaConfigValidation:
    """Test configuration validation."""

    def test_extra_fields_forbidden(self):
        """Test that extra fields are not allowed."""
        with pytest.raises(ValidationError):
            GrafanaPathsConfig(
                data="/var/lib/grafana/data",
                logs="/var/log/grafana",
                unknown_field="should_fail",
            )

    def test_invalid_datasource_type(self):
        """Test that invalid datasource types are rejected."""
        with pytest.raises(ValidationError):
            GrafanaDatasourceConfig(
                name="Invalid",
                type="invalid_type",
                url="http://example.com",
            )


class TestGrafanaNamespaceIntegration:
    """Test namespace-aware configuration."""

    def test_namespace_in_urls(self):
        """Test that namespace is properly used in datasource URLs."""
        config = GrafanaDatasourcesConfig.for_namespace(
            namespace="test-namespace", multitenancy_enabled=False
        )

        for ds in config.datasources:
            assert "test-namespace.svc.cluster.local" in ds.url

    def test_namespace_in_domain(self):
        """Test that namespace is properly used in Grafana domain."""
        config = GrafanaFullConfig.from_oculus_spec(namespace="test-namespace")
        assert config.server.domain == "grafana.test-namespace.local"


class TestGrafanaConfigFormat:
    """Test configuration format specifics."""

    def test_ini_format_structure(self):
        """Test INI format structure."""
        config = GrafanaFullConfig.from_oculus_spec(namespace="test")
        ini_output = config.to_ini()

        # Check INI structure with sections separated by blank lines
        sections = ini_output.split("\n\n")
        assert len(sections) == 9  # 9 sections

        # Each section should start with [section_name]
        for section in sections:
            assert section.startswith("[")

    def test_yaml_format_for_datasources(self):
        """Test YAML format for datasources."""
        config = GrafanaDatasourcesConfig.for_namespace(namespace="test")
        yaml_output = config.to_yaml()

        # Should be valid YAML
        parsed = yaml.safe_load(yaml_output)
        assert isinstance(parsed, dict)
        assert "datasources" in parsed
        assert isinstance(parsed["datasources"], list)


class TestEnvironmentVariablePlaceholders:
    """Test environment variable placeholder preservation."""

    def test_security_env_vars(self):
        """Test security environment variables."""
        config = GrafanaFullConfig.from_oculus_spec(namespace="test")
        ini_output = config.to_ini()

        # Environment variables should be preserved
        assert "${GF_SECURITY_ADMIN_USER" in ini_output
        assert "${GF_SECURITY_ADMIN_PASSWORD}" in ini_output
        assert "${GF_SECURITY_SECRET_KEY}" in ini_output

    def test_tenant_id_env_vars(self):
        """Test tenant ID environment variables in datasources."""
        config = GrafanaDatasourcesConfig.for_namespace(
            namespace="test", multitenancy_enabled=True, default_tenant="mytenant"
        )

        yaml_output = config.to_yaml()
        # Check that environment variable placeholders are preserved
        assert "MYTENANT_TENANT_ID" in yaml_output


class TestGrafanaCorrelations:
    """Test Grafana datasource correlations."""

    def test_tempo_to_loki_correlation(self):
        """Test that Tempo can correlate to Loki."""
        config = GrafanaDatasourcesConfig.for_namespace(namespace="test")
        tempo = next(ds for ds in config.datasources if ds.name == "Tempo")

        assert tempo.jsonData.tracesToLogsV2.datasourceUid == "loki"

    def test_tempo_to_mimir_correlation(self):
        """Test that Tempo can correlate to Mimir."""
        config = GrafanaDatasourcesConfig.for_namespace(namespace="test")
        tempo = next(ds for ds in config.datasources if ds.name == "Tempo")

        assert tempo.jsonData.tracesToMetrics.datasourceUid == "mimir"

    def test_mimir_to_tempo_exemplars(self):
        """Test that Mimir can link to Tempo via exemplars."""
        config = GrafanaDatasourcesConfig.for_namespace(namespace="test")
        mimir = next(ds for ds in config.datasources if ds.name == "Mimir")

        exemplar_dest = mimir.jsonData.exemplarTraceIdDestinations[0]
        assert exemplar_dest.datasourceUid == "tempo"
        assert exemplar_dest.name == "traceID"

