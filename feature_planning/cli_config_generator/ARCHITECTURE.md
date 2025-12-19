# CLI Config Generator Architecture

## Overview

This document describes the technical architecture for the CLI-based config generator tool that allows local rendering of all Oculus component configurations from an OculusPlatform CRD file.

## High-Level Design

```
┌─────────────────────────────────────────────────────────────────┐
│                         main.py (Typer App)                     │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐    ┌─────────────────────────────────────────┐ │
│  │ run command │    │           cli subcommand group          │ │
│  │             │    │  ┌─────────────────────────────────────┐│ │
│  │ Start Kopf  │    │  │      config-generator command      ││ │
│  │  operator   │    │  │                                     ││ │
│  └─────────────┘    │  │  1. Parse CRD YAML                 ││ │
│                     │  │  2. Validate with OculusSpec       ││ │
│                     │  │  3. Call all renderers             ││ │
│                     │  │  4. Write output files             ││ │
│                     │  └─────────────────────────────────────┘│ │
│                     └─────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

## Module Structure

```
oculus_operator/
├── main.py                    # Typer app, run command
├── cli/
│   ├── __init__.py           # CLI subcommand group export
│   └── config_generator.py   # Config generator implementation
├── renderers/                 # Existing renderers (unchanged)
│   ├── mimir_renderer.py
│   ├── loki_renderer.py
│   ├── tempo_renderer.py
│   ├── grafana_renderer.py
│   ├── traefik_renderer.py
│   ├── consul_renderer.py
│   └── alloy_renderer.py
└── models.py                  # OculusSpec model (unchanged)
```

## Component Details

### 1. Main Entry Point (main.py)

Refactored to use Typer with two top-level commands:

```python
import typer
from oculus_operator.cli import cli_app

app = typer.Typer(
    name="oculus-operator",
    help="Oculus Kubernetes Operator CLI"
)

# Add CLI tools subcommand
app.add_typer(cli_app, name="cli", help="CLI tools for debugging and development")

@app.command()
def run():
    """Start the Oculus operator."""
    # Existing operator startup logic
    pass

if __name__ == "__main__":
    app()
```

### 2. CLI Module (cli/__init__.py)

Groups all CLI tools under a subcommand:

```python
import typer
from oculus_operator.cli.config_generator import config_generator

cli_app = typer.Typer(
    name="cli",
    help="CLI tools for debugging and development"
)

cli_app.command(name="config-generator")(config_generator)
```

### 3. Config Generator (cli/config_generator.py)

Core implementation that:

1. Accepts CRD file path and output directory
2. Parses YAML and validates with Pydantic
3. Instantiates all renderers
4. Generates configs for each component
5. Writes structured output

```python
def config_generator(
    crd_file: Path = typer.Argument(..., help="Path to OculusPlatform CRD YAML file"),
    output: Path = typer.Option("./output", "-o", "--output", help="Output directory"),
    verbose: bool = typer.Option(False, "-v", "--verbose", help="Verbose output"),
):
    """Generate all component configs from an OculusPlatform CRD."""
    pass
```

## Data Flow

```
┌──────────────────┐
│  CRD YAML File   │
│  (User Input)    │
└────────┬─────────┘
         │ 1. Read file
         ▼
┌──────────────────┐
│   YAML Parser    │
│    (PyYAML)      │
└────────┬─────────┘
         │ 2. Parse to dict
         ▼
┌──────────────────┐
│   OculusSpec     │
│   (Pydantic)     │
└────────┬─────────┘
         │ 3. Validate & create spec
         ▼
┌──────────────────────────────────────────────────────────────┐
│                     Renderer Orchestrator                     │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐        │
│  │  Mimir   │ │   Loki   │ │  Tempo   │ │ Grafana  │  ...   │
│  │ Renderer │ │ Renderer │ │ Renderer │ │ Renderer │        │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘        │
└───────┼────────────┼────────────┼────────────┼───────────────┘
        │            │            │            │
        ▼            ▼            ▼            ▼
