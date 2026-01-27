#!/usr/bin/env python3
"""Example demonstrating Mimir configuration generation with Pydantic models."""

from oculus_operator.configs.mimir import (
    MimirDistributorFullConfig,
    MimirIngesterFullConfig,
    MimirQuerierFullConfig,
)


def main():
    """Generate example Mimir configurations."""
    
    namespace = "oculus-demo"
    
    # Example 1: Distributor Configuration
    print("=" * 80)
    print("MIMIR DISTRIBUTOR CONFIGURATION")
    print("=" * 80)
    
    distributor = MimirDistributorFullConfig.from_oculus_spec(
        namespace=namespace,
        multitenancy_enabled=True,
        s3_endpoint="${S3_ENDPOINT}",
        bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
        s3_region="${S3_REGION:-us-east-1}",
    )
    
    print(distributor.to_yaml())
    
    # Example 2: Ingester Configuration
    print("\n" + "=" * 80)
    print("MIMIR INGESTER CONFIGURATION")
    print("=" * 80)
    
    ingester = MimirIngesterFullConfig.from_oculus_spec(
        namespace=namespace,
        multitenancy_enabled=True,
        s3_endpoint="${S3_ENDPOINT}",
        bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
        s3_region="${S3_REGION:-us-east-1}",
    )
    
    print(ingester.to_yaml())
    
    # Example 3: Querier Configuration
    print("\n" + "=" * 80)
    print("MIMIR QUERIER CONFIGURATION")
    print("=" * 80)
    
    querier = MimirQuerierFullConfig.from_oculus_spec(
        namespace=namespace,
        multitenancy_enabled=True,
        s3_endpoint="${S3_ENDPOINT}",
        bucket_name="${MIMIR_BUCKET_NAME:-mimir-data}",
        s3_region="${S3_REGION:-us-east-1}",
    )
    
    print(querier.to_yaml())
    
    # Example 4: Show type safety
    print("\n" + "=" * 80)
    print("TYPE SAFETY EXAMPLE")
    print("=" * 80)
    
    print("Modifying distributor configuration:")
    print(f"  Original HTTP port: {distributor.server.http_listen_port}")
    
    distributor.server.http_listen_port = 9090
    print(f"  Modified HTTP port: {distributor.server.http_listen_port}")
    
    print("\nAttempting invalid port (will raise ValidationError):")
    try:
        from oculus_operator.configs.mimir import MimirServerConfig
        invalid_config = MimirServerConfig(http_listen_port=70000)
    except Exception as e:
        print(f"  ✓ Validation caught error: {type(e).__name__}")
    
    # Example 5: Show dictionary export
    print("\n" + "=" * 80)
    print("DICTIONARY EXPORT EXAMPLE")
    print("=" * 80)
    
    config_dict = distributor.to_dict()
    print(f"Configuration as dictionary (truncated):")
    print(f"  - target: {config_dict['target']}")
    print(f"  - multitenancy_enabled: {config_dict['multitenancy_enabled']}")
    print(f"  - server.http_listen_port: {config_dict['server']['http_listen_port']}")
    print(f"  - server.log_level: {config_dict['server']['log_level']}")
    print(f"  - limits.ingestion_rate: {config_dict['limits']['ingestion_rate']}")


if __name__ == "__main__":
    main()

