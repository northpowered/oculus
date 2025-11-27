# Prompt 06: Validate All Configurations Against Official Documentation

## Objective

Validate all Pydantic configuration models against the official Grafana documentation to ensure field names, types, and defaults match the expected schema.

## Background

After fixing the immediate configuration errors, we need to systematically validate all configuration models against the official documentation to:

1. Ensure all field names match exactly
2. Verify default values are appropriate
3. Identify any deprecated fields
4. Add any missing required fields

## Official Documentation References

### Grafana Mimir (Version 3.0)
- Configuration Reference: https://grafana.com/docs/mimir/latest/configure/
- Configuration Parameters: https://grafana.com/docs/mimir/latest/configure/configuration-parameters/
- Example Configs: https://grafana.com/docs/mimir/latest/configure/about-configurations/

### Grafana Loki (Version 2.9)
- Configuration Reference: https://grafana.com/docs/loki/latest/configure/
- Configuration Options: https://grafana.com/docs/loki/latest/configuration/
- Example Configs: https://grafana.com/docs/loki/latest/setup/install/helm/reference/

### Grafana Tempo (Version 2.6)
- Configuration Reference: https://grafana.com/docs/tempo/latest/configuration/
- Configuration Options: https://grafana.com/docs/tempo/latest/configuration/

## Validation Checklist

### Mimir Configuration Models

#### Server Config (`MimirServerConfig`)
| Field | Mimir Docs | Current Model | Status |
|-------|------------|---------------|--------|
| `http_listen_port` | ✅ | ✅ 8080 | Verify |
| `grpc_listen_port` | ✅ | ✅ 9095 | Verify |
| `log_level` | ✅ | ✅ info | Verify |
| `http_listen_address` | ✅ | Optional | Verify |
| `grpc_listen_address` | ✅ | Optional | Verify |

#### Distributor Ring Config (`MimirDistributorRingConfig`)
| Field | Mimir Docs | Current Model | Status |
|-------|------------|---------------|--------|
| `kvstore` | ✅ Required | ✅ | OK |
| `heartbeat_period` | ✅ | ✅ 15s | Verify |
| `heartbeat_timeout` | ✅ | ✅ 1m | Verify |
| `replication_factor` | ❌ NOT in distributor | ❌ REMOVE | **FIX** |
| `num_tokens` | ❌ NOT in distributor | ❌ REMOVE | **FIX** |
| `final_sleep` | ❌ NOT in distributor | ❌ REMOVE | **FIX** |

#### Ingester Ring Config (`MimirIngesterRingConfig`)
| Field | Mimir Docs | Current Model | Status |
|-------|------------|---------------|--------|
| `kvstore` | ✅ Required | ✅ | OK |
| `heartbeat_period` | ✅ | ✅ 15s | OK |
| `heartbeat_timeout` | ✅ | ✅ 1m | OK |
| `replication_factor` | ✅ | ✅ 1 | OK |
| `num_tokens` | ✅ | ✅ 512 | OK |
| `final_sleep` | ✅ | ✅ 0s | OK |

#### Frontend Worker Config (`MimirFrontendWorkerConfig`)
| Field | Mimir Docs | Current Model | Status |
|-------|------------|---------------|--------|
| `frontend_address` | ✅ Required | ✅ | OK |
| `parallelism` | ✅ | ✅ 4 | Verify |
| `grpc_client_config` | ✅ | ✅ | OK |
| **Field name** | `frontend_worker` | `worker` | **FIX** |

### Loki Configuration Models

#### Server Config (`LokiServerConfig`)
| Field | Loki Docs | Current Model | Status |
|-------|-----------|---------------|--------|
| `http_listen_port` | ✅ | ✅ 3100 | OK |
| `grpc_listen_port` | ✅ | ✅ 9096 | OK |
| `log_level` | ✅ | ✅ info | OK |

#### Common Config (`LokiCommonConfig`)
| Field | Loki Docs | Current Model | Status |
|-------|-----------|---------------|--------|
| `path_prefix` | ✅ | ✅ /loki | OK |
| `storage` | ✅ | ✅ | OK |
| `replication_factor` | ✅ | ✅ 3 | Verify |
| `ring` | ✅ | ✅ | OK |

#### Schema Config (`LokiSchemaConfig`)
| Field | Loki Docs | Current Model | Status |
|-------|-----------|---------------|--------|
| `configs` | ✅ | ✅ | OK |
| `store: tsdb` | ✅ | ✅ | OK |
| `schema: v13` | ✅ | ✅ | OK |

