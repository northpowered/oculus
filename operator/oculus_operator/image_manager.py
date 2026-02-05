"""
Image version management for Oculus components.
"""

from typing import Dict
from oculus_operator.models import OculusSpec


class ImageManager:
    """Manages component image versions."""

    # Default image repositories
    IMAGE_REPOS = {
        "mimir": "grafana/mimir",
        "loki": "grafana/loki",
        "tempo": "grafana/tempo",
        "grafana": "grafana/grafana",
        "grafana-plugins": "ghcr.io/oculus/oculus-grafana-plugins",
        "consul": "hashicorp/consul",  # Moved from deprecated 'consul' image
        "minio": "minio/minio",
        "minio-mc": "minio/mc",
        "gateway": "traefik",
        "alloy": "grafana/alloy",
    }

    # Default versions (fallback if not specified in CRD)
    # NOTE: Major version updates (e.g. Loki 3.x, Mimir 3.x, Tempo 2.9)
    # may require config changes. Current configs tested with these versions.
    DEFAULT_VERSIONS = {
        "mimir": "3.0.0",  # Mimir 3.0.0 - Config reviewed and updated for v3.x
        "loki": "2.9.0",  # Latest 2.x (3.x has breaking config changes)
        "tempo": "2.6.0",  # Updated from 2.3.0 (2.9+ requires config review)
        "grafana": "11.3.0",  # Updated from 10.2.0
        "grafana-plugins": "1.0.0",  # Oculus Grafana plugins container
        "consul": "1.20.1",  # Updated from 1.18.0
        "minio": "RELEASE.2024-11-07T00-52-20Z",  # Updated from 2024-01
        "minio-mc": "RELEASE.2024-10-08T09-37-26Z",  # Updated from 2024-01
        "gateway": "3.2",  # Updated from 3.0 (Traefik)
        "alloy": "1.4.0",  # Grafana Alloy for self-monitoring
    }

    @classmethod
    def get_image(cls, component: str, spec: OculusSpec) -> str:
        """
        Get full image reference for a component.

        Args:
            component: Component name (mimir, loki, tempo, grafana,
                       consul, minio)
            spec: OculusSpec with component configurations

        Returns:
            Full image reference (e.g., "grafana/mimir:2.15.0")
        """
        repo = cls.IMAGE_REPOS.get(component)
        if not repo:
            raise ValueError(f"Unknown component: {component}")

        # Get version from spec or use default
        version = cls.get_version(component, spec)

        return f"{repo}:{version}"

    @classmethod
    def get_version(cls, component: str, spec: OculusSpec) -> str:
        """
        Get version for a component from spec or default.

        Args:
            component: Component name
            spec: OculusSpec with component configurations

        Returns:
            Version string
        """
        component_config = cls._get_component_config(component, spec)

        if component_config and component_config.version:
            return component_config.version

        return cls.DEFAULT_VERSIONS.get(component, "latest")

    @classmethod
    def _get_component_config(cls, component: str, spec: OculusSpec):
        """Get component config from spec."""
        if component == "mimir":
            return spec.mimir
        elif component == "loki":
            return spec.loki
        elif component == "tempo":
            return spec.tempo
        elif component == "grafana":
            return spec.grafana
        elif component == "gateway":
            return spec.gateway
        elif component == "consul":
            # Consul doesn't have a direct config in the CRD
            # Use default version
            return None
        elif component == "minio" or component == "minio-mc":
            return spec.minio
        elif component == "alloy":
            return spec.self_monitoring
        return None

    @classmethod
    def get_all_images(cls, spec: OculusSpec) -> Dict[str, str]:
        """
        Get all component images from spec.

        Returns:
            Dictionary mapping component names to image references
        """
        images = {}

        if spec.mimir.enabled:
            images["mimir"] = cls.get_image("mimir", spec)

        if spec.loki.enabled:
            images["loki"] = cls.get_image("loki", spec)

        if spec.tempo.enabled:
            images["tempo"] = cls.get_image("tempo", spec)

        if spec.grafana.enabled:
            images["grafana"] = cls.get_image("grafana", spec)
            # Include plugin images if configured
            if spec.grafana.plugins:
                for plugin in spec.grafana.plugins:
                    images[f"grafana-plugin-{plugin.name}"] = plugin.image

        # Consul is always enabled if any component uses it
        if spec.mimir.enabled or spec.loki.enabled or spec.tempo.enabled:
            images["consul"] = cls.get_image("consul", spec)

        if spec.minio and spec.minio.enabled:
            images["minio"] = cls.get_image("minio", spec)
            images["minio-mc"] = cls.get_image("minio-mc", spec)

        if spec.gateway and spec.gateway.enabled:
            images["gateway"] = cls.get_image("gateway", spec)

        if spec.self_monitoring and spec.self_monitoring.enabled:
            images["alloy"] = cls.get_image("alloy", spec)

        return images
