# Prompt 14: Cleanup and Finalization

## Objective

Complete the Pydantic refactoring by cleaning up deprecated code, removing old templates, and finalizing the migration.

## Context

With all builders migrated to use the new Pydantic renderers (Prompt 12) and all tests passing (Prompt 13), we can now safely remove the old template system.

**Current state:**
- ✅ New Pydantic configs in `oculus_operator/configs/`
- ✅ New renderers in `oculus_operator/renderers/`
- ✅ Builders migrated to use renderers
- ✅ All tests passing
- ⚠️ Old templates still exist in `oculus_operator/templates/`

## Prerequisites

- Complete Prompts 01-13 (all implementation, integration, and tests)
- All tests passing
- Builder integration complete

## Step 1: Audit Template Usage

First, verify no code still imports from templates:

```bash
cd operator

# Check for template imports
grep -r "from oculus_operator.templates" oculus_operator/ --include="*.py"
grep -r "from oculus_operator\.templates" tests/ --include="*.py"

# Check for template class references
grep -r "ConfigTemplate" oculus_operator/ --include="*.py"
grep -r "MimirDistributorConfig\|LokiDistributorConfig" oculus_operator/ --include="*.py"
```

If any imports are found, they must be migrated before proceeding.

## Step 2: Deprecate Templates Package

### Option A: Hard Delete (Recommended if all tests pass)

```bash
# Remove the entire templates directory
rm -rf oculus_operator/templates/
```

### Option B: Soft Deprecation (If gradual rollout needed)

Add deprecation warnings to template classes:

```python
# oculus_operator/templates/base.py
import warnings
from abc import ABC, abstractmethod


class ConfigTemplate(ABC):
    """
    DEPRECATED: Use oculus_operator.renderers instead.
    
    This class will be removed in a future version.
    """
    
    def __init__(self):
        warnings.warn(
            f"{self.__class__.__name__} is deprecated. "
            f"Use the corresponding renderer from oculus_operator.renderers instead.",
            DeprecationWarning,
            stacklevel=2,
        )
    
    @abstractmethod
    def render(self, namespace: str, spec) -> str:
        pass
```

## Step 3: Remove Unused Imports

Scan and clean up any lingering imports:

### Files to check:

```python
# oculus_operator/__init__.py
# Remove any template exports

# oculus_operator/builders/__init__.py
# Ensure no template imports

# tests/conftest.py
# Remove template fixtures if any
```

### Automated cleanup:

```bash
# Use autoflake to remove unused imports
pip install autoflake
autoflake --in-place --remove-all-unused-imports --recursive oculus_operator/
autoflake --in-place --remove-all-unused-imports --recursive tests/
```

## Step 4: Update Package Exports

### Update `oculus_operator/__init__.py`:

```python
"""Oculus Operator - Kubernetes operator for observability platform."""

from oculus_operator.models import OculusSpec, TenantSpec

# NEW: Export renderers as the primary API
from oculus_operator.renderers import (
    MimirRenderer,
    LokiRenderer,
    TempoRenderer,
    GrafanaRenderer,
    TraefikRenderer,
    ConsulRenderer,
)

__all__ = [
    # Models
    "OculusSpec",
    "TenantSpec",
    # Renderers
    "MimirRenderer",
    "LokiRenderer",
    "TempoRenderer",
    "GrafanaRenderer",
    "TraefikRenderer",
    "ConsulRenderer",
]
```

### Update `oculus_operator/renderers/__init__.py`:

```python
"""Configuration renderers for observability components."""

from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.renderers.mimir_renderer import MimirRenderer
from oculus_operator.renderers.loki_renderer import LokiRenderer
from oculus_operator.renderers.tempo_renderer import TempoRenderer
from oculus_operator.renderers.grafana_renderer import GrafanaRenderer
from oculus_operator.renderers.traefik_renderer import TraefikRenderer
from oculus_operator.renderers.consul_renderer import ConsulRenderer

__all__ = [
    "ConfigRenderer",
    "MimirRenderer",
    "LokiRenderer",
    "TempoRenderer",
    "GrafanaRenderer",
    "TraefikRenderer",
    "ConsulRenderer",
]
```

## Step 5: Clean Up Test Files

Remove any template-specific tests:

```bash
# Find template-related test files
find tests/ -name "*template*" -type f

# Review and remove if no longer needed
# rm tests/test_template_*.py  (if they exist)
```

Update test imports:

```python
# Before
from oculus_operator.templates import MimirDistributorConfig

# After (remove or replace with)
from oculus_operator.renderers import MimirRenderer
```

## Step 6: Lint and Format

```bash
cd operator

# Format with black
black oculus_operator/ tests/

# Sort imports with isort
isort oculus_operator/ tests/

# Type check with mypy
mypy oculus_operator/

# Run flake8
flake8 oculus_operator/ tests/
```

## Step 7: Final Test Run

```bash
# Full test suite
pytest tests/ -v

# With coverage report
pytest tests/ --cov=oculus_operator --cov-report=html --cov-report=term-missing

# Verify no deprecation warnings
pytest tests/ -W error::DeprecationWarning
```

## Step 8: Update Project Documentation

### Update `operator/README.md`:

Add section about the new configuration system:

