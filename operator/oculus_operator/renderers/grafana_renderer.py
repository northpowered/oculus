"""Grafana configuration renderer."""

from typing import Literal, Optional
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.configs.grafana import (
    GrafanaFullConfig,
    GrafanaDatasourcesConfig,
)


GrafanaComponent = Literal["server", "datasources"]


class GrafanaRenderer(ConfigRenderer):
    """Renderer for Grafana configurations."""

    def render(self, component: GrafanaComponent) -> str:
        """Render Grafana configuration."""
        match component:
            case "server":
                return self._render_server()
            case "datasources":
                return self._render_datasources()
            case _:
                raise ValueError(f"Unknown Grafana component: {component}")

    def _get_domain(self) -> Optional[str]:
        """Get Grafana domain from ingress config."""
        if self.spec.grafana and self.spec.grafana.ingress:
            return self.spec.grafana.ingress.host
        return None

    def _get_subpath(self) -> Optional[str]:
        """Get Grafana subpath from ingress config."""
        if self.spec.grafana and self.spec.grafana.ingress:
            return self.spec.grafana.ingress.path_prefix or None
        return None

    def _render_server(self) -> str:
        """Render grafana.ini configuration."""
        config = GrafanaFullConfig.from_oculus_spec(
            namespace=self.namespace,
            domain=self._get_domain(),
            subpath=self._get_subpath(),
        )
        return config.to_ini()

    def _render_datasources(self) -> str:
        """Render datasources.yaml configuration."""
        config = GrafanaDatasourcesConfig.for_namespace(
            namespace=self.namespace,
            multitenancy_enabled=self.get_multitenancy_enabled(),
            default_tenant=self.get_default_tenant(),
        )
        return config.to_yaml()

