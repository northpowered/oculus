"""Alloy configuration renderer for self-monitoring."""

from typing import Literal, Optional
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.configs.alloy import AlloyRiverConfig
from oculus_operator.models import OculusSpec


AlloyComponent = Literal["config"]


class AlloyRenderer(ConfigRenderer):
    """Renderer for Alloy (self-monitoring) configuration.
    
    Generates Grafana Alloy River configuration based on the
    OculusPlatform CRD specification.
    """

    def __init__(self, namespace: str, spec: OculusSpec, cluster_name: Optional[str] = None):
        """Initialize the Alloy renderer.
        
        Args:
            namespace: Kubernetes namespace
            spec: OculusPlatform specification
            cluster_name: Optional cluster name from OculusPlatform CRD metadata.name
        """
        super().__init__(namespace, spec)
        self.cluster_name = cluster_name

    def render(self, component: AlloyComponent = "config") -> str:
        """Render Alloy configuration.
        
        Args:
            component: Component to render (currently only "config" supported)
            
        Returns:
            Alloy River configuration string
            
        Raises:
            ValueError: If unknown component requested
        """
        if component != "config":
            raise ValueError(f"Unknown Alloy component: {component}")

        return self._render_config()

    def _render_config(self) -> str:
        """Render the main Alloy River configuration."""
        self_mon = self.spec.self_monitoring
        
        # If self-monitoring is disabled or not configured, return empty
        if not self_mon or not self_mon.enabled:
            return ""

        # Determine if metrics and logs are enabled
        metrics_enabled = True
        if self_mon.metrics is not None:
            metrics_enabled = self_mon.metrics.enabled

        logs_enabled = True
        if self_mon.logs is not None:
            logs_enabled = self_mon.logs.enabled

        # Generate configuration with cluster_name for label-based discovery
        config = AlloyRiverConfig(
            namespace=self.namespace,
            tenant=self_mon.tenant,
            log_level=self_mon.log_level,
            scrape_interval=self_mon.scrape_interval,
            metrics_enabled=metrics_enabled,
            logs_enabled=logs_enabled,
            cluster_name=self.cluster_name,
        )

        return config.to_river()

