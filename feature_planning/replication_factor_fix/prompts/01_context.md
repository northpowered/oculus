# Context: Replication Factor Fix

## Overview

This feature fixes the hardcoded `replication_factor=1` configuration in Loki and Mimir components. The replication factor should be dynamically set based on the number of replicas specified in the OculusPlatform CRD.

## Current Problem

- **Loki**: All microservices (distributor, ingester, querier, query-frontend, compactor) have `replication_factor=1` hardcoded
- **Mimir**: All microservices (distributor, ingester, querier) have `replication_factor=1` hardcoded
- **Impact**: When running multiple replicas (e.g., 3 instances), the system still uses RF=1, which means:
  - No data redundancy
  - Single point of failure
  - Incorrect ring behavior

## Desired Behavior

- `replication_factor` should equal the number of replicas configured in the CRD
- Default value: 3 (matching the default replica count)
- Range: 1-10 (matching the CRD replica constraints)

## Components Involved

### Configuration Models
- Loki: `operator/oculus_operator/configs/loki/` (5 files)
- Mimir: `operator/oculus_operator/configs/mimir/` (4 files)

### Renderers
- `operator/oculus_operator/renderers/loki_renderer.py`
- `operator/oculus_operator/renderers/mimir_renderer.py`
- `operator/oculus_operator/renderers/base.py` (new helper method)

### Tests
- `operator/tests/test_configs/test_mimir_configs.py`
- `operator/tests/test_configs/test_loki_configs.py` (no changes needed)

## Implementation Approach

1. **Config Models**: Add `replicas: int = 3` parameter to all `from_oculus_spec()` methods
2. **Renderers**: Pass replica count from spec to config generators using new `get_component_replicas()` helper
3. **Tests**: Update assertions to expect default value of 3 instead of 1

## Key Files Modified

- 5 Loki config files
- 3 Mimir config files
- 1 Mimir common config file (default value comment)
- 2 renderer files
- 1 base renderer file (new helper)
- 1 test file (Mimir)

Total: 13 files modified

