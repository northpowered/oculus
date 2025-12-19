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
                    console.print(
                        f"[dim]Skipping {service_name} (disabled)[/dim]"
                    )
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
                    stats["components"][f"{service_name}/{component}"] = (
                        "success"
                    )

                    if verbose:
                        console.print(
                            f"  [green]✓[/green] {service_name}/{filename}"
                        )

                except Exception as e:
                    stats["failed"] += 1
                    stats["components"][f"{service_name}/{component}"] = (
                        f"failed: {e}"
                    )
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
        status = (
            "[green]✓[/green]" if config["enabled_check"](spec)
            else "[dim]○[/dim]"
        )
        console.print(f"  {status} {service_name}")

    # Render configurations
    console.print("\n[bold]Rendering Configurations...[/bold]")
    stats = render_component_configs(namespace, spec, output, verbose)

    # Print summary
    print_summary(stats, output)

    # Exit with error code if any failures
    if stats["failed"] > 0:
        raise typer.Exit(1)

