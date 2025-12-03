# Self-Monitoring Tests Complete

## Overview

Comprehensive test suite created for the Oculus self-monitoring feature (Grafana Alloy integration).

## Test Files Created

### 1. Config Tests (`tests/test_alloy_config.py`)

Tests for the `AlloyRiverConfig` class that generates Grafana Alloy River configuration.

**Coverage: 12 tests**

```python
✅ test_basic_config_generation              # Basic River config structure
✅ test_namespace_scoping                    # Namespace filtering in discovery
✅ test_custom_tenant                        # Custom tenant header
✅ test_custom_scrape_interval               # Custom scrape interval
✅ test_metrics_only                         # Metrics-only mode
✅ test_logs_only                            # Logs-only mode
✅ test_gateway_url                          # Gateway URL generation
✅ test_custom_gateway_url                   # Custom gateway URL
✅ test_custom_log_level                     # Custom log level
✅ test_discovery_components                 # Kubernetes discovery blocks
✅ test_relabeling_rules                     # Relabeling rules
✅ test_header_generation                    # Configuration header
```

**Key Validations:**
- River configuration syntax and structure
- Namespace-scoped Kubernetes discovery
- Prometheus scraping and remote write to Mimir
- Loki log collection and forwarding
- Tenant ID injection
- Custom parameters (log level, scrape interval, gateway URL)

### 2. Renderer Tests (`tests/test_alloy_renderer.py`)

Tests for the `AlloyRenderer` class that integrates config generation with the operator.

**Coverage: 9 tests**

```python
✅ test_render_enabled                       # Rendering when enabled
✅ test_render_disabled                      # Empty config when disabled
✅ test_render_with_custom_tenant            # Custom tenant propagation
✅ test_render_with_custom_log_level         # Custom log level
✅ test_render_with_custom_scrape_interval   # Custom scrape interval
✅ test_render_metrics_disabled              # Metrics disabled
✅ test_render_logs_disabled                 # Logs disabled
✅ test_render_invalid_component_raises_error # Error handling
✅ test_render_with_namespace                # Namespace in URLs
```

**Key Validations:**
- Enabled/disabled state handling
- Pydantic model integration
- Component selection
- Configuration parameter propagation
- Namespace-aware URL generation

### 3. Builder Tests (`tests/test_alloy_builder.py`)

Tests for the `AlloyBuilder` class that generates Kubernetes manifests.

**Coverage: 14 tests**

```python
✅ test_build_all_enabled                    # All resources when enabled
✅ test_build_all_disabled                   # No resources when disabled
✅ test_build_requires_gateway               # Gateway dependency
✅ test_rbac_is_namespace_scoped             # Role not ClusterRole
✅ test_custom_resources                     # Custom resource limits
✅ test_custom_version                       # Custom Alloy version
✅ test_custom_replicas                      # Custom replica count
✅ test_configmap_contains_config            # ConfigMap with River config
✅ test_service_account_created              # ServiceAccount creation
✅ test_role_permissions                     # RBAC permissions
✅ test_deployment_security_context          # Security hardening
✅ test_deployment_probes                    # Health probes
✅ test_service_configuration                # Service setup
✅ test_labels_consistency                   # Label consistency
```

**Key Validations:**
- Complete resource generation (ServiceAccount, Role, RoleBinding, ConfigMap, Deployment, Service)
- Gateway dependency checking
- Custom configuration (replicas, version, resources)
- Security hardening (non-root, read-only filesystem)
- Health check probes
- Label and annotation consistency
- Namespace-scoped RBAC

### 4. Model Tests (`tests/test_self_monitoring_models.py`)

Tests for Pydantic models representing the CRD schema.

**Coverage: 23 tests**

**SelfMonitoringConfig Tests:**
```python
✅ test_defaults                             # Default values
✅ test_invalid_log_level                    # Log level validation
✅ test_valid_log_levels                     # All valid log levels
✅ test_invalid_tenant                       # Tenant validation
✅ test_invalid_tenant_start_hyphen          # Tenant format validation
✅ test_invalid_tenant_end_hyphen            # Tenant format validation
✅ test_valid_tenant_formats                 # Valid tenant formats
✅ test_invalid_scrape_interval              # Scrape interval validation
✅ test_valid_scrape_intervals               # Valid interval formats
✅ test_camelcase_input                      # CamelCase field aliases
✅ test_replicas_min_max                     # Replica count validation
✅ test_custom_resources                     # Resource configuration
✅ test_metrics_config                       # Metrics configuration
✅ test_logs_config                          # Logs configuration
```

**OculusSpec Integration Tests:**
```python
✅ test_oculus_spec_with_self_monitoring     # Integration with OculusSpec
✅ test_oculus_spec_defaults_enabled         # Default to enabled
✅ test_oculus_spec_camelcase                # CamelCase parsing
✅ test_to_crd_dict                          # CRD serialization
✅ test_disabled_serialization               # Disabled state serialization
```

**Key Validations:**
- Default values match CRD spec
- Field validation (log level, tenant, scrape interval, replicas)
- CamelCase/snake_case field aliases
- Integration with main OculusSpec model
- CRD-format serialization
- Nested configuration structures

## Test Results

### Self-Monitoring Tests: ✅ 58/58 PASSED

```bash
tests/test_alloy_builder.py         14 passed
tests/test_alloy_config.py          12 passed
tests/test_alloy_renderer.py         9 passed
tests/test_self_monitoring_models.py 23 passed
```

### Code Coverage

**AlloyBuilder:** 96% (74 statements, 3 missed)
**AlloyRiverConfig:** 100% (35 statements)
**AlloyRenderer:** 100% (21 statements)
**SelfMonitoringConfig Models:** 99% (included in models.py)

