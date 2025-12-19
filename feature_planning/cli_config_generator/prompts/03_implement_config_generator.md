# Agent Prompt: Implement Config Generator CLI Tool

## Objective

Implement the `config-generator` CLI command that renders all component configurations from an OculusPlatform CRD YAML file for local debugging.

## Context

You are working on the Oculus operator. We have refactored main.py to use Typer and created the CLI module structure. Now we need to implement the core config generator tool that uses existing renderers to generate all component configurations locally.

## Current State

- CLI module exists: `operator/oculus_operator/cli/__init__.py`
- All renderers exist in `operator/oculus_operator/renderers/`
- OculusSpec model exists in `operator/oculus_operator/models.py`
- Example CRDs exist in `examples/crd/`

## Task

Create the config generator command that:
1. Accepts a CRD YAML file as input
2. Parses and validates using OculusSpec
3. Uses all existing renderers to generate configs
4. Writes output to a structured directory

## Requirements

### 1. Create config_generator.py

Location: `operator/oculus_operator/cli/config_generator.py`

### 2. Complete Implementation

```python
"""Config generator CLI tool for debugging configuration rendering."""

import os
from pathlib import Path
from typing import Optional

import typer
import yaml
from pydantic import ValidationError
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from oculus_operator.models import OculusSpec
from oculus_operator.renderers import (
    MimirRenderer,
    LokiRenderer,
    TempoRenderer,
    GrafanaRenderer,
    TraefikRenderer,
    ConsulRenderer,
    AlloyRenderer,
)

console = Console()

# Registry of all renderers and their components
RENDERER_REGISTRY = {
    "mimir": {
        "renderer_class": MimirRenderer,
        "components": [
            "distributor",
            "ingester", 
            "querier",
            "query-frontend",
            "query-scheduler",
            "store-gateway",
            "compactor",
        ],
        "extension": ".yaml",
        "enabled_check": lambda spec: spec.mimir and spec.mimir.enabled,
    },
    "loki": {
        "renderer_class": LokiRenderer,
        "components": [
            "distributor",
            "ingester",
            "querier",
            "query-frontend",
            "compactor",
        ],
        "extension": ".yaml",
        "enabled_check": lambda spec: spec.loki and spec.loki.enabled,
    },
    "tempo": {
        "renderer_class": TempoRenderer,
        "components": [
            "distributor",
            "ingester",
            "querier",
            "compactor",
            "metrics-generator",
        ],
        "extension": ".yaml",
        "enabled_check": lambda spec: spec.tempo and spec.tempo.enabled,
    },
    "gateway": {
        "renderer_class": TraefikRenderer,
        "components": ["static", "dynamic"],
        "extension": ".yaml",
        "enabled_check": lambda spec: spec.gateway and spec.gateway.enabled,
    },
    "grafana": {
        "renderer_class": GrafanaRenderer,
        "components": ["server", "datasources"],
        "extension": ".yaml",
        "filename_override": {
            "server": "grafana.ini",
            "datasources": "datasources.yaml",
        },
        "enabled_check": lambda spec: spec.grafana and spec.grafana.enabled,
    },
    "consul": {
        "renderer_class": ConsulRenderer,
        "components": ["server"],
        "extension": ".json",
        "enabled_check": lambda spec: spec.consul and spec.consul.enabled,
    },
    "alloy": {
        "renderer_class": AlloyRenderer,
        "components": ["config"],
        "extension": ".river",
        "filename_override": {"config": "config.river"},
        "enabled_check": lambda spec: (
            spec.self_monitoring and spec.self_monitoring.enabled
        ),
    },
}


def load_crd_file(crd_path: Path) -> dict:
    """Load and parse CRD YAML file.
    
    Args:
        crd_path: Path to the CRD YAML file
        
    Returns:
        Parsed YAML as dictionary
        
    Raises:
        typer.Exit: If file cannot be read or parsed
    """
    try:
        with open(crd_path, 'r') as f:
            # Load only the first document if multiple exist
            documents = list(yaml.safe_load_all(f))
            if not documents:
                console.print("[red]Error:[/red] CRD file is empty")
                raise typer.Exit(1)
            return documents[0]
    except FileNotFoundError:
        console.print(f"[red]Error:[/red] File not found: {crd_path}")
        raise typer.Exit(1)
    except yaml.YAMLError as e:
        console.print(f"[red]Error:[/red] Invalid YAML: {e}")
        raise typer.Exit(1)


def validate_crd(crd_data: dict) -> OculusSpec:
    """Validate CRD data and create OculusSpec.
    
    Args:
        crd_data: Parsed CRD dictionary
        
    Returns:
        Validated OculusSpec instance
        
    Raises:
        typer.Exit: If validation fails
    """
    # Extract spec from CRD structure
    spec_data = crd_data.get("spec", crd_data)
    
    try:
        return OculusSpec(**spec_data)
    except ValidationError as e:
        console.print("[red]CRD Validation Failed:[/red]")
        table = Table(show_header=True, header_style="bold red")
        table.add_column("Field")
        table.add_column("Error")
        
        for error in e.errors():
            field = " -> ".join(str(loc) for loc in error["loc"])
            table.add_row(field, error["msg"])
        
        console.print(table)
        raise typer.Exit(1)


def get_output_filename(
    component: str, 
    extension: str,
    filename_override: Optional[dict] = None
) -> str:
    """Get the output filename for a component.
    
    Args:
        component: Component name
        extension: Default file extension
        filename_override: Optional dict of component -> filename overrides
        
    Returns:
        Filename string
    """
    if filename_override and component in filename_override:
        return filename_override[component]
    return f"{component}{extension}"


def render_component_configs(
    namespace: str,
    spec: OculusSpec,
    output_dir: Path,
    verbose: bool = False,
) -> dict:
    """Render all component configurations.
    
    Args:
        namespace: Kubernetes namespace
        spec: Validated OculusSpec
        output_dir: Output directory path
        verbose: Show verbose output
        
    Returns:
        Dictionary with render statistics
    """
    stats = {
        "total": 0,
        "success": 0,
        "skipped": 0,
        "failed": 0,
        "components": {},
    }
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        
        for service_name, config in RENDERER_REGISTRY.items():
            # Check if component is enabled
            if not config["enabled_check"](spec):
                if verbose:
                    console.print(f"[dim]Skipping {service_name} (disabled)[/dim]")
                stats["skipped"] += len(config["components"])
                continue
            
            # Create service output directory
            service_dir = output_dir / service_name
            service_dir.mkdir(parents=True, exist_ok=True)
            
            # Initialize renderer
            renderer_class = config["renderer_class"]
            renderer = renderer_class(namespace, spec)
            
            # Render each component
            for component in config["components"]:
                stats["total"] += 1
                task = progress.add_task(
                    f"Rendering {service_name}/{component}...",
                    total=None
                )
                
                try:
                    # Render configuration
                    content = renderer.render(component)
                    
                    # Determine output filename
                    filename = get_output_filename(
                        component,
                        config["extension"],
                        config.get("filename_override"),
                    )
                    
                    # Write to file
                    output_path = service_dir / filename
                    with open(output_path, 'w') as f:
                        f.write(content)
                    
                    stats["success"] += 1
                    stats["components"][f"{service_name}/{component}"] = "success"
                    
                    if verbose:
                        console.print(
                            f"  [green]✓[/green] {service_name}/{filename}"
                        )
                    
                except Exception as e:
                    stats["failed"] += 1
                    stats["components"][f"{service_name}/{component}"] = f"failed: {e}"
                    console.print(
                        f"  [red]✗[/red] {service_name}/{component}: {e}"
                    )
                
                progress.remove_task(task)
    
    return stats


def print_summary(stats: dict, output_dir: Path):
    """Print rendering summary.
    
    Args:
        stats: Statistics dictionary
        output_dir: Output directory path
    """
    console.print()
    
    # Create summary panel
    summary = f"""[bold]Config Generation Complete[/bold]

Output directory: [cyan]{output_dir.absolute()}[/cyan]

[green]✓ Success:[/green] {stats['success']} configs
[yellow]○ Skipped:[/yellow] {stats['skipped']} configs (disabled components)
[red]✗ Failed:[/red] {stats['failed']} configs
"""
    
    console.print(Panel(summary, title="Summary", border_style="blue"))
    
    # Show output structure
    if stats['success'] > 0:
        console.print("\n[bold]Output Structure:[/bold]")
        for service_dir in sorted(output_dir.iterdir()):
            if service_dir.is_dir():
                console.print(f"  [cyan]{service_dir.name}/[/cyan]")
                for file in sorted(service_dir.iterdir()):
                    console.print(f"    {file.name}")


def config_generator(
    crd_file: Path = typer.Argument(
        ...,
        help="Path to OculusPlatform CRD YAML file",
        exists=True,
        file_okay=True,
        dir_okay=False,
        readable=True,
    ),
    output: Path = typer.Option(
        Path("./output"),
        "--output", "-o",
        help="Output directory for generated configs",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose", "-v",
        help="Show verbose output with file paths",
    ),
    namespace_override: Optional[str] = typer.Option(
        None,
        "--namespace", "-n",
        help="Override namespace from CRD",
    ),
):
    """Generate all component configs from an OculusPlatform CRD.
    
    This tool renders configuration files for all enabled components
    (Mimir, Loki, Tempo, Grafana, Gateway, Consul, Alloy) based on
    the provided OculusPlatform CRD specification.
    
    Useful for debugging configuration generation without deploying
    to a Kubernetes cluster.
    
    Example:
        $ python -m oculus_operator.main cli config-generator \\
            examples/crd/oculus-platform.yaml -o ./debug-configs
    """
    console.print(Panel(
        "[bold blue]Oculus Config Generator[/bold blue]\n"
        f"CRD: {crd_file}\n"
        f"Output: {output}",
        title="Config Generator",
        border_style="blue",
    ))
    
    # Load CRD file
    console.print("\n[bold]Loading CRD...[/bold]")
    crd_data = load_crd_file(crd_file)
    
    # Validate CRD
    console.print("[bold]Validating CRD...[/bold]")
    spec = validate_crd(crd_data)
    console.print("[green]✓[/green] CRD validation successful")
    
    # Determine namespace
    namespace = namespace_override or spec.namespace
    console.print(f"[bold]Namespace:[/bold] {namespace}")
    
    # Create output directory
    output.mkdir(parents=True, exist_ok=True)
    
    # Print enabled components
    console.print("\n[bold]Enabled Components:[/bold]")
    for service_name, config in RENDERER_REGISTRY.items():
        status = "[green]✓[/green]" if config["enabled_check"](spec) else "[dim]○[/dim]"
        console.print(f"  {status} {service_name}")
    
    # Render configurations
    console.print("\n[bold]Rendering Configurations...[/bold]")
    stats = render_component_configs(namespace, spec, output, verbose)
    
    # Print summary
    print_summary(stats, output)
    
    # Exit with error code if any failures
    if stats["failed"] > 0:
        raise typer.Exit(1)
```

