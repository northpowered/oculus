"""
Main entry point for Oculus operator.
"""

import logging
import os
import asyncio
import typer
import kopf
from oculus_operator.metrics_server import MetricsServer
from oculus_operator.metrics import set_operator_info
import oculus_operator.handlers  # noqa: F401
from oculus_operator.cli import cli_app

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Initialize metrics server
_metrics_server: MetricsServer = None

# Create Typer app
app = typer.Typer(
    name="oculus-operator",
    help=(
        "Oculus Kubernetes Operator - "
        "Manage observability platform deployments"
    ),
    no_args_is_help=True,
)

# Add CLI subcommand group
app.add_typer(cli_app, name="cli")


# Kopf handlers remain unchanged
@kopf.on.startup()
def startup_handler(logger, **kwargs):
    """Handler called when operator starts."""
    logger.info("="*100)
    logger.info("🚀 OCULUS OPERATOR STARTING UP")
    logger.info("="*100)

    # Get operator version
    version = os.getenv('OPERATOR_VERSION', '0.1.0')
    build_date = os.getenv('BUILD_DATE', 'unknown')
    logger.info(f"📦 Version: {version}")
    logger.info(f"📅 Build Date: {build_date}")
    logger.info("")

    # Start metrics server
    global _metrics_server
    metrics_port = int(os.getenv('METRICS_PORT', '9090'))
    _metrics_server = MetricsServer(port=metrics_port)
    try:
        _metrics_server.start()
        logger.info(f"📊 Metrics server started on port {metrics_port}")
    except Exception as e:
        logger.error(f"❌ Failed to start metrics server: {e}")

    # Set operator info
    set_operator_info(version, build_date)

    logger.info("")
    logger.info("✅ Operator initialization complete")
    logger.info("👀 Watching for OculusPlatform resources cluster-wide...")
    logger.info("="*100)


@kopf.on.cleanup()
def cleanup_handler(logger, **kwargs):
    """Handler called when operator shuts down."""
    logger.info("Oculus operator shutting down...")

    # Stop metrics server
    global _metrics_server
    if _metrics_server:
        _metrics_server.stop()
        logger.info("Metrics server stopped")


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
            "Webhook certificates not found. "
            "Webhook validation will be disabled. "
            "Set KOPF_WEBHOOKS_CERT_FILE and KOPF_WEBHOOKS_KEY_FILE "
            "to enable webhooks."
        )
        return None


def main():
    """Entry point for the CLI."""
    app()


if __name__ == '__main__':
    main()
