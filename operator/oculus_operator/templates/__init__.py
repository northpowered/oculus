"""
Configuration templates for Oculus components.

This module provides templates for generating component configuration files
with dynamic parameter substitution.
"""

from oculus_operator.templates.base import ConfigTemplate
from oculus_operator.templates.mimir_config import (
    MimirDistributorConfig,
    MimirIngesterConfig,
    MimirQuerierConfig,
    MimirQueryFrontendConfig,
    MimirStoreGatewayConfig,
    MimirCompactorConfig,
)
from oculus_operator.templates.loki_config import (
    LokiDistributorConfig,
    LokiIngesterConfig,
    LokiQuerierConfig,
    LokiQueryFrontendConfig,
    LokiCompactorConfig,
)
from oculus_operator.templates.tempo_config import (
    TempoDistributorConfig,
    TempoIngesterConfig,
    TempoQuerierConfig,
    TempoCompactorConfig,
)
from oculus_operator.templates.grafana_config import GrafanaConfig, GrafanaDatasourcesConfig
from oculus_operator.templates.consul_config import ConsulConfig
from oculus_operator.templates.gateway_config import (
    TraefikStaticConfigTemplate,
    TraefikDynamicConfigTemplate,
)

__all__ = [
    "ConfigTemplate",
    # Mimir templates
    "MimirDistributorConfig",
    "MimirIngesterConfig",
    "MimirQuerierConfig",
    "MimirQueryFrontendConfig",
    "MimirStoreGatewayConfig",
    "MimirCompactorConfig",
    # Loki templates
    "LokiDistributorConfig",
    "LokiIngesterConfig",
    "LokiQuerierConfig",
    "LokiQueryFrontendConfig",
    "LokiCompactorConfig",
    # Tempo templates
    "TempoDistributorConfig",
    "TempoIngesterConfig",
    "TempoQuerierConfig",
    "TempoCompactorConfig",
    # Grafana templates
    "GrafanaConfig",
    "GrafanaDatasourcesConfig",
    # Consul template
    "ConsulConfig",
    # Gateway templates
    "TraefikStaticConfigTemplate",
    "TraefikDynamicConfigTemplate",
]