### 3. Update cli/__init__.py

Update the CLI module to register the config generator:

```python
"""CLI tools for Oculus operator debugging and development."""

import typer

from oculus_operator.cli.config_generator import config_generator

cli_app = typer.Typer(
    name="cli",
    help="CLI tools for debugging and development",
    no_args_is_help=True,
)

# Register config-generator command
cli_app.command(name="config-generator")(config_generator)
```

## Implementation Steps

1. **Create config_generator.py**
   - Create the file in `operator/oculus_operator/cli/`
   - Implement all functions as shown above

2. **Update cli/__init__.py**
   - Import and register the config_generator command

3. **Test with example CRD**
   ```bash
   cd operator
   python -m oculus_operator.main cli config-generator \
     ../examples/crd/oculus-platform.yaml -o ./test-output -v
   ```

4. **Verify output structure**
   ```bash
   tree ./test-output
   ```

## Expected Output Structure

```
test-output/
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

## Expected CLI Output

```
$ python -m oculus_operator.main cli config-generator examples/crd/oculus-platform.yaml -o ./output

╭─────────────────── Config Generator ───────────────────╮
│ Oculus Config Generator                                │
│ CRD: examples/crd/oculus-platform.yaml                 │
│ Output: output                                         │
╰────────────────────────────────────────────────────────╯