### Test Execution Time

- **Self-monitoring tests:** 0.63s
- **All tests:** Fast execution (<1s for self-monitoring suite)

## Test Categories

### Unit Tests

- **Config Generation:** River configuration syntax and structure
- **Model Validation:** Pydantic model constraints and defaults
- **Renderer Logic:** Configuration rendering and component selection

### Integration Tests

- **Builder Integration:** Kubernetes manifest generation
- **OculusSpec Integration:** Model integration with main spec
- **Gateway Dependency:** Dependency checking logic
- **Image Manager:** Version and image management

### Security Tests

- **RBAC Validation:** Role-based access control setup
- **Security Context:** Non-root user, read-only filesystem
- **Namespace Scoping:** Namespace-scoped resources and RBAC

### Configuration Tests

- **Custom Parameters:** Version, replicas, resources, tenant, log level, scrape interval
- **Feature Flags:** Metrics enabled/disabled, logs enabled/disabled
- **Gateway Integration:** Gateway URL generation and routing

## Edge Cases Tested

1. **Disabled State:** No resources generated when `enabled: false`
2. **Gateway Dependency:** No resources when gateway is disabled
3. **Partial Features:** Metrics-only or logs-only modes
4. **Custom Configurations:** Non-default values for all configurable parameters
5. **Invalid Inputs:** Validation errors for invalid log levels, tenants, intervals
6. **Namespace Handling:** Correct namespace in all service URLs and RBAC

## Validation Checklist

- ✅ Config generator tests pass
- ✅ Renderer tests pass
- ✅ Builder tests pass
- ✅ Model tests pass
- ✅ Edge cases covered
- ✅ Error cases tested
- ✅ Security hardening validated
- ✅ Gateway dependency tested
- ✅ Namespace scoping verified
- ✅ Custom configurations validated
- ✅ CRD alignment verified
- ✅ Integration with operator tested

## Running Tests

### Run all self-monitoring tests:
```bash
cd operator
pytest tests/test_alloy_*.py tests/test_self_monitoring_*.py -v
```

### Run specific test file:
```bash
pytest tests/test_alloy_builder.py -v
pytest tests/test_alloy_config.py -v
pytest tests/test_alloy_renderer.py -v
pytest tests/test_self_monitoring_models.py -v
```

### Run with coverage:
```bash
pytest tests/test_alloy_*.py tests/test_self_monitoring_*.py --cov=oculus_operator.builders.alloy_builder --cov=oculus_operator.configs.alloy --cov=oculus_operator.renderers.alloy_renderer --cov-report=html
```

## Test Quality Metrics

### Test Coverage by Component

| Component | Statements | Missed | Coverage |
|-----------|------------|---------|----------|
| AlloyBuilder | 74 | 3 | 96% |
| AlloyRiverConfig | 35 | 0 | 100% |
| AlloyRenderer | 21 | 0 | 100% |
| Models (self-monitoring) | Included in models.py | - | 99% |

### Test Assertions

- **Total Assertions:** ~200+
- **Average per Test:** ~3-4 assertions
- **Assertion Types:** 
  - Value assertions (equality, containment)
  - Type assertions (kind, metadata)
  - Structure assertions (keys, nested values)
  - Exception assertions (validation errors)

## Issues Found and Fixed During Testing

### Issue 1: BaseConfig Inheritance
- **Problem:** `AlloyRiverConfig` inherited from `BaseConfig` (Pydantic model)
- **Error:** `ValueError: "AlloyRiverConfig" object has no field "namespace"`
- **Fix:** Removed inheritance, made it a plain Python class
- **Test:** `test_alloy_renderer.py::test_render_enabled`

### Issue 2: Relabeling Rule Assertion
- **Problem:** Test looked for "app.kubernetes.io/part-of" instead of the actual label format
- **Error:** String assertion failed
- **Fix:** Updated test to check for `__meta_kubernetes_pod_label_app_kubernetes_io_part_of`
- **Test:** `test_alloy_config.py::test_relabeling_rules`

## Key Test Insights

### 1. Security Hardening Validated
All tests confirm security best practices:
- Non-root user (UID 65534)
- Read-only root filesystem
- No privilege escalation
- Namespace-scoped RBAC

### 2. Gateway Dependency Enforced
Tests verify that self-monitoring requires gateway:
- No resources built when gateway disabled
- Gateway URL correctly generated
- Remote write endpoints use gateway

### 3. Configuration Flexibility
Tests validate all configuration options:
- Custom versions, replicas, resources
- Feature toggles (metrics, logs)
- Custom tenant, log level, scrape interval

### 4. CRD Alignment
Model tests ensure Pydantic models align with CRD:
- Field aliases (camelCase ↔ snake_case)
- Default values match CRD defaults
- Validation rules match CRD constraints

## Next Steps

1. ✅ All tests passing
2. ✅ Code coverage excellent (96-100%)
3. ✅ Security hardening validated
4. ✅ Integration with operator verified
5. → Proceed to documentation (prompt 07)

## Summary

The self-monitoring feature has comprehensive test coverage with 58 tests validating:

- **Configuration Generation:** River config syntax, structure, and features
- **Model Validation:** Pydantic models with CRD alignment
- **Resource Building:** Kubernetes manifest generation
- **Security:** RBAC, security contexts, namespace scoping
- **Integration:** Gateway dependency, image management, operator integration
- **Edge Cases:** Disabled states, partial features, invalid inputs

All tests pass, coverage is excellent (96-100%), and the implementation is production-ready.

---

**Date:** December 1, 2025  
**Status:** ✅ COMPLETE  
**Next:** Documentation (07_documentation_prompt.md)

