"""Traefik configuration models for Gateway component."""

from oculus_operator.configs.traefik.static import (
    TraefikEntryPointConfig,
    TraefikProvidersConfig,
    TraefikLogConfig,
    TraefikMetricsConfig,
    TraefikTLSOptionsEntry,
    TraefikTLSConfig,
    TraefikStaticConfig,
)
from oculus_operator.configs.traefik.dynamic import (
    TraefikRouterConfig,
    TraefikServiceConfig,
    TraefikServerConfig,
    TraefikLoadBalancerConfig,
    TraefikMiddlewareConfig,
    TraefikHeadersMiddlewareConfig,
    TraefikHTTPConfig,
    TraefikDynamicConfig,
)

__all__ = [
    # Static
    "TraefikEntryPointConfig",
    "TraefikProvidersConfig",
    "TraefikLogConfig",
    "TraefikMetricsConfig",
    "TraefikTLSOptionsEntry",
    "TraefikTLSConfig",
    "TraefikStaticConfig",
    # Dynamic
    "TraefikRouterConfig",
    "TraefikServiceConfig",
    "TraefikServerConfig",
    "TraefikLoadBalancerConfig",
    "TraefikMiddlewareConfig",
    "TraefikHeadersMiddlewareConfig",
    "TraefikHTTPConfig",
    "TraefikDynamicConfig",
]