### Tempo Configuration Models

#### Server Config (`TempoServerConfig`)
| Field | Tempo Docs | Current Model | Status |
|-------|------------|---------------|--------|
| `http_listen_port` | ✅ | ✅ 3200 | OK |
| `grpc_listen_port` | ✅ | ✅ 9095 | OK |
| `log_level` | ✅ | ✅ info | OK |

#### Storage Config (`TempoStorageConfig`)
| Field | Tempo Docs | Current Model | Status |
|-------|------------|---------------|--------|
| `trace.backend` | ✅ | ✅ s3 | OK |
| `trace.s3` | ✅ | ✅ | OK |
| `trace.pool` | ✅ | ✅ | OK |
| `trace.block` | ✅ | ✅ | OK |
| `trace.wal` | ✅ | ✅ | OK |

## Implementation Steps

### Step 1: Create Validation Script

```python
# scripts/validate_configs.py

import yaml
import json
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
    print("=== Validating Mimir Configurations ===")
    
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
            check_invalid_fields(name, parsed)
            
        except Exception as e:
            print(f"ERROR: {e}")


def check_invalid_fields(component: str, config: dict):
    """Check for fields that shouldn't exist."""
    invalid_fields = {
        "Distributor": {
            "distributor.ring": ["replication_factor", "num_tokens", "final_sleep"]
        },
        "Querier": {
            "": ["worker"]  # Should be frontend_worker
        }
    }
    
    if component in invalid_fields:
        for path, fields in invalid_fields[component].items():
            section = config
            if path:
                for key in path.split("."):
                    section = section.get(key, {})
            
            for field in fields:
                if field in section:
                    print(f"  ❌ INVALID: '{field}' found in {path or 'root'}")
                else:
                    print(f"  ✅ OK: '{field}' not in {path or 'root'}")


if __name__ == "__main__":
    validate_mimir_configs()
```

### Step 2: Run Validation

```bash
cd operator
python scripts/validate_configs.py
```

### Step 3: Document Discrepancies

Create a report of all fields that need to be fixed or updated.

### Step 4: Create Integration Tests

```python
# tests/test_configs/test_config_validation.py

import pytest
import yaml
from oculus_operator.configs.mimir import MimirDistributorFullConfig

class TestMimirConfigValidation:
    """Validate Mimir configs against official schema."""
    
    def test_distributor_no_invalid_ring_fields(self):
        """Distributor ring must not have ingester-only fields."""
        config = MimirDistributorFullConfig.from_oculus_spec(
            namespace="test",
            multitenancy_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="test",
            s3_region="us-east-1",
        )
        
        parsed = yaml.safe_load(config.to_yaml())
        ring = parsed.get("distributor", {}).get("ring", {})
        
        # These fields are ONLY valid for ingester ring
        assert "replication_factor" not in ring
        assert "num_tokens" not in ring
        assert "final_sleep" not in ring
    
    def test_querier_uses_frontend_worker(self):
        """Querier must use frontend_worker, not worker."""
        from oculus_operator.configs.mimir import MimirQuerierFullConfig
        
        config = MimirQuerierFullConfig.from_oculus_spec(
            namespace="test",
            multitenancy_enabled=True,
            s3_endpoint="http://minio:9000",
            bucket_name="test",
            s3_region="us-east-1",
        )
        
        parsed = yaml.safe_load(config.to_yaml())
        
        assert "frontend_worker" in parsed
        assert "worker" not in parsed
```

## Validation Workflow

1. **Generate all component configs** using `from_oculus_spec()`
2. **Parse YAML output** to get actual field names
3. **Compare against documentation** for each component
4. **Create fix list** for any discrepancies
5. **Update models** to fix issues
6. **Add validation tests** to prevent regressions

## Expected Outcomes

After validation and fixes:

- [ ] All Mimir configs validate against Mimir 3.0 schema
- [ ] All Loki configs validate against Loki 2.9 schema
- [ ] All Tempo configs validate against Tempo 2.6 schema
- [ ] No deprecated fields in use
- [ ] All required fields present with correct defaults
- [ ] Integration tests prevent future schema drift

## References

- [Mimir Configuration Parameters](https://grafana.com/docs/mimir/latest/configure/configuration-parameters/)
- [Loki Configuration](https://grafana.com/docs/loki/latest/configuration/)
- [Tempo Configuration](https://grafana.com/docs/tempo/latest/configuration/)

