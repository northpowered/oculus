"""Tests for Traefik configuration models."""

import pytest
import yaml
from pydantic import ValidationError
from oculus_operator.configs.traefik import (
    TraefikStaticConfig,
    TraefikDynamicConfig,
    TraefikRouterConfig,
    TraefikServerConfig,
    TraefikEntryPointConfig,
    TraefikTLSConfig,
    TraefikMiddlewareConfig,
    TraefikHeadersMiddlewareConfig,
)


class TestTraefikStaticConfig:
    """Tests for Traefik static configuration."""

    def test_from_oculus_spec_defaults(self):
        """Test static config generation with defaults."""
        config = TraefikStaticConfig.from_oculus_spec()

        # Check entrypoints
        assert "web" in config.entryPoints
        assert "websecure" in config.entryPoints
        assert "metrics" in config.entryPoints
        assert config.entryPoints["web"].address == ":8080"
        assert config.entryPoints["websecure"].address == ":8443"
        assert config.entryPoints["metrics"].address == ":9090"

    def test_metrics_enabled(self):
        """Test metrics configuration."""
        config = TraefikStaticConfig.from_oculus_spec(
            enable_metrics=True
        )

        assert config.metrics is not None
        assert config.metrics.prometheus is not None
        assert config.metrics.prometheus.entryPoint == "metrics"
        assert config.metrics.prometheus.addEntryPointsLabels is True
        assert config.metrics.prometheus.addServicesLabels is True

    def test_metrics_disabled(self):
        """Test metrics can be disabled."""
        config = TraefikStaticConfig.from_oculus_spec(
            enable_metrics=False
        )

        assert config.metrics is None

    def test_access_log_enabled(self):
        """Test access log configuration."""
        config = TraefikStaticConfig.from_oculus_spec(enable_access_log=True)

        assert config.accessLog is not None
        assert config.accessLog.format == "json"

    def test_dashboard_enabled(self):
        """Test dashboard configuration with dynamic routing (no insecure mode)."""
        config = TraefikStaticConfig.from_oculus_spec(enable_dashboard=True)

        # Dashboard should be enabled but without insecure mode
        # (insecure=true creates default "traefik" entrypoint that conflicts with "web")
        assert config.api is not None
        assert config.api.dashboard is True
        assert config.api.insecure is False  # Uses dynamic routes instead

        # Metrics entrypoint should have no TLS (HTTP only)
        assert "metrics" in config.entryPoints
        assert config.entryPoints["metrics"].address == ":9090"
        assert config.entryPoints["metrics"].http is None  # No TLS config

    def test_dashboard_disabled(self):
        """Test dashboard can be disabled."""
        config = TraefikStaticConfig.from_oculus_spec(enable_dashboard=False)

        # API should be None when dashboard is disabled
        assert config.api is None

    def test_mtls_enabled(self):
        """Test mTLS configuration."""
        config = TraefikStaticConfig.from_oculus_spec(
            mtls_enabled=True,
            mtls_ca_path="/certs/ca.crt",
            mtls_cert_path="/certs/tls.crt",
            mtls_key_path="/certs/tls.key",
            mtls_client_auth="RequireAndVerifyClientCert",
        )

        # Check TLS options
        assert config.tls is not None
        assert "default" in config.tls.options
        assert config.tls.options["default"].clientAuth is not None
        assert config.tls.options["default"].clientAuth.caFiles == [
            "/certs/ca.crt"
        ]
        assert config.tls.options["default"].clientAuth.clientAuthType == (
            "RequireAndVerifyClientCert"
        )

        # Check certificates
        assert config.tls.certificates is not None
        assert len(config.tls.certificates) == 1
        assert config.tls.certificates[0].certFile == "/certs/tls.crt"
        assert config.tls.certificates[0].keyFile == "/certs/tls.key"

        # Check websecure entrypoint uses TLS options
        assert config.entryPoints["websecure"].http is not None
        assert config.entryPoints["websecure"].http.tls is not None
        assert config.entryPoints["websecure"].http.tls.options == "default"

    def test_yaml_serialization(self):
        """Test that static config serializes to valid YAML."""
        config = TraefikStaticConfig.from_oculus_spec()
        yaml_output = config.to_yaml()

        # Should be valid YAML
        parsed = yaml.safe_load(yaml_output)
        assert parsed is not None
        assert "entryPoints" in parsed
        assert "providers" in parsed
        assert "ping" in parsed
        assert "log" in parsed


