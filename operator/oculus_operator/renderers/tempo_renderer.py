"""Tempo configuration renderer."""

from typing import Literal
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.configs.tempo import (
    TempoDistributorFullConfig,
    TempoIngesterFullConfig,
    TempoQuerierFullConfig,
    TempoCompactorFullConfig,
    TempoMetricsGeneratorFullConfig,
)


TempoComponent = Literal[
    "distributor",
    "ingester",
    "querier",
    "compactor",
    "metrics-generator",
]


class TempoRenderer(ConfigRenderer):
    """Renderer for Tempo component configurations."""

    def render(self, component: TempoComponent) -> str:
        """Render configuration for a Tempo microservice."""
        match component:
            case "distributor":
                return self._render_distributor()
            case "ingester":
                return self._render_ingester()
            case "querier":
                return self._render_querier()
            case "compactor":
                return self._render_compactor()
            case "metrics-generator":
                return self._render_metrics_generator()
            case _:
                raise ValueError(f"Unknown Tempo component: {component}")

    def _render_distributor(self) -> str:
        config = TempoDistributorFullConfig.from_oculus_spec(
            namespace=self.namespace,
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("tempo", "tempo-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()

    def _render_ingester(self) -> str:
        config = TempoIngesterFullConfig.from_oculus_spec(
            namespace=self.namespace,
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("tempo", "tempo-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()

    def _render_querier(self) -> str:
        config = TempoQuerierFullConfig.from_oculus_spec(
            namespace=self.namespace,
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("tempo", "tempo-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()

    def _render_compactor(self) -> str:
        config = TempoCompactorFullConfig.from_oculus_spec(
            namespace=self.namespace,
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("tempo", "tempo-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()

    def _render_metrics_generator(self) -> str:
        config = TempoMetricsGeneratorFullConfig.from_oculus_spec(
            namespace=self.namespace,
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("tempo", "tempo-data"),
            s3_region=self.get_s3_region(),
        )
        return config.to_yaml()

