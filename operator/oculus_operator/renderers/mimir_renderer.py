"""Mimir configuration renderer."""

from typing import Literal
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.configs.mimir import (
    MimirDistributorFullConfig,
    MimirIngesterFullConfig,
    MimirQuerierFullConfig,
    MimirQueryFrontendFullConfig,
    MimirQuerySchedulerFullConfig,
    MimirStoreGatewayFullConfig,
    MimirCompactorFullConfig,
)


MimirComponent = Literal[
    "distributor",
    "ingester",
    "querier",
    "query-frontend",
    "query-scheduler",
    "store-gateway",
    "compactor",
]


class MimirRenderer(ConfigRenderer):
    """Renderer for Mimir component configurations."""

    def render(self, component: MimirComponent) -> str:
        """
        Render configuration for a Mimir microservice.

        Args:
            component: Mimir microservice name

        Returns:
            Mimir configuration YAML
        """
        match component:
            case "distributor":
                return self._render_distributor()
            case "ingester":
                return self._render_ingester()
            case "querier":
                return self._render_querier()
            case "query-frontend":
                return self._render_query_frontend()
            case "query-scheduler":
                return self._render_query_scheduler()
            case "store-gateway":
                return self._render_store_gateway()
            case "compactor":
                return self._render_compactor()
            case _:
                raise ValueError(f"Unknown Mimir component: {component}")

    def _render_distributor(self) -> str:
        """Render distributor configuration."""
        config = MimirDistributorFullConfig.from_oculus_spec(
            namespace=self.namespace,
            multitenancy_enabled=self.get_multitenancy_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("mimir", "mimir-data"),
            s3_region=self.get_s3_region(),
            replicas=self.get_component_replicas("mimir"),
        )
        return config.to_yaml()

    def _render_ingester(self) -> str:
        """Render ingester configuration."""
        config = MimirIngesterFullConfig.from_oculus_spec(
            namespace=self.namespace,
            multitenancy_enabled=self.get_multitenancy_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("mimir", "mimir-data"),
            s3_region=self.get_s3_region(),
            replicas=self.get_component_replicas("mimir"),
        )
        return config.to_yaml()

    def _render_querier(self) -> str:
        """Render querier configuration."""
        config = MimirQuerierFullConfig.from_oculus_spec(
            namespace=self.namespace,
            multitenancy_enabled=self.get_multitenancy_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("mimir", "mimir-data"),
            s3_region=self.get_s3_region(),
            replicas=self.get_component_replicas("mimir"),
        )
        return config.to_yaml()

    def _render_query_frontend(self) -> str:
        """Render query-frontend configuration."""
        config = MimirQueryFrontendFullConfig.from_oculus_spec(
            namespace=self.namespace,
            multitenancy_enabled=self.get_multitenancy_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("mimir", "mimir-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()

    def _render_query_scheduler(self) -> str:
        """Render query-scheduler configuration."""
        config = MimirQuerySchedulerFullConfig.from_oculus_spec(
            namespace=self.namespace,
            multitenancy_enabled=self.get_multitenancy_enabled(),
        )
        return config.to_yaml()

    def _render_store_gateway(self) -> str:
        """Render store-gateway configuration."""
        config = MimirStoreGatewayFullConfig.from_oculus_spec(
            namespace=self.namespace,
            multitenancy_enabled=self.get_multitenancy_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("mimir", "mimir-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()

    def _render_compactor(self) -> str:
        """Render compactor configuration."""
        config = MimirCompactorFullConfig.from_oculus_spec(
            namespace=self.namespace,
            multitenancy_enabled=self.get_multitenancy_enabled(),
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("mimir", "mimir-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()

