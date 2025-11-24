"""
Main entry point for Oculus operator.
"""

import logging
import os
import kopf
import asyncio
# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Import handlers to register them
from oculus_operator.metrics_server import MetricsServer
from oculus_operator.metrics import set_operator_info
import oculus_operator.handlers  # Register kopf handlers (create/update/delete/validate)

# Initialize metrics server
_metrics_server: MetricsServer = None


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


def main():
    """Main entry point for the operator."""
    # Configure admission webhook server if certificates are provided
    # In Kubernetes deployments, certificates are mounted as secrets
    # For local development without certificates, webhooks will be disabled
    settings = None
    cert_file = os.getenv('KOPF_WEBHOOKS_CERT_FILE')
    key_file = os.getenv('KOPF_WEBHOOKS_KEY_FILE')
    
    if cert_file and key_file:
        # Configure webhook server with certificates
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
    else:
        logger.warning(
            "Webhook certificates not found. Webhook validation will be disabled. "
            "Set KOPF_WEBHOOKS_CERT_FILE and KOPF_WEBHOOKS_KEY_FILE to enable webhooks."
        )
    
    asyncio.run(kopf.run(
        standalone=True,
        clusterwide=True,  # Watch all namespaces
        settings=settings,
        # Webhook server is automatically started when @kopf.on.validate handlers are present
        # Configure via environment variables:
        # - KOPF_WEBHOOKS_PORT (default: 9443)
        # - KOPF_WEBHOOKS_HOST (default: 0.0.0.0)
        # - KOPF_WEBHOOKS_CA_FILE
        # - KOPF_WEBHOOKS_CERT_FILE
        # - KOPF_WEBHOOKS_KEY_FILE
    ))


if __name__ == '__main__':
    main()

