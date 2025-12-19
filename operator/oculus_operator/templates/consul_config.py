"""
Configuration template for Consul.
"""

import json
import logging
from oculus_operator.templates.base import ConfigTemplate
from oculus_operator.models import OculusSpec

logger = logging.getLogger(__name__)


class ConsulConfig(ConfigTemplate):
    """Consul configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Consul configuration as JSON."""
        # Get replication factor from minio config or default to 3
        # Consul typically runs with the same replication factor as MinIO
        replication_factor = 3
        if spec.minio and hasattr(spec.minio, "replicas"):
            replication_factor = spec.minio.replicas

        # Build retry_join list - use headless service for StatefulSet DNS
        retry_join = [
            f"consul-{i}.consul-headless.{namespace}.svc.cluster.local"
            for i in range(replication_factor)
        ]

        config = {
            "datacenter": "oculus",
            "data_dir": "/consul/data",
            "log_level": "INFO",
            "server": True,
            "client_addr": "0.0.0.0",
            "bind_addr": "0.0.0.0",
            "bootstrap_expect": replication_factor,
            "retry_join": retry_join,
            "ui_config": {
                "enabled": True
            },
            "connect": {
                "enabled": True
            },
            "ports": {
                "grpc": 8502,
                "http": 8500,
                "dns": 8600,
                "server": 8300,
                "serf_lan": 8301,
                "serf_wan": 8302
            },
            "acl": {
                "enabled": False,
                "default_policy": "allow",
                "enable_token_persistence": False
            },
            "telemetry": {
                "prometheus_retention_time": "60s",
                "disable_hostname": True
            },
            # Prevent "rejoin age too old" errors - allow rejoining after extended downtime
            "leave_on_terminate": False,
            "skip_leave_on_interrupt": True,
            "rejoin_after_leave": True
        }

        # Format JSON with proper indentation
        json_str = json.dumps(config, indent=2)
        # Substitute namespace in retry_join values (already done, but ensure)
        return self.substitute_namespace(json_str, namespace)

