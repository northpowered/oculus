# Manifest Generation Tests

This document describes the test suite for manifest generation (generators, builders, templates).

## Test Structure

### TestGenerators
Tests for individual Kubernetes resource generators:
- `test_configmap_generator`: Tests ConfigMap generation
- `test_service_generator`: Tests Service generation
- `test_service_account_generator`: Tests ServiceAccount generation
- `test_role_generator`: Tests Role generation
- `test_role_binding_generator`: Tests RoleBinding generation

### TestTemplates
Tests for configuration templates:
- `test_mimir_distributor_template`: Tests Mimir Distributor config template
- `test_loki_distributor_template`: Tests Loki Distributor config template
- `test_tempo_distributor_template`: Tests Tempo Distributor config template
- `test_grafana_template`: Tests Grafana config template
- `test_consul_template`: Tests Consul config template

### TestBuilders
Tests for component builders:
- `test_mimir_builder`: Tests Mimir builder generates all resources
- `test_loki_builder`: Tests Loki builder generates all resources
- `test_tempo_builder`: Tests Tempo builder generates all resources
- `test_grafana_builder`: Tests Grafana builder generates all resources
- `test_consul_builder`: Tests Consul builder generates all resources
- `test_minio_builder_disabled`: Tests MinIO builder when disabled
- `test_minio_builder_enabled`: Tests MinIO builder when enabled

### TestComponentBuilder
Tests for ComponentBuilder orchestrator:
- `test_component_builder_all_components`: Tests building all components
- `test_component_builder_single_component`: Tests building single component
- `test_component_builder_build_component`: Tests building specific component

### TestResourceApplication
Tests for resource application (mocked Kubernetes API):
- `test_apply_configmap`: Tests applying ConfigMap via mocked API
- `test_apply_deployment`: Tests applying Deployment via mocked API

### TestResourceValidation
Tests for resource validation:
- `test_configmap_has_required_fields`: Validates ConfigMap structure
- `test_deployment_has_required_fields`: Validates Deployment structure
- `test_service_has_required_fields`: Validates Service structure
- `test_all_resources_have_namespace`: Validates all resources have namespace
- `test_all_resources_have_labels`: Validates all resources have labels

## Running Tests

```bash
# Run all manifest generation tests
uv run pytest tests/test_manifest_generation.py -v

# Run specific test class
uv run pytest tests/test_manifest_generation.py::TestGenerators -v

# Run with coverage
uv run pytest tests/test_manifest_generation.py --cov=oculus_operator/generators --cov=oculus_operator/builders --cov=oculus_operator/templates
```

## Validation Scripts

### validate_generation.py
Validates generated manifests:
- Generates all manifests for a test spec
- Validates YAML syntax
- Validates Kubernetes resource structure
- Checks for required fields

Usage:
```bash
uv run python scripts/validate_generation.py --namespace test-ns
uv run python scripts/validate_generation.py --namespace test-ns --output-dir /tmp/manifests
```

### compare_manifests.py
Compares generated manifests with static manifests:
- Generates manifests from models
- Loads static manifests from `k8s/` directory
- Compares structure (functional equivalence)
- Reports differences

Usage:
```bash
uv run python scripts/compare_manifests.py --base-dir /path/to/project --namespace oculus
uv run python scripts/compare_manifests.py --base-dir /path/to/project --namespace oculus --verbose
```

## Test Coverage

The test suite covers:
- ✅ All generator classes
- ✅ All template classes
- ✅ All builder classes
- ✅ ComponentBuilder orchestrator
- ✅ Resource validation
- ✅ Resource application (mocked)
- ✅ YAML syntax validation
- ✅ Kubernetes structure validation

