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