Loading CRD...
Validating CRD...
✓ CRD validation successful
Namespace: oculus

Enabled Components:
  ✓ mimir
  ✓ loki
  ✓ tempo
  ✓ gateway
  ✓ grafana
  ✓ consul
  ○ alloy

Rendering Configurations...

╭───────────────────── Summary ─────────────────────────╮
│ Config Generation Complete                            │
│                                                       │
│ Output directory: /path/to/output                     │
│                                                       │
│ ✓ Success: 22 configs                                 │
│ ○ Skipped: 1 configs (disabled components)            │
│ ✗ Failed: 0 configs                                   │
╰───────────────────────────────────────────────────────╯

Output Structure:
  consul/
    server.json
  grafana/
    grafana.ini
    datasources.yaml
  gateway/
    static.yaml
    dynamic.yaml
  loki/
    distributor.yaml
    ingester.yaml
    querier.yaml
    query-frontend.yaml
    compactor.yaml
  mimir/
    distributor.yaml
    ingester.yaml
    querier.yaml
    query-frontend.yaml
    query-scheduler.yaml
    store-gateway.yaml
    compactor.yaml
  tempo/
    distributor.yaml
    ingester.yaml
    querier.yaml
    compactor.yaml
    metrics-generator.yaml
```

## Validation Checklist

- [ ] `config_generator.py` created with all functions
- [ ] `cli/__init__.py` updated to register command
- [ ] `python -m oculus_operator.main cli config-generator --help` works
- [ ] Command loads CRD YAML files
- [ ] Validates CRD with clear error messages
- [ ] Renders all component configs for enabled components
- [ ] Skips disabled components
- [ ] Creates proper output directory structure
- [ ] Handles multi-document YAML (uses first document)
- [ ] Shows progress with Rich formatting
- [ ] Prints summary with statistics
- [ ] Returns exit code 1 on failures

## Error Handling

### CRD Not Found
```
Error: File not found: /path/to/crd.yaml
```

### Invalid YAML
```
Error: Invalid YAML: <details>
```

### Validation Error
```
CRD Validation Failed:
┏━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Field                   ┃ Error                                  ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ storage -> s3 -> endpoint │ field required                       │
└─────────────────────────┴───────────────────────────────────────┘
```

### Rendering Error
```
  ✗ mimir/distributor: <error details>
```

## Common Issues and Solutions

### Issue: Import errors for renderers
**Solution**: Ensure all renderers are exported in `renderers/__init__.py`

### Issue: Rich not installed
**Solution**: Ensure `typer[all]` is installed (includes rich)

### Issue: Output directory permissions
**Solution**: Check write permissions for output directory

### Issue: Multi-document YAML issues
**Solution**: Tool uses `yaml.safe_load_all()` and takes first document

## Next Steps

After completing this task:
1. Test with various example CRDs
2. Verify all component configs render correctly
3. Check output format matches expected format
4. Proceed to next prompt: `04_add_tests.md`

## References

- Existing renderers: `operator/oculus_operator/renderers/`
- Models: `operator/oculus_operator/models.py`
- Example CRDs: `examples/crd/`
- Typer documentation: https://typer.tiangolo.com/
- Rich documentation: https://rich.readthedocs.io/

