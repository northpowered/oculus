# Agent Prompt: Refactor Main Entrypoint for Typer CLI

## Objective

Refactor the operator's main.py to use Typer CLI, enabling both the `run` command for the operator and a `cli` subcommand group for tools.

## Context

You are working on the Oculus operator. The current `main.py` directly runs the Kopf operator. We need to refactor it to use Typer CLI while maintaining full backward compatibility for operator functionality.

## Current State

- Main entry point: `operator/oculus_operator/main.py`
- Current behavior: `python main.py` starts the Kopf operator
- Uses Kopf handlers for startup/cleanup
- Has webhook configuration logic

## Task

1. Create CLI module structure
2. Refactor main.py to use Typer
3. Ensure `python main.py run` starts the operator (same as before)
4. Add `cli` subcommand group for future tools

## Requirements

### 1. Create CLI Module Directory

Create: `operator/oculus_operator/cli/__init__.py`

```python
"""CLI tools for Oculus operator debugging and development."""

import typer

cli_app = typer.Typer(
    name="cli",
    help="CLI tools for debugging and development",
    no_args_is_help=True,
)

# Commands will be registered by importing modules
# from oculus_operator.cli.config_generator import config_generator
# cli_app.command(name="config-generator")(config_generator)
```

### 2. Refactor main.py

Transform the current main.py to use Typer while preserving all existing functionality.

**Key changes:**
- Import typer and create app
- Move `main()` logic to `run()` command
- Add cli subcommand group
- Keep Kopf handlers unchanged

### 3. New main.py Structure

```python
"""
Main entry point for Oculus operator.
"""

import logging
import os
import asyncio
import typer
import kopf

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Import handlers to register them
from oculus_operator.metrics_server import MetricsServer
from oculus_operator.metrics import set_operator_info
import oculus_operator.handlers  # Register kopf handlers

# Import CLI subcommand
from oculus_operator.cli import cli_app

# Initialize metrics server
_metrics_server: MetricsServer = None

# Create Typer app
app = typer.Typer(
    name="oculus-operator",
    help="Oculus Kubernetes Operator - Manage observability platform deployments",
    no_args_is_help=True,
)

# Add CLI subcommand group
app.add_typer(cli_app, name="cli")


# Kopf handlers remain unchanged
@kopf.on.startup()
def startup_handler(logger, **kwargs):
    """Handler called when operator starts."""
    # ... existing startup logic ...


@kopf.on.cleanup()
def cleanup_handler(logger, **kwargs):
    """Handler called when operator shuts down."""
    # ... existing cleanup logic ...


@app.command()
def run(
    metrics_port: int = typer.Option(
        9090,
        "--metrics-port",
        "-m",
        envvar="METRICS_PORT",
        help="Port for Prometheus metrics server"
    ),
    log_level: str = typer.Option(
        "INFO",
        "--log-level",
        "-l",
        envvar="LOG_LEVEL",
        help="Logging level (DEBUG, INFO, WARNING, ERROR)"
    ),
):
    """Start the Oculus Kubernetes operator.
    
    This command starts the Kopf operator which watches for OculusPlatform
    custom resources and manages the observability stack deployment.
    """
    # Set log level
    logging.getLogger().setLevel(getattr(logging, log_level.upper()))
    
    # Set metrics port in environment for startup handler
    os.environ['METRICS_PORT'] = str(metrics_port)
    
    # Configure admission webhook server if certificates are provided
    settings = _configure_webhooks()
    
    # Run the operator
    asyncio.run(kopf.run(
        standalone=True,
        clusterwide=True,
        settings=settings,
    ))


def _configure_webhooks():
    """Configure webhook server if certificates are available."""
    cert_file = os.getenv('KOPF_WEBHOOKS_CERT_FILE')
    key_file = os.getenv('KOPF_WEBHOOKS_KEY_FILE')
    
    if cert_file and key_file:
        from kopf import OperatorSettings, WebhookServer
        
        webhook_port = int(os.getenv('KOPF_WEBHOOKS_PORT', '9443'))
        webhook_host = os.getenv('KOPF_WEBHOOKS_HOST', '0.0.0.0')
        ca_file = os.getenv('KOPF_WEBHOOKS_CA_FILE')
        
        admission_server = WebhookServer(
            port=webhook_port,
            host=webhook_host,
            certfile=cert_file,
            pkeyfile=key_file,
            cafile=ca_file,
        )
        
        settings = OperatorSettings()
        settings.admission.server = admission_server
        logger.info("Webhook server configured with certificates")
        return settings
    else:
        logger.warning(
            "Webhook certificates not found. Webhook validation will be disabled. "
            "Set KOPF_WEBHOOKS_CERT_FILE and KOPF_WEBHOOKS_KEY_FILE to enable webhooks."
        )
        return None


def main():
    """Entry point for the CLI."""
    app()


if __name__ == '__main__':
    main()
```