┌──────────────────────────────────────────────────────────────┐
│                     Output Directory                          │
│  output/                                                      │
│  ├── mimir/*.yaml                                            │
│  ├── loki/*.yaml                                             │
│  ├── tempo/*.yaml                                            │
│  └── ...                                                      │
└──────────────────────────────────────────────────────────────┘
```

## Renderer Registry

Central registry mapping components to their renderers:

```python
RENDERER_REGISTRY = {
    "mimir": {
        "renderer": MimirRenderer,
        "components": ["distributor", "ingester", "querier", "query-frontend", 
                      "query-scheduler", "store-gateway", "compactor"],
        "extension": ".yaml",
        "enabled_check": lambda spec: spec.mimir and spec.mimir.enabled,
    },
    "loki": {
        "renderer": LokiRenderer,
        "components": ["distributor", "ingester", "querier", "query-frontend", "compactor"],
        "extension": ".yaml",
        "enabled_check": lambda spec: spec.loki and spec.loki.enabled,
    },
    "tempo": {
        "renderer": TempoRenderer,
        "components": ["distributor", "ingester", "querier", "compactor", "metrics-generator"],
        "extension": ".yaml",
        "enabled_check": lambda spec: spec.tempo and spec.tempo.enabled,
    },
    "gateway": {
        "renderer": TraefikRenderer,
        "components": ["static", "dynamic"],
        "extension": ".yaml",
        "enabled_check": lambda spec: spec.gateway and spec.gateway.enabled,
    },
    "grafana": {
        "renderer": GrafanaRenderer,
        "components": ["server", "datasources"],
        "extension": {
            "server": ".ini",
            "datasources": ".yaml",
        },
        "filename_override": {
            "server": "grafana.ini",
            "datasources": "datasources.yaml",
        },
        "enabled_check": lambda spec: spec.grafana and spec.grafana.enabled,
    },
    "consul": {
        "renderer": ConsulRenderer,
        "components": ["server"],
        "extension": ".json",
        "enabled_check": lambda spec: spec.consul and spec.consul.enabled,
    },
    "alloy": {
        "renderer": AlloyRenderer,
        "components": ["config"],
        "extension": ".river",
        "filename_override": {"config": "config.river"},
        "enabled_check": lambda spec: spec.self_monitoring and spec.self_monitoring.enabled,
    },
}
```

## Output Structure

```
output/
├── mimir/
│   ├── distributor.yaml      # MimirRenderer.render("distributor")
│   ├── ingester.yaml         # MimirRenderer.render("ingester")
│   ├── querier.yaml          # MimirRenderer.render("querier")
│   ├── query-frontend.yaml   # MimirRenderer.render("query-frontend")
│   ├── query-scheduler.yaml  # MimirRenderer.render("query-scheduler")
│   ├── store-gateway.yaml    # MimirRenderer.render("store-gateway")
│   └── compactor.yaml        # MimirRenderer.render("compactor")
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
│   ├── static.yaml           # Traefik static config
│   └── dynamic.yaml          # Traefik dynamic config
├── grafana/
│   ├── grafana.ini           # Grafana server config (INI format)
│   └── datasources.yaml      # Grafana datasources
├── consul/
│   └── server.json           # Consul server config (JSON format)
└── alloy/
    └── config.river          # Alloy River config
```

## Error Handling

### CRD Validation Errors

```python
try:
    spec = OculusSpec(**crd_data.get("spec", {}))
except ValidationError as e:
    console.print("[red]CRD Validation Failed:[/red]")
    for error in e.errors():
        console.print(f"  - {error['loc']}: {error['msg']}")
    raise typer.Exit(1)
```

### Rendering Errors

```python
try:
    config = renderer.render(component)
except Exception as e:
    console.print(f"[yellow]Warning: Failed to render {component}: {e}[/yellow]")
    # Continue with other components
```

## CLI Options

| Option | Short | Type | Default | Description |
|--------|-------|------|---------|-------------|
| `--output` | `-o` | Path | `./output` | Output directory for generated configs |
| `--verbose` | `-v` | bool | False | Show detailed rendering progress |
| `--only` | | str | None | Only render specific component (e.g., "mimir") |
| `--format` | `-f` | str | "files" | Output format: "files" or "stdout" |

## Integration Points

### Existing Code Reuse

1. **OculusSpec** - Used directly for CRD parsing and validation
2. **All Renderers** - Used as-is without modification
3. **Config Classes** - Underlying Pydantic config classes unchanged

### Minimal Changes

The implementation requires no changes to existing rendering logic:

- Renderers receive `namespace` and `spec` as before
- Config classes generate output in their existing formats
- Only the orchestration layer is new

## Future Extensions

The CLI architecture supports future tools:

```python
cli_app.command(name="validate")(validate_crd)       # Validate CRD without rendering
cli_app.command(name="diff")(diff_configs)           # Compare two CRD configs
cli_app.command(name="schema")(export_schema)        # Export JSON Schema
```

