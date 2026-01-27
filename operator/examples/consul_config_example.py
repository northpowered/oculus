#!/usr/bin/env python3
"""
Example demonstrating Consul configuration generation using Pydantic models.

This example shows:
1. Basic Consul server configuration
2. Custom replica counts for quorum
3. ACL and telemetry configuration
4. Type-safe JSON generation
"""

from oculus_operator.configs.consul import ConsulServerConfig


def example_basic_config():
    """Generate basic Consul server configuration."""
    print("=" * 70)
    print("Example 1: Basic Consul Server Configuration")
    print("=" * 70)

    config = ConsulServerConfig.from_oculus_spec(
        namespace="oculus",
        replicas=3,
    )

    print("\nGenerated JSON:")
    print(config.to_json())


def example_high_availability():
    """Generate high-availability configuration with 5 replicas."""
    print("=" * 70)
    print("Example 2: High Availability Configuration (5 replicas)")
    print("=" * 70)

    config = ConsulServerConfig.from_oculus_spec(
        namespace="production",
        replicas=5,
        datacenter="prod-dc1",
    )

    print("\nGenerated JSON:")
    print(config.to_json())
    print(f"\nBootstrap expect: {config.bootstrap_expect}")
    print(f"Retry join members: {len(config.retry_join)}")


def example_single_node():
    """Generate single-node development configuration."""
    print("=" * 70)
    print("Example 3: Single Node Development Configuration")
    print("=" * 70)

    config = ConsulServerConfig.from_oculus_spec(
        namespace="dev",
        replicas=1,
        datacenter="dev",
    )

    print("\nGenerated JSON:")
    print(config.to_json())


def example_with_acl():
    """Generate configuration with ACL enabled."""
    print("=" * 70)
    print("Example 4: Configuration with ACL Enabled")
    print("=" * 70)

    config = ConsulServerConfig.from_oculus_spec(
        namespace="secure",
        replicas=3,
        acl_enabled=True,
    )

    print("\nGenerated JSON:")
    print(config.to_json())
    print(f"\nACL enabled: {config.acl.enabled}")
    print(f"Default policy: {config.acl.default_policy}")


def example_without_telemetry():
    """Generate configuration without telemetry."""
    print("=" * 70)
    print("Example 5: Configuration without Telemetry")
    print("=" * 70)

    config = ConsulServerConfig.from_oculus_spec(
        namespace="minimal",
        replicas=3,
        enable_telemetry=False,
    )

    print("\nGenerated JSON:")
    print(config.to_json())
    print(f"\nTelemetry enabled: {config.telemetry is not None}")


def example_custom_namespace():
    """Generate configuration for custom namespace."""
    print("=" * 70)
    print("Example 6: Configuration for Custom Namespace")
    print("=" * 70)

    namespace = "observability-platform"
    config = ConsulServerConfig.from_oculus_spec(
        namespace=namespace,
        replicas=3,
    )

    print(f"\nNamespace: {namespace}")
    print("\nRetry join members:")
    for member in config.retry_join:
        print(f"  - {member}")

    print("\nGenerated JSON:")
    print(config.to_json())


def example_production_ready():
    """Generate production-ready configuration."""
    print("=" * 70)
    print("Example 7: Production-Ready Configuration")
    print("=" * 70)

    config = ConsulServerConfig.from_oculus_spec(
        namespace="production",
        replicas=5,
        datacenter="prod-us-east-1",
        acl_enabled=False,  # Set True in real production
        enable_telemetry=True,
    )

    print("\nConfiguration Summary:")
    print(f"  Datacenter: {config.datacenter}")
    print(f"  Bootstrap expect: {config.bootstrap_expect}")
    print(f"  Replicas: {len(config.retry_join)}")
    print(f"  UI enabled: {config.ui_config.enabled}")
    print(f"  Connect enabled: {config.connect.enabled}")
    print(f"  ACL enabled: {config.acl.enabled}")
    print(f"  Telemetry enabled: {config.telemetry is not None}")

    print("\nPorts:")
    print(f"  HTTP: {config.ports.http}")
    print(f"  GRPC: {config.ports.grpc}")
    print(f"  DNS: {config.ports.dns}")
    print(f"  Server: {config.ports.server}")

    print("\nGenerated JSON:")
    print(config.to_json())


if __name__ == "__main__":
    example_basic_config()
    print("\n")

    example_high_availability()
    print("\n")

    example_single_node()
    print("\n")

    example_with_acl()
    print("\n")

    example_without_telemetry()
    print("\n")

    example_custom_namespace()
    print("\n")

    example_production_ready()