class TestTraefikDynamicConfig:
    """Tests for Traefik dynamic configuration."""

    def test_from_oculus_spec_all_enabled(self):
        """Test dynamic config with all components enabled."""
        config = TraefikDynamicConfig.from_oculus_spec(
            namespace="oculus",
            mimir_enabled=True,
            loki_enabled=True,
            tempo_enabled=True,
        )

        # Check routers
        assert "metrics-write" in config.http.routers
        assert "metrics-query" in config.http.routers
        assert "logs-write" in config.http.routers
        assert "logs-query" in config.http.routers
        assert "traces-write" in config.http.routers
        assert "traces-query" in config.http.routers

        # Check services
        assert "mimir-distributor" in config.http.services
        assert "mimir-query-frontend" in config.http.services
        assert "loki-distributor" in config.http.services
        assert "loki-query-frontend" in config.http.services
        assert "tempo-distributor" in config.http.services
        assert "tempo-querier" in config.http.services

        # Check middlewares
        assert "tenant-header" in config.http.middlewares
        assert "compression" in config.http.middlewares

    def test_mimir_only(self):
        """Test dynamic config with only Mimir enabled."""
        config = TraefikDynamicConfig.from_oculus_spec(
            namespace="test",
            mimir_enabled=True,
            loki_enabled=False,
            tempo_enabled=False,
        )

        # Mimir should exist
        assert "metrics-write" in config.http.routers
        assert "mimir-distributor" in config.http.services

        # Loki and Tempo should not
        assert "logs-write" not in config.http.routers
        assert "traces-write" not in config.http.routers

    def test_namespace_in_service_urls(self):
        """Test that namespace is correctly included in service URLs."""
        config = TraefikDynamicConfig.from_oculus_spec(
            namespace="test-namespace",
            mimir_enabled=True,
            loki_enabled=True,
            tempo_enabled=True,
        )

        # Check Mimir
        mimir_service = config.http.services["mimir-distributor"]
        assert "test-namespace" in mimir_service.loadBalancer.servers[0].url

        # Check Loki
        loki_service = config.http.services["loki-distributor"]
        assert "test-namespace" in loki_service.loadBalancer.servers[0].url

        # Check Tempo
        tempo_service = config.http.services["tempo-distributor"]
        assert "test-namespace" in tempo_service.loadBalancer.servers[0].url

    def test_health_check_configuration(self):
        """Test health check configuration."""
        config = TraefikDynamicConfig.from_oculus_spec(
            namespace="oculus",
            health_check_enabled=True,
            health_check_path="/health",
            health_check_interval="30s",
            health_check_timeout="5s",
        )

        # Check health check in service
        service = config.http.services["mimir-distributor"]
        assert service.loadBalancer.healthCheck is not None
        assert service.loadBalancer.healthCheck.path == "/health"
        assert service.loadBalancer.healthCheck.interval == "30s"
        assert service.loadBalancer.healthCheck.timeout == "5s"

    def test_health_check_disabled(self):
        """Test health check can be disabled."""
        config = TraefikDynamicConfig.from_oculus_spec(
            namespace="oculus",
            health_check_enabled=False,
        )

        # Health check should be None
        service = config.http.services["mimir-distributor"]
        assert service.loadBalancer.healthCheck is None

    def test_compression_middleware(self):
        """Test compression middleware."""
        config = TraefikDynamicConfig.from_oculus_spec(
            namespace="oculus",
            enable_compression=True,
        )

        assert "compression" in config.http.middlewares
        assert config.http.middlewares["compression"].compress is not None

        # Routers should use compression
        assert "compression" in config.http.routers["metrics-write"].middlewares

    def test_rate_limit_middleware(self):
        """Test rate limit middleware."""
        config = TraefikDynamicConfig.from_oculus_spec(
            namespace="oculus",
            rate_limit_enabled=True,
            rate_limit_average=100,
            rate_limit_burst=200,
        )

        # Rate limit middleware should exist
        assert "rate-limit" in config.http.middlewares
        middleware = config.http.middlewares["rate-limit"]
        assert middleware.rateLimit is not None
        assert middleware.rateLimit.average == 100
        assert middleware.rateLimit.burst == 200

    def test_tenant_header_middleware(self):
        """Test tenant header middleware."""
        config = TraefikDynamicConfig.from_oculus_spec(
            namespace="oculus",
            default_tenant="custom-tenant",
        )

        # Tenant header middleware should exist
        assert "tenant-header" in config.http.middlewares
        middleware = config.http.middlewares["tenant-header"]
        assert middleware.headers is not None
        assert middleware.headers.customRequestHeaders is not None
        headers = middleware.headers.customRequestHeaders
        assert headers["X-Scope-OrgID"] == "custom-tenant"

    def test_yaml_serialization(self):
        """Test that dynamic config serializes to valid YAML."""
        config = TraefikDynamicConfig.from_oculus_spec(
            namespace="oculus"
        )
        yaml_output = config.to_yaml()

        # Should be valid YAML
        parsed = yaml.safe_load(yaml_output)
        assert parsed is not None
        assert "http" in parsed
        assert "routers" in parsed["http"]
        assert "services" in parsed["http"]
        assert "middlewares" in parsed["http"]


