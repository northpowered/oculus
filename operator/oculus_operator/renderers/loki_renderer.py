"""Loki configuration renderer."""

from typing import Literal
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.configs.loki import (
    LokiDistributorFullConfig,
    LokiIngesterFullConfig,
    LokiQuerierFullConfig,
    LokiQueryFrontendFullConfig,
    LokiCompactorFullConfig,
)


LokiComponent = Literal[
    "distributor",
    "ingester",
    "querier",
    "query-frontend",
    "compactor",
]


class LokiRenderer(ConfigRenderer):
    """Renderer for Loki component configurations."""

    def render(self, component: LokiComponent) -> str:
        """Render configuration for a Loki microservice."""
        match component:
            case "distributor":
                return self._render_distributor()
            case "ingester":
                return self._render_ingester()
            case "querier":
                return self._render_querier()
            case "query-frontend":
                return self._render_query_frontend()
            case "compactor":
                return self._render_compactor()
            case _:
                raise ValueError(f"Unknown Loki component: {component}")

    def _render_distributor(self) -> str:
        config = LokiDistributorFullConfig.from_oculus_spec(
            namespace=self.namespace,
            auth_enabled=self.get_auth_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("loki", "loki-data"),
            s3_region=self.get_s3_region(),
            replicas=self.get_component_replicas("loki"),
            s3_force_path_style=self.get_s3_force_path_style(),
        )
        return config.to_yaml()

    def _render_ingester(self) -> str:
        config = LokiIngesterFullConfig.from_oculus_spec(
            namespace=self.namespace,
            auth_enabled=self.get_auth_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("loki", "loki-data"),
            s3_region=self.get_s3_region(),
            replicas=self.get_component_replicas("loki"),
            s3_force_path_style=self.get_s3_force_path_style(),
        )
        return config.to_yaml()

    def _render_querier(self) -> str:
        config = LokiQuerierFullConfig.from_oculus_spec(
            namespace=self.namespace,
            auth_enabled=self.get_auth_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("loki", "loki-data"),
            s3_region=self.get_s3_region(),
            replicas=self.get_component_replicas("loki"),
            s3_force_path_style=self.get_s3_force_path_style(),
        )
        return config.to_yaml()

    def _render_query_frontend(self) -> str:
        config = LokiQueryFrontendFullConfig.from_oculus_spec(
            namespace=self.namespace,
            auth_enabled=self.get_auth_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("loki", "loki-data"),
            s3_region=self.get_s3_region(),
            replicas=self.get_component_replicas("loki"),
            s3_force_path_style=self.get_s3_force_path_style(),
        )
        return config.to_yaml()

    def _render_compactor(self) -> str:
        config = LokiCompactorFullConfig.from_oculus_spec(
            namespace=self.namespace,
            auth_enabled=self.get_auth_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("loki", "loki-data"),
            s3_region=self.get_s3_region(),
            replicas=self.get_component_replicas("loki"),
            s3_force_path_style=self.get_s3_force_path_style(),
        )
        return config.to_yaml()

