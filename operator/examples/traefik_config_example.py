#!/usr/bin/env python3
"""
Example demonstrating Traefik configuration generation using Pydantic models.

This example shows:
1. Static configuration (entrypoints, TLS, metrics)
2. Dynamic configuration (routes, services, middlewares)
3. mTLS configuration
4. Type-safe YAML generation
"""

from oculus_operator.configs.traefik import (
    TraefikStaticConfig,
    TraefikDynamicConfig,
)


def example_basic_static_config():
    """Generate basic static configuration."""
    print("=" * 70)
    print("Example 1: Basic Static Configuration")
    print("=" * 70)

    config = TraefikStaticConfig.from_oculus_spec()

    print("\nGenerated YAML:")
    print(config.to_yaml())


def example_static_with_mtls():
    """Generate static configuration with mTLS."""
    print("=" * 70)
    print("Example 2: Static Configuration with mTLS")
    print("=" * 70)

    config = TraefikStaticConfig.from_oculus_spec(
        enable_metrics=True,
        enable_access_log=True,
        mtls_enabled=True,
        mtls_client_auth="RequireAndVerifyClientCert",
        mtls_ca_path="/etc/traefik/certs/ca/ca.crt",
        mtls_cert_path="/etc/traefik/certs/tls.crt",
        mtls_key_path="/etc/traefik/certs/tls.key",
    )

    print("\nGenerated YAML:")
    print(config.to_yaml())


def example_basic_dynamic_config():
    """Generate basic dynamic configuration."""
    print("=" * 70)
    print("Example 3: Basic Dynamic Configuration")
    print("=" * 70)

    config = TraefikDynamicConfig.from_oculus_spec(
        namespace="oculus",
        mimir_enabled=True,
        loki_enabled=True,
        tempo_enabled=True,
        default_tenant="default",
    )

    print("\nGenerated YAML:")
    print(config.to_yaml())


def example_dynamic_with_rate_limiting():
    """Generate dynamic configuration with rate limiting."""
    print("=" * 70)
    print("Example 4: Dynamic Configuration with Rate Limiting")
    print("=" * 70)

    config = TraefikDynamicConfig.from_oculus_spec(
        namespace="production",
        mimir_enabled=True,
        loki_enabled=True,
        tempo_enabled=True,
        default_tenant="prod-tenant",
        enable_compression=True,
        rate_limit_enabled=True,
        rate_limit_average=1000,
        rate_limit_burst=2000,
    )

    print("\nGenerated YAML:")
    print(config.to_yaml())


def example_dynamic_custom_health_checks():
    """Generate dynamic config with custom health checks."""
    print("=" * 70)
    print("Example 5: Dynamic Configuration with Custom Health Checks")
    print("=" * 70)

    config = TraefikDynamicConfig.from_oculus_spec(
        namespace="staging",
        mimir_enabled=True,
        loki_enabled=False,
        tempo_enabled=False,
        health_check_enabled=True,
        health_check_path="/health",
        health_check_interval="30s",
        health_check_timeout="5s",
    )

    print("\nGenerated YAML:")
    print(config.to_yaml())


def example_production_config():
    """Generate production-ready configuration."""
    print("=" * 70)
    print("Example 6: Production Configuration")
    print("=" * 70)

    # Static config with all features
    static = TraefikStaticConfig.from_oculus_spec(
        enable_metrics=True,
        enable_access_log=True,
        mtls_enabled=True,
        mtls_ca_path="/etc/traefik/certs/ca/ca.crt",
        mtls_cert_path="/etc/traefik/certs/tls.crt",
        mtls_key_path="/etc/traefik/certs/tls.key",
    )

    print("\nStatic Configuration:")
    print(static.to_yaml())

    # Dynamic config with all features
    dynamic = TraefikDynamicConfig.from_oculus_spec(
        namespace="production",
        mimir_enabled=True,
        loki_enabled=True,
        tempo_enabled=True,
        default_tenant="production",
        enable_compression=True,
        rate_limit_enabled=True,
        rate_limit_average=5000,
        rate_limit_burst=10000,
        health_check_enabled=True,
        health_check_path="/ready",
        health_check_interval="10s",
        health_check_timeout="3s",
    )

    print("\nDynamic Configuration:")
    print(dynamic.to_yaml())


if __name__ == "__main__":
    example_basic_static_config()
    print("\n")

    example_static_with_mtls()
    print("\n")

    example_basic_dynamic_config()
    print("\n")

    example_dynamic_with_rate_limiting()
    print("\n")

    example_dynamic_custom_health_checks()
    print("\n")

    example_production_config()

