# CLI Config Generator Feature

**Status:** In Progress  
**Target:** Prototype Phase

## Overview

Transform the operator entrypoint to use Typer CLI library, enabling a universal command structure:

- `python main.py run` - Start the Kopf operator (current behavior)
- `python main.py cli config-generator <crd-file>` - Generate all component configs locally for debugging

## Motivation

Currently, debugging configuration generation requires running the operator in a Kubernetes cluster. This feature allows developers to:

1. Test configuration rendering locally without a cluster
2. Validate CRD specifications before deployment
3. Inspect generated configs for all components
4. Debug configuration issues faster

## Quick Links

- **[Architecture](ARCHITECTURE.md)** - Technical design and decisions
- **[Checklist](CHECKLIST.md)** - Implementation progress tracking
- **[Prompts](prompts/)** - Agent prompts for implementation

## CLI Structure

```
main.py
├── run                  # Start the Kopf operator
└── cli                  # Tools subcommand group
    └── config-generator # Render configs from CRD
```

## Usage

### Start Operator

```bash
python -m oculus_operator.main run
```

### Generate Configs

```bash
python -m oculus_operator.main cli config-generator examples/crd/oculus-platform.yaml -o ./output
```

This generates:

```
output/
├── mimir/
│   ├── distributor.yaml
│   ├── ingester.yaml
│   ├── querier.yaml
│   ├── query-frontend.yaml
│   ├── query-scheduler.yaml
│   ├── store-gateway.yaml
│   └── compactor.yaml
├── loki/
│   ├── distributor.yaml
│   ├── ingester.yaml
│   ├── querier.yaml
│   ├── query-frontend.yaml
│   └── compactor.yaml
├── tempo/
│   ├── distributor.yaml
│   ├── ingester.yaml
│   ├── querier.yaml
│   ├── compactor.yaml
│   └── metrics-generator.yaml
├── gateway/
│   ├── static.yaml
│   └── dynamic.yaml
├── grafana/
│   ├── grafana.ini
│   └── datasources.yaml
├── consul/
│   └── server.json
└── alloy/
    └── config.river
```

## Key Features

1. **CRD Parsing** - Uses existing `OculusSpec` Pydantic model for validation
2. **All Renderers** - Leverages all existing config renderers
3. **Structured Output** - Organized directory structure by component
4. **Rich Output** - Colored console output with progress indicators
5. **Validation** - Reports CRD validation errors before rendering

## Implementation Phases

| Phase | Description | Status |
|-------|-------------|--------|
| 1 | Add Typer dependency | Pending |
| 2 | Refactor main.py entrypoint | Pending |
| 3 | Implement config-generator tool | Pending |
| 4 | Add tests | Pending |
| 5 | Documentation | Pending |
| 6 | Update Dockerfile and Helm chart | Pending |

## Files to Create/Modify

### New Files

- `operator/oculus_operator/cli/__init__.py` - CLI module init
- `operator/oculus_operator/cli/config_generator.py` - Config generator command

### Modified Files

- `operator/pyproject.toml` - Add typer dependency
- `operator/oculus_operator/main.py` - Refactor to use Typer
- `operator/Dockerfile` - Update CMD to use new CLI entrypoint
- `helm/oculus-operator/templates/deployment.yaml` - Add command/args support
- `helm/oculus-operator/values.yaml` - Add CLI configuration options

## Agent Prompts

Located in `prompts/` directory:

1. `01_add_typer_dependency.md` - Add Typer to dependencies
2. `02_refactor_main_entrypoint.md` - Refactor main.py for Typer
3. `03_implement_config_generator.md` - Implement the generator tool
4. `04_add_tests.md` - Create test suite
5. `05_documentation.md` - Add user documentation
6. `06_update_dockerfile_helm.md` - Update Dockerfile and Helm chart for new CLI

## Dependencies

- `typer[all]>=0.9.0` - CLI framework with rich support
- Existing renderers in `oculus_operator/renderers/`
- Existing models in `oculus_operator/models.py`

## Success Criteria

- [ ] `python main.py run` starts the operator (backward compatible)
- [ ] `python main.py cli config-generator <crd>` generates all configs
- [ ] Output directory structure is organized by component
- [ ] CRD validation errors are reported clearly
- [ ] Tests cover CLI commands and config generation
- [ ] Documentation explains usage

## Example

```bash
# Generate configs from example CRD
python -m oculus_operator.main cli config-generator \
  examples/crd/oculus-platform.yaml \
  --output ./debug-configs

# View generated Mimir distributor config
cat ./debug-configs/mimir/distributor.yaml
```