class TestTraefikRouterConfig:
    """Tests for Traefik router configuration."""

    def test_valid_rule_path_prefix(self):
        """Test router with PathPrefix rule."""
        router = TraefikRouterConfig(
            rule="PathPrefix(`/api`)",
            service="my-service",
            entryPoints=["websecure"],
        )
        assert router.rule == "PathPrefix(`/api`)"
        assert router.service == "my-service"

    def test_valid_rule_host(self):
        """Test router with Host rule."""
        router = TraefikRouterConfig(
            rule="Host(`example.com`)",
            service="my-service",
        )
        assert router.rule == "Host(`example.com`)"

    def test_valid_rule_combined(self):
        """Test router with combined rules."""
        router = TraefikRouterConfig(
            rule="Host(`example.com`) && PathPrefix(`/api`)",
            service="my-service",
        )
        assert "Host" in router.rule
        assert "PathPrefix" in router.rule

    def test_invalid_rule(self):
        """Test that invalid rule is rejected."""
        with pytest.raises(ValidationError, match="valid matcher"):
            TraefikRouterConfig(
                rule="invalid-rule-without-matcher",
                service="my-service",
            )

    def test_with_middlewares(self):
        """Test router with middlewares."""
        router = TraefikRouterConfig(
            rule="PathPrefix(`/api`)",
            service="my-service",
            middlewares=["auth", "compression"],
        )
        assert router.middlewares == ["auth", "compression"]

    def test_with_priority(self):
        """Test router with priority."""
        router = TraefikRouterConfig(
            rule="PathPrefix(`/api`)",
            service="my-service",
            priority=100,
        )
        assert router.priority == 100


