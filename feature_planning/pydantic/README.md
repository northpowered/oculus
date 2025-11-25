# Pydantic Refactoring Plan for Oculus Operator

## Overview

This document outlines the comprehensive plan for refactoring the `oculus-operator` to fully leverage Pydantic for:
- Configuration serialization and deserialization
- Configuration rendering for component manifests
- CRD validation and type safety
- Component configuration alignment with upstream Grafana projects

## Current State Analysis

### Already Using Pydantic ✅
- `models.py` - CRD spec models (OculusSpec, TenantSpec, etc.)
- `k8s_models/` - Kubernetes resource models (Deployment, StatefulSet, etc.)
- `serialization.py` - Basic CRD serialization utilities

### Areas for Improvement 🔧

1. **Template Configuration Rendering**
   - Current: Manual f-string YAML generation in `templates/`
   - Target: Pydantic models with YAML serialization

2. **Component Configuration Models**
   - Current: No type-safe models for Mimir/Loki/Tempo/Grafana/Traefik/Consul configs
   - Target: Complete Pydantic models matching upstream configuration schemas

3. **Configuration Validation**
   - Current: Minimal validation against actual component requirements
   - Target: Strict validation matching Grafana Mimir/Loki/Tempo specs

4. **CRD-Model Alignment**
   - Current: Some drift between CRD YAML and Pydantic models
   - Target: Single source of truth with automated sync

## Goals

1. **Type Safety**: Full type coverage for all configurations
2. **Validation**: Comprehensive validation matching upstream component requirements
3. **Serialization**: Clean YAML/JSON serialization with proper field mapping
4. **Maintainability**: Single source of truth for configuration schemas
5. **Upstream Alignment**: Match Grafana Mimir, Loki, Tempo, and Grafana configuration schemas

## Implementation Phases

### Phase 1: Component Configuration Models
Create comprehensive Pydantic models for each observability component's configuration.

### Phase 2: Template Refactoring
Replace f-string templates with Pydantic model-based configuration rendering.

### Phase 3: Configuration Validation Enhancement
Add validators matching upstream component requirements.

### Phase 4: CRD-Model Synchronization
Ensure perfect alignment between CRD schema and Pydantic models.

### Phase 5: Testing & Documentation
Comprehensive test coverage and documentation updates.

## Directory Structure

```
feature_planning/pydantic/
├── README.md                    # This file
├── ARCHITECTURE.md              # Design decisions and architecture
├── IMPLEMENTATION_PLAN.md       # Detailed implementation steps
├── CHECKLIST.md                 # Progress tracking
├── CONFIG_VALIDATION.md         # Upstream config reference analysis
└── prompts/
    ├── 01_mimir_config_models.md     # Mimir Pydantic models
    ├── 02_loki_config_models.md      # Loki Pydantic models
    ├── 03_tempo_config_models.md     # Tempo Pydantic models
    ├── 04_grafana_config_models.md   # Grafana Pydantic models
    ├── 05_template_refactoring.md    # Renderer infrastructure
    ├── 06_validation_enhancement.md  # Validators
    ├── 07_crd_alignment.md           # CRD synchronization
    ├── 08_testing.md                 # Unit tests
    ├── 09_traefik_config_models.md   # Gateway/Traefik configs
    ├── 10_consul_config_models.md    # Consul KV store configs
    ├── 11_documentation.md           # API documentation
    ├── 12_builder_integration.md     # Migrate builders to renderers
    ├── 13_fix_failing_tests.md       # Fix regression tests
    └── 14_cleanup.md                 # Remove old templates, finalize
```

## Key Benefits

1. **Reduced Bugs**: Type checking catches configuration errors at development time
2. **Better DX**: IDE autocompletion and documentation for all config options
3. **Upstream Alignment**: Configurations validated against actual component requirements
4. **Easier Maintenance**: Single source of truth for configuration schemas
5. **Clean Serialization**: Consistent YAML/JSON output with proper camelCase handling

## References

- [Pydantic V2 Documentation](https://docs.pydantic.dev/latest/)
- [Grafana Mimir Configuration](https://grafana.com/docs/mimir/latest/configure/)
- [Grafana Loki Configuration](https://grafana.com/docs/loki/latest/configuration/)
- [Grafana Tempo Configuration](https://grafana.com/docs/tempo/latest/configuration/)
- [Grafana Configuration](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/)
- [Traefik Configuration](https://doc.traefik.io/traefik/reference/static-configuration/file/)
- [Consul Configuration](https://developer.hashicorp.com/consul/docs/agent/config)

## Related Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) - Detailed architecture and design
- [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) - Step-by-step implementation
- [CHECKLIST.md](CHECKLIST.md) - Progress tracking checklist
- [CONFIG_VALIDATION.md](CONFIG_VALIDATION.md) - Upstream configuration analysis

