#!/usr/bin/env python3
"""Validate configuration models against official Grafana documentation."""

import yaml
from oculus_operator.configs.mimir import (
    MimirDistributorFullConfig,
    MimirIngesterFullConfig,
    MimirQuerierFullConfig,
    MimirQueryFrontendFullConfig,
    MimirStoreGatewayFullConfig,
    MimirCompactorFullConfig,
)
from oculus_operator.configs.loki import (
    LokiDistributorFullConfig,
    LokiIngesterFullConfig,
    LokiQuerierFullConfig,
    LokiQueryFrontendFullConfig,
    LokiCompactorFullConfig,
)
from oculus_operator.configs.tempo import (
    TempoDistributorFullConfig,
    TempoIngesterFullConfig,
    TempoQuerierFullConfig,
    TempoCompactorFullConfig,
)


def validate_mimir_configs():
    """Validate Mimir configuration models."""
    print("=" * 70)
    print("=== Validating Mimir Configurations ===")
    print("=" * 70)
    
    components = [
        ("Distributor", MimirDistributorFullConfig),
        ("Ingester", MimirIngesterFullConfig),
        ("Querier", MimirQuerierFullConfig),
        ("QueryFrontend", MimirQueryFrontendFullConfig),
        ("StoreGateway", MimirStoreGatewayFullConfig),
        ("Compactor", MimirCompactorFullConfig),
    ]
    
    for name, config_class in components:
        print(f"\n--- {name} ---")
        try:
            config = config_class.from_oculus_spec(
                namespace="validation-test",
                multitenancy_enabled=True,
                s3_endpoint="http://minio:9000",
                bucket_name="mimir-data",
                s3_region="us-east-1",
            )
            yaml_output = config.to_yaml()
            parsed = yaml.safe_load(yaml_output)
            
            # Print top-level keys
            print(f"Top-level keys: {list(parsed.keys())}")
            
            # Check for known invalid fields
            check_mimir_invalid_fields(name, parsed)
            
        except Exception as e:
            print(f"ERROR: {e}")


def validate_loki_configs():
    """Validate Loki configuration models."""
    print("\n" + "=" * 70)
    print("=== Validating Loki Configurations ===")
    print("=" * 70)
    
    components = [
        ("Distributor", LokiDistributorFullConfig),
        ("Ingester", LokiIngesterFullConfig),
        ("Querier", LokiQuerierFullConfig),
        ("QueryFrontend", LokiQueryFrontendFullConfig),
        ("Compactor", LokiCompactorFullConfig),
    ]
    
    for name, config_class in components:
        print(f"\n--- {name} ---")
        try:
            config = config_class.from_oculus_spec(
                namespace="validation-test",
                auth_enabled=True,
                s3_endpoint="http://minio:9000",
                bucket_name="loki-data",
                s3_region="us-east-1",
                s3_force_path_style=True,
            )
            yaml_output = config.to_yaml()
            parsed = yaml.safe_load(yaml_output)
            
            # Print top-level keys
            print(f"Top-level keys: {list(parsed.keys())}")
            
            # Check structure
            check_loki_structure(name, parsed)
            
        except Exception as e:
            print(f"ERROR: {e}")


def validate_tempo_configs():
    """Validate Tempo configuration models."""
    print("\n" + "=" * 70)
    print("=== Validating Tempo Configurations ===")
    print("=" * 70)
    
    components = [
        ("Distributor", TempoDistributorFullConfig),
        ("Ingester", TempoIngesterFullConfig),
        ("Querier", TempoQuerierFullConfig),
        ("Compactor", TempoCompactorFullConfig),
    ]
    
    for name, config_class in components:
        print(f"\n--- {name} ---")
        try:
            config = config_class.from_oculus_spec(
                namespace="validation-test",
                s3_endpoint="http://minio:9000",
                bucket_name="tempo-data",
                s3_region="us-east-1",
            )
            yaml_output = config.to_yaml()
            parsed = yaml.safe_load(yaml_output)
            
            # Print top-level keys
            print(f"Top-level keys: {list(parsed.keys())}")
            
            # Check structure
            check_tempo_structure(name, parsed)
            
        except Exception as e:
            print(f"ERROR: {e}")


def check_mimir_invalid_fields(component: str, config: dict):
    """Check for fields that shouldn't exist in Mimir configs."""
    issues = []
    
    if component == "Distributor":
        # Check distributor ring doesn't have ingester-only fields
        ring = config.get("distributor", {}).get("ring", {})
        invalid_fields = ["replication_factor", "num_tokens", "final_sleep"]
        for field in invalid_fields:
            if field in ring:
                issues.append(f"  ❌ INVALID: '{field}' found in distributor.ring")
            else:
                print(f"  ✅ OK: '{field}' not in distributor.ring")
    
    elif component == "Querier":
        # Check querier uses frontend_worker not worker
        if "worker" in config:
            issues.append(f"  ❌ INVALID: 'worker' found (should be 'frontend_worker')")
        elif "frontend_worker" in config:
            print(f"  ✅ OK: Uses 'frontend_worker' correctly")
        else:
            issues.append(f"  ⚠️  WARNING: Neither 'worker' nor 'frontend_worker' found")
    
    if issues:
        for issue in issues:
            print(issue)
        return False
    return True


def check_loki_structure(component: str, config: dict):
    """Check Loki config structure."""
    required_keys = {
        "Distributor": ["server", "distributor", "common"],
        "Ingester": ["server", "ingester", "common", "schema_config"],
        "Querier": ["server", "querier", "common"],
        "QueryFrontend": ["server", "frontend", "common"],
        "Compactor": ["server", "compactor", "common"],
    }
    
    if component in required_keys:
        missing = []
        for key in required_keys[component]:
            if key in config:
                print(f"  ✅ Has required key: '{key}'")
            else:
                missing.append(key)
                print(f"  ❌ Missing key: '{key}'")
        
        return len(missing) == 0
    return True


def check_tempo_structure(component: str, config: dict):
    """Check Tempo config structure."""
    required_keys = {
        "Distributor": ["server", "distributor", "storage"],
        "Ingester": ["server", "ingester", "storage"],
        "Querier": ["server", "querier", "storage"],
        "Compactor": ["server", "compactor", "storage"],
    }
    
    if component in required_keys:
        missing = []
        for key in required_keys[component]:
            if key in config:
                print(f"  ✅ Has required key: '{key}'")
            else:
                missing.append(key)
                print(f"  ❌ Missing key: '{key}'")
        
        return len(missing) == 0
    return True


def main():
    """Run all validation checks."""
    print("\n" + "=" * 70)
    print("Configuration Validation Report")
    print("=" * 70)
    
    try:
        validate_mimir_configs()
    except Exception as e:
        print(f"\nFATAL ERROR in Mimir validation: {e}")
    
    try:
        validate_loki_configs()
    except Exception as e:
        print(f"\nFATAL ERROR in Loki validation: {e}")
    
    try:
        validate_tempo_configs()
    except Exception as e:
        print(f"\nFATAL ERROR in Tempo validation: {e}")
    
    print("\n" + "=" * 70)
    print("Validation Complete")
    print("=" * 70)


if __name__ == "__main__":
    main()