## Implementation Steps

1. **Create cli directory**
   ```bash
   mkdir -p operator/oculus_operator/cli
   ```

2. **Create cli/__init__.py**
   - Create the file with cli_app Typer instance
   - Add docstring and imports

3. **Refactor main.py**
   - Add typer import
   - Create main Typer app
   - Convert main() to run() command
   - Extract webhook config to helper function
   - Add cli_app as subcommand
   - Update __main__ block

4. **Test the refactored CLI**
   ```bash
   cd operator
   python -m oculus_operator.main --help
   python -m oculus_operator.main run --help
   python -m oculus_operator.main cli --help
   ```

## Validation Checklist

- [ ] `cli/__init__.py` created with cli_app
- [ ] main.py refactored to use Typer
- [ ] `python -m oculus_operator.main --help` shows run and cli commands
- [ ] `python -m oculus_operator.main run --help` shows run options
- [ ] `python -m oculus_operator.main cli --help` shows cli tools (empty for now)
- [ ] Kopf handlers still work (startup/cleanup)
- [ ] Webhook configuration logic preserved
- [ ] Environment variable support maintained

## Expected CLI Output

```
$ python -m oculus_operator.main --help

 Usage: main [OPTIONS] COMMAND [ARGS]...

 Oculus Kubernetes Operator - Manage observability platform deployments

╭─ Options ────────────────────────────────────────────────────────────────────╮
│ --help          Show this message and exit.                                  │
╰──────────────────────────────────────────────────────────────────────────────╯
╭─ Commands ───────────────────────────────────────────────────────────────────╮
│ cli    CLI tools for debugging and development                               │
│ run    Start the Oculus Kubernetes operator.                                 │
╰──────────────────────────────────────────────────────────────────────────────╯

$ python -m oculus_operator.main run --help

 Usage: main run [OPTIONS]

 Start the Oculus Kubernetes operator.

╭─ Options ────────────────────────────────────────────────────────────────────╮
│ --metrics-port  -m      INTEGER  Port for Prometheus metrics server          │
│                                  [default: 9090]                             │
│ --log-level     -l      TEXT     Logging level (DEBUG, INFO, WARNING, ERROR) │
│                                  [default: INFO]                             │
│ --help                           Show this message and exit.                 │
╰──────────────────────────────────────────────────────────────────────────────╯
```

## Common Issues and Solutions

### Issue: Import error for cli module
**Solution**: Ensure `cli/__init__.py` exists and is properly formatted

### Issue: Kopf handlers not registering
**Solution**: Keep the `import oculus_operator.handlers` line - it registers decorators

### Issue: asyncio.run error
**Solution**: Ensure no other event loop is running when calling asyncio.run

### Issue: Environment variables not working
**Solution**: Use `envvar` parameter in typer.Option for env var support

## Files Changed

| File | Change |
|------|--------|
| `operator/oculus_operator/cli/__init__.py` | New file |
| `operator/oculus_operator/main.py` | Refactored |

## Backward Compatibility

The refactored code maintains backward compatibility:

| Before | After | Equivalent |
|--------|-------|------------|
| `python main.py` | `python main.py run` | ✓ Same behavior |
| `METRICS_PORT=8080 python main.py` | `python main.py run -m 8080` | ✓ Same behavior |
| Webhook env vars | Webhook env vars | ✓ Unchanged |

## Next Steps

After completing this task:
1. Test the `run` command starts the operator correctly
2. Verify help text is accurate
3. Proceed to next prompt: `03_implement_config_generator.md`

## References

- Current main.py: `operator/oculus_operator/main.py`
- Typer documentation: https://typer.tiangolo.com/
- Kopf documentation: https://kopf.readthedocs.io/