```markdown
## Configuration System

The operator uses Pydantic models for type-safe configuration generation:

### Quick Start

```python
from oculus_operator.renderers import MimirRenderer
from oculus_operator.models import OculusSpec

# Parse CRD specification
spec = OculusSpec.model_validate(crd_data["spec"])

# Create renderer
renderer = MimirRenderer("oculus", spec)

# Generate configuration
config_yaml = renderer.render("distributor")
```

### Available Renderers

| Component | Renderer | Formats |
|-----------|----------|---------|
| Mimir | `MimirRenderer` | YAML |
| Loki | `LokiRenderer` | YAML |
| Tempo | `TempoRenderer` | YAML |
| Grafana | `GrafanaRenderer` | INI, YAML |
| Gateway | `TraefikRenderer` | YAML |
| Consul | `ConsulRenderer` | JSON |

See [Configuration Documentation](docs/CONFIG_MODELS.md) for details.
```

### Update `operator/PROJECT_STRUCTURE.md`:

```markdown
## Directory Structure

```
oculus_operator/
├── configs/              # Pydantic configuration models
│   ├── base.py           # Base classes (BaseConfig, LogLevel)
│   ├── validators.py     # Shared validators
│   ├── mimir/            # Mimir component configs
│   ├── loki/             # Loki component configs
│   ├── tempo/            # Tempo component configs
│   ├── grafana/          # Grafana configs (INI + datasources)
│   ├── traefik/          # Traefik/Gateway configs
│   └── consul/           # Consul configs
├── renderers/            # Configuration renderers
│   ├── base.py           # Base ConfigRenderer class
│   ├── mimir_renderer.py
│   ├── loki_renderer.py
│   ├── tempo_renderer.py
│   ├── grafana_renderer.py
│   ├── traefik_renderer.py
│   └── consul_renderer.py
├── builders/             # Kubernetes resource builders
├── generators/           # K8s API object generators
├── k8s_models/           # K8s resource Pydantic models
├── models.py             # CRD specification models
└── serialization.py      # CRD serialization utilities
```

**Note:** The `templates/` directory has been removed. Use `renderers/` for configuration generation.
```

## Step 9: Create Migration Changelog

Create `operator/CHANGELOG_PYDANTIC.md`:

```markdown
# Pydantic Migration Changelog

## Overview

The oculus-operator configuration system has been refactored to use Pydantic models.

## Changes

### Added
- `oculus_operator/configs/` - Type-safe configuration models for all components
- `oculus_operator/renderers/` - Configuration renderers replacing templates
- `oculus_operator/configs/validators.py` - Reusable validation functions
- Comprehensive unit tests for all new modules

### Changed
- All builders now use renderers instead of templates
- Configuration generation is now type-checked at development time
- Validation errors are caught earlier with better error messages

### Removed
- `oculus_operator/templates/` - Replaced by configs + renderers
- Legacy f-string based configuration generation

### Migration Guide

If you were importing from templates:

```python
# Before
from oculus_operator.templates import MimirDistributorConfig
config = MimirDistributorConfig().render(namespace, spec)

# After
from oculus_operator.renderers import MimirRenderer
renderer = MimirRenderer(namespace, spec)
config = renderer.render("distributor")
```

## Benefits

1. **Type Safety**: Full IDE support with autocompletion
2. **Validation**: Automatic validation against upstream requirements
3. **Maintainability**: Single source of truth for config schemas
4. **Testing**: Easier to test with mock specs
```

## Validation Checklist

- [ ] No imports from `oculus_operator.templates` remain
- [ ] Templates directory removed or deprecated
- [ ] All tests pass
- [ ] No linting errors
- [ ] No type checking errors
- [ ] Documentation updated
- [ ] README reflects new system
- [ ] PROJECT_STRUCTURE.md updated

## Final Directory Structure

After cleanup, the operator package should look like:

```
oculus_operator/
├── __init__.py
├── builders/
│   ├── __init__.py
│   ├── base.py
│   ├── mimir_builder.py
│   ├── loki_builder.py
│   ├── tempo_builder.py
│   ├── grafana_builder.py
│   ├── gateway_builder.py
│   └── consul_builder.py
├── configs/
│   ├── __init__.py
│   ├── base.py
│   ├── validators.py
│   ├── mimir/
│   ├── loki/
│   ├── tempo/
│   ├── grafana/
│   ├── traefik/
│   └── consul/
├── generators/
│   └── ...
├── handlers/
│   └── ...
├── k8s_models/
│   └── ...
├── renderers/
│   ├── __init__.py
│   ├── base.py
│   ├── mimir_renderer.py
│   ├── loki_renderer.py
│   ├── tempo_renderer.py
│   ├── grafana_renderer.py
│   ├── traefik_renderer.py
│   └── consul_renderer.py
├── models.py
└── serialization.py
```

**Note:** No `templates/` directory!

## Expected Outcome

After completing this prompt:
- Old template code completely removed
- Clean, well-organized codebase
- All documentation updated
- Ready for production deployment

## Sign-off Checklist

Before marking the Pydantic refactoring as complete:

- [ ] All 14 prompts completed
- [ ] All tests passing (>95% coverage)
- [ ] No deprecated code warnings
- [ ] Documentation complete
- [ ] Code reviewed
- [ ] Ready for merge to main branch

