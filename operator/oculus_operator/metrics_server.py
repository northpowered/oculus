"""
HTTP server for Prometheus metrics endpoint.
"""

import logging
import threading
from typing import Optional
from http.server import HTTPServer, BaseHTTPRequestHandler
from prometheus_client import CONTENT_TYPE_LATEST

from oculus_operator.metrics import get_metrics

logger = logging.getLogger(__name__)


class MetricsHandler(BaseHTTPRequestHandler):
    """HTTP request handler for metrics endpoint."""

    def do_GET(self):
        """Handle GET requests."""
        if self.path == '/metrics':
            self.send_response(200)
            self.send_header('Content-Type', CONTENT_TYPE_LATEST)
            self.end_headers()
            self.wfile.write(get_metrics())
        elif self.path == '/healthz':
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            self.wfile.write(b'OK')
        elif self.path == '/readyz':
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            self.wfile.write(b'OK')
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        """Override to use our logger."""
        logger.debug(f"{self.address_string()} - {format % args}")


class MetricsServer:
    """Prometheus metrics HTTP server."""

    def __init__(self, port: int = 9090):
        """
        Initialize metrics server.

        Args:
            port: Port to listen on (default: 9090)
        """
        self.port = port
        self.server: Optional[HTTPServer] = None
        self.thread: Optional[threading.Thread] = None

    def start(self):
        """Start the metrics server in a background thread."""
        if self.server is not None:
            logger.warning("Metrics server already running")
            return

        try:
            self.server = HTTPServer(('0.0.0.0', self.port), MetricsHandler)
            self.thread = threading.Thread(target=self._run_server, daemon=True)
            self.thread.start()
            logger.info(f"Metrics server started on port {self.port}")
        except Exception as e:
            logger.error(f"Failed to start metrics server: {e}")
            raise

    def _run_server(self):
        """Run the HTTP server."""
        if self.server:
            self.server.serve_forever()

    def stop(self):
        """Stop the metrics server."""
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None
            logger.info("Metrics server stopped")

