"""Consul configuration renderer."""

from typing import Literal
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.configs.consul import ConsulServerConfig


ConsulComponent = Literal["server"]


class ConsulRenderer(ConfigRenderer):
    """Renderer for Consul configurations."""

    def render(self, component: ConsulComponent) -> str:
        """Render Consul configuration."""
        match component:
            case "server":
                return self._render_server()
            case _:
                raise ValueError(f"Unknown Consul component: {component}")

    def _render_server(self) -> str:
        """Render Consul server configuration."""
        # Get replicas from consul config if specified,
        # otherwise default to 3 (proper quorum for production)
        replicas = 3
        if self.spec.consul and hasattr(self.spec.consul, "replicas"):
            replicas = self.spec.consul.replicas or 3

        # Check if ACL should be enabled (typically disabled for simplicity)
        acl_enabled = False
        if (self.spec.consul and hasattr(self.spec.consul, "acl_enabled")):
            acl_enabled = self.spec.consul.acl_enabled

        config = ConsulServerConfig.from_oculus_spec(
            namespace=self.namespace,
            replicas=replicas,
            datacenter="oculus",
            acl_enabled=acl_enabled,
            enable_telemetry=True,
        )

        return config.to_json()