class TestTraefikServerConfig:
    """Tests for Traefik server configuration."""

    def test_valid_http_url(self):
        """Test server with valid HTTP URL."""
        server = TraefikServerConfig(url="http://service:8080")
        assert server.url == "http://service:8080"

    def test_valid_https_url(self):
        """Test server with valid HTTPS URL."""
        server = TraefikServerConfig(url="https://service:8443")
        assert server.url == "https://service:8443"

    def test_invalid_url_no_scheme(self):
        """Test that URL without scheme is rejected."""
        with pytest.raises(ValidationError, match="http://|https://"):
            TraefikServerConfig(url="service:8080")

    def test_invalid_url_wrong_scheme(self):
        """Test that URL with wrong scheme is rejected."""
        with pytest.raises(ValidationError, match="http://|https://"):
            TraefikServerConfig(url="ftp://service:8080")


class TestTraefikMiddlewares:
    """Tests for Traefik middleware configurations."""

    def test_headers_middleware(self):
        """Test headers middleware configuration."""
        middleware = TraefikMiddlewareConfig(
            headers=TraefikHeadersMiddlewareConfig(
                customRequestHeaders={"X-Custom": "value"},
                customResponseHeaders={"X-Response": "value"},
            )
        )

        assert middleware.headers is not None
        assert middleware.headers.customRequestHeaders["X-Custom"] == "value"
        assert middleware.headers.customResponseHeaders["X-Response"] == (
            "value"
        )

    def test_strip_prefix_middleware(self):
        """Test strip prefix middleware."""
        middleware = TraefikMiddlewareConfig(
            stripPrefix={"prefixes": ["/api", "/v1"]}
        )

        assert middleware.stripPrefix is not None
        assert middleware.stripPrefix.prefixes == ["/api", "/v1"]

    def test_compress_middleware(self):
        """Test compress middleware."""
        middleware = TraefikMiddlewareConfig(
            compress={}  # Empty dict enables compression
        )

        assert middleware.compress is not None

    def test_rate_limit_middleware(self):
        """Test rate limit middleware."""
        middleware = TraefikMiddlewareConfig(
            rateLimit={"average": 100, "burst": 200, "period": "1s"}
        )

        assert middleware.rateLimit is not None
        assert middleware.rateLimit.average == 100
        assert middleware.rateLimit.burst == 200
        assert middleware.rateLimit.period == "1s"


class TestIntegration:
    """Integration tests for complete Traefik configurations."""

    def test_static_and_dynamic_generation(self):
        """Test generating both static and dynamic configs."""
        # Generate static
        static = TraefikStaticConfig.from_oculus_spec(
            enable_metrics=True,
            mtls_enabled=True,
            mtls_ca_path="/ca.crt",
            mtls_cert_path="/tls.crt",
            mtls_key_path="/tls.key",
        )

        # Generate dynamic
        dynamic = TraefikDynamicConfig.from_oculus_spec(
            namespace="test",
            mimir_enabled=True,
            loki_enabled=True,
            tempo_enabled=True,
        )

        # Both should serialize to valid YAML
        static_yaml = static.to_yaml()
        dynamic_yaml = dynamic.to_yaml()

        assert yaml.safe_load(static_yaml) is not None
        assert yaml.safe_load(dynamic_yaml) is not None

    def test_complete_gateway_config(self):
        """Test complete gateway configuration."""
        dynamic = TraefikDynamicConfig.from_oculus_spec(
            namespace="production",
            mimir_enabled=True,
            loki_enabled=True,
            tempo_enabled=True,
            default_tenant="prod",
            enable_compression=True,
            rate_limit_enabled=True,
            rate_limit_average=1000,
            rate_limit_burst=2000,
            health_check_enabled=True,
        )

        # Verify complete configuration
        assert len(dynamic.http.routers) >= 6  # 2 per component
        assert len(dynamic.http.services) >= 6  # 2 per component
        assert "tenant-header" in dynamic.http.middlewares
        assert "compression" in dynamic.http.middlewares
        assert "rate-limit" in dynamic.http.middlewares

        # Verify YAML output
        yaml_output = dynamic.to_yaml()
        parsed = yaml.safe_load(yaml_output)
        assert parsed["http"]["middlewares"]["tenant-header"]["headers"][
            "customRequestHeaders"]["X-Scope-OrgID"] == "prod"

