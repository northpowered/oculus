"""Traefik dynamic configuration models."""

from typing import Optional, Dict, List
from pydantic import Field, field_validator
from oculus_operator.configs.base import BaseConfig
from oculus_operator.constants.ports import MIMIR_PORTS, LOKI_PORTS, TEMPO_PORTS


class TraefikServerConfig(BaseConfig):
    """Backend server configuration."""

    url: str = Field(...)

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        """Validate server URL format."""
        if not v.startswith(("http://", "https://")):
            raise ValueError(
                "Server URL must start with http:// or https://"
            )
        return v


class TraefikHealthCheckConfig(BaseConfig):
    """Health check configuration for load balancer."""

    path: str = Field(default="/ready")
    interval: str = Field(default="10s")
    timeout: str = Field(default="3s")


class TraefikLoadBalancerConfig(BaseConfig):
    """Load balancer configuration."""

    servers: List[TraefikServerConfig] = Field(default_factory=list)
    healthCheck: Optional[TraefikHealthCheckConfig] = Field(default=None)
    passHostHeader: bool = Field(default=True)


class TraefikServiceConfig(BaseConfig):
    """Service configuration."""

    loadBalancer: TraefikLoadBalancerConfig


class TraefikRouterConfig(BaseConfig):
    """Router configuration."""

    rule: str = Field(...)
    service: str = Field(...)
    entryPoints: List[str] = Field(default_factory=list)
    middlewares: Optional[List[str]] = Field(default=None)
    priority: Optional[int] = Field(default=None)
    tls: Optional[Dict] = Field(default=None)

    @field_validator("rule")
    @classmethod
    def validate_rule(cls, v: str) -> str:
        """Validate Traefik rule syntax."""
        valid_matchers = [
            "PathPrefix", "Path", "Host", "HostRegexp",
            "Headers", "HeadersRegexp", "Query", "Method",
        ]
        # Check that at least one valid matcher is used
        if not any(matcher in v for matcher in valid_matchers):
            raise ValueError(
                f"Rule must contain at least one valid matcher: "
                f"{valid_matchers}"
            )
        return v


# Middleware configurations

class TraefikHeadersMiddlewareConfig(BaseConfig):
    """Headers middleware configuration."""

    customRequestHeaders: Optional[Dict[str, str]] = Field(default=None)
    customResponseHeaders: Optional[Dict[str, str]] = Field(default=None)
    accessControlAllowMethods: Optional[List[str]] = Field(default=None)
    accessControlAllowOriginList: Optional[List[str]] = Field(default=None)
    accessControlAllowHeaders: Optional[List[str]] = Field(default=None)
    accessControlMaxAge: Optional[int] = Field(default=None)


class TraefikStripPrefixMiddlewareConfig(BaseConfig):
    """Strip prefix middleware configuration."""

    prefixes: List[str] = Field(default_factory=list)


class TraefikCompressMiddlewareConfig(BaseConfig):
    """Compress middleware configuration (empty object enables it)."""

    pass  # Empty config - presence enables compression


class TraefikRateLimitMiddlewareConfig(BaseConfig):
    """Rate limit middleware configuration."""

    average: int = Field(..., ge=1)
    burst: int = Field(..., ge=1)
    period: str = Field(default="1s")


class TraefikReplacePathRegexMiddlewareConfig(BaseConfig):
    """Replace path regex middleware configuration."""

    regex: str = Field(...)
    replacement: str = Field(...)


class TraefikMiddlewareConfig(BaseConfig):
    """Generic middleware configuration."""

    headers: Optional[TraefikHeadersMiddlewareConfig] = Field(default=None)
    stripPrefix: Optional[TraefikStripPrefixMiddlewareConfig] = Field(
        default=None
    )
    compress: Optional[TraefikCompressMiddlewareConfig] = Field(default=None)
    rateLimit: Optional[TraefikRateLimitMiddlewareConfig] = Field(
        default=None
    )
    replacePathRegex: Optional[TraefikReplacePathRegexMiddlewareConfig] = Field(
        default=None
    )


class TraefikHTTPConfig(BaseConfig):
    """HTTP configuration section."""

    routers: Dict[str, TraefikRouterConfig] = Field(default_factory=dict)
    services: Dict[str, TraefikServiceConfig] = Field(default_factory=dict)
    middlewares: Dict[str, TraefikMiddlewareConfig] = Field(
        default_factory=dict
    )


class TraefikDynamicConfig(BaseConfig):
    """Complete Traefik dynamic configuration."""

    http: TraefikHTTPConfig = Field(default_factory=TraefikHTTPConfig)

    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        mimir_enabled: bool = True,
        loki_enabled: bool = True,
        tempo_enabled: bool = True,
        default_tenant: str = "default",
        enable_compression: bool = True,
        rate_limit_enabled: bool = False,
        rate_limit_average: Optional[int] = None,
        rate_limit_burst: Optional[int] = None,
        health_check_enabled: bool = True,
        health_check_path: str = "/ready",
        health_check_interval: str = "10s",
        health_check_timeout: str = "3s",
    ) -> "TraefikDynamicConfig":
        """Create dynamic config from OculusSpec parameters."""
        routers = {}
        services = {}
        middlewares = {}

        # Build health check config
        health_check = None
        if health_check_enabled:
            health_check = TraefikHealthCheckConfig(
                path=health_check_path,
                interval=health_check_interval,
                timeout=health_check_timeout,
            )

        # Base middleware list
        base_middlewares = ["tenant-header"]
        if enable_compression:
            base_middlewares.append("compression")

        # =============================================================
        # Mimir routes and services - /api/v1/metrics/*
        # =============================================================
        if mimir_enabled:
            # Write: /api/v1/metrics/push -> /api/v1/push
            routers["metrics-write"] = TraefikRouterConfig(
                rule="PathPrefix(`/api/v1/metrics/push`)",
                service="mimir-distributor",
                entryPoints=["web", "websecure"],
                middlewares=base_middlewares + ["rewrite-metrics-push"],
            )
            # Query: /api/v1/metrics/* -> /prometheus/api/v1/*
            # Includes all Prometheus-compatible query endpoints for Grafana datasource:
            # - query (instant queries)
            # - query_range (range queries)
            # - query_exemplars (exemplar queries)
            # - series (get series by label matchers)
            # - active_series (get active series)
            # - labels (get label names)
            # - label/{name}/values (get label values)
            # - metadata (get metric metadata)
            # - read (remote read)
            # - cardinality/label_names (label names cardinality)
            # - cardinality/label_values (label values cardinality)
            routers["metrics-query"] = TraefikRouterConfig(
                rule=("PathPrefix(`/api/v1/metrics/query`) || "
                      "PathPrefix(`/api/v1/metrics/query_range`) || "
                      "PathPrefix(`/api/v1/metrics/query_exemplars`) || "
                      "PathPrefix(`/api/v1/metrics/series`) || "
                      "PathPrefix(`/api/v1/metrics/active_series`) || "
                      "PathPrefix(`/api/v1/metrics/labels`) || "
                      "PathPrefix(`/api/v1/metrics/label/`) || "
                      "PathPrefix(`/api/v1/metrics/metadata`) || "
                      "PathPrefix(`/api/v1/metrics/read`) || "
                      "PathPrefix(`/api/v1/metrics/cardinality/`)"),
                service="mimir-query-frontend",
                entryPoints=["web", "websecure"],
                middlewares=base_middlewares + ["rewrite-metrics-query"],
            )

            services["mimir-distributor"] = TraefikServiceConfig(
                loadBalancer=TraefikLoadBalancerConfig(
                    servers=[TraefikServerConfig(
                        url=f"http://mimir-distributor.{namespace}"
                            f".svc.cluster.local:{MIMIR_PORTS.http}"
                    )],
                    healthCheck=health_check,
                )
            )
            services["mimir-query-frontend"] = TraefikServiceConfig(
                loadBalancer=TraefikLoadBalancerConfig(
                    servers=[TraefikServerConfig(
                        url=f"http://mimir-query-frontend.{namespace}"
                            f".svc.cluster.local:{MIMIR_PORTS.http}"
                    )],
                    healthCheck=health_check,
                )
            )

        # =============================================================
        # Loki routes and services - /api/v1/logs/*
        # =============================================================
        if loki_enabled:
            # Write: /api/v1/logs/push -> /loki/api/v1/push
            routers["logs-write"] = TraefikRouterConfig(
                rule="PathPrefix(`/api/v1/logs/push`)",
                service="loki-distributor",
                entryPoints=["web", "websecure"],
                middlewares=base_middlewares + ["rewrite-logs-push"],
            )
            # Query: /api/v1/logs/* -> /loki/api/v1/*
            routers["logs-query"] = TraefikRouterConfig(
                rule=("PathPrefix(`/api/v1/logs/query`) || "
                      "PathPrefix(`/api/v1/logs/labels`) || "
                      "PathPrefix(`/api/v1/logs/label/`) || "
                      "PathPrefix(`/api/v1/logs/tail`)"),
                service="loki-query-frontend",
                entryPoints=["web", "websecure"],
                middlewares=base_middlewares + ["rewrite-logs-query"],
            )

            services["loki-distributor"] = TraefikServiceConfig(
                loadBalancer=TraefikLoadBalancerConfig(
                    servers=[TraefikServerConfig(
                        url=f"http://loki-distributor.{namespace}"
                            f".svc.cluster.local:{LOKI_PORTS.http}"
                    )],
                    healthCheck=health_check,
                )
            )
            services["loki-query-frontend"] = TraefikServiceConfig(
                loadBalancer=TraefikLoadBalancerConfig(
                    servers=[TraefikServerConfig(
                        url=f"http://loki-query-frontend.{namespace}"
                            f".svc.cluster.local:{LOKI_PORTS.http}"
                    )],
                    healthCheck=health_check,
                )
            )

        # =============================================================
        # Tempo routes and services - /api/v1/traces/*
        # =============================================================
        if tempo_enabled:
            # Write: /api/v1/traces/push -> /v1/traces (OTLP)
            routers["traces-write"] = TraefikRouterConfig(
                rule="PathPrefix(`/api/v1/traces/push`)",
                service="tempo-distributor",
                entryPoints=["web", "websecure"],
                middlewares=base_middlewares + ["rewrite-traces-push"],
            )
            # Query: /api/v1/traces/* -> /api/*
            routers["traces-query"] = TraefikRouterConfig(
                rule=("PathPrefix(`/api/v1/traces/query`) || "
                      "PathPrefix(`/api/v1/traces/search`)"),
                service="tempo-querier",
                entryPoints=["web", "websecure"],
                middlewares=base_middlewares + ["rewrite-traces-query"],
            )

            services["tempo-distributor"] = TraefikServiceConfig(
                loadBalancer=TraefikLoadBalancerConfig(
                    servers=[TraefikServerConfig(
                        url=f"http://tempo-distributor.{namespace}"
                            f".svc.cluster.local:{TEMPO_PORTS.http}"
                    )],
                    healthCheck=health_check,
                )
            )
            services["tempo-querier"] = TraefikServiceConfig(
                loadBalancer=TraefikLoadBalancerConfig(
                    servers=[TraefikServerConfig(
                        url=f"http://tempo-querier.{namespace}"
                            f".svc.cluster.local:{TEMPO_PORTS.http}"
                    )],
                    healthCheck=health_check,
                )
            )

        # Build middlewares
        middlewares["tenant-header"] = TraefikMiddlewareConfig(
            headers=TraefikHeadersMiddlewareConfig(
                customRequestHeaders={"X-Scope-OrgID": default_tenant}
            )
        )

        # =============================================================
        # Metrics (Mimir) path rewriting middlewares
        # =============================================================
        # /api/v1/metrics/push -> /api/v1/push
        middlewares["rewrite-metrics-push"] = TraefikMiddlewareConfig(
            replacePathRegex=TraefikReplacePathRegexMiddlewareConfig(
                regex="^/api/v1/metrics/push",
                replacement="/api/v1/push"
            )
        )
        # /api/v1/metrics/* -> /prometheus/api/v1/*
        middlewares["rewrite-metrics-query"] = TraefikMiddlewareConfig(
            replacePathRegex=TraefikReplacePathRegexMiddlewareConfig(
                regex="^/api/v1/metrics/(.*)",
                replacement="/prometheus/api/v1/$1"
            )
        )

        # =============================================================
        # Logs (Loki) path rewriting middlewares
        # =============================================================
        # /api/v1/logs/push -> /loki/api/v1/push
        middlewares["rewrite-logs-push"] = TraefikMiddlewareConfig(
            replacePathRegex=TraefikReplacePathRegexMiddlewareConfig(
                regex="^/api/v1/logs/push",
                replacement="/loki/api/v1/push"
            )
        )
        # /api/v1/logs/* -> /loki/api/v1/*
        middlewares["rewrite-logs-query"] = TraefikMiddlewareConfig(
            replacePathRegex=TraefikReplacePathRegexMiddlewareConfig(
                regex="^/api/v1/logs/(.*)",
                replacement="/loki/api/v1/$1"
            )
        )

        # =============================================================
        # Traces (Tempo) path rewriting middlewares
        # =============================================================
        # /api/v1/traces/push -> /v1/traces
        middlewares["rewrite-traces-push"] = TraefikMiddlewareConfig(
            replacePathRegex=TraefikReplacePathRegexMiddlewareConfig(
                regex="^/api/v1/traces/push",
                replacement="/v1/traces"
            )
        )
        # /api/v1/traces/* -> /api/*
        middlewares["rewrite-traces-query"] = TraefikMiddlewareConfig(
            replacePathRegex=TraefikReplacePathRegexMiddlewareConfig(
                regex="^/api/v1/traces/(.*)",
                replacement="/api/$1"
            )
        )

        # Legacy: Strip prefix for Prometheus (deprecated)
        middlewares["strip-prefix-prometheus"] = TraefikMiddlewareConfig(
            stripPrefix=TraefikStripPrefixMiddlewareConfig(
                prefixes=["/prometheus"]
            )
        )

        if enable_compression:
            middlewares["compression"] = TraefikMiddlewareConfig(
                compress=TraefikCompressMiddlewareConfig()
            )

        if rate_limit_enabled and rate_limit_average and rate_limit_burst:
            middlewares["rate-limit"] = TraefikMiddlewareConfig(
                rateLimit=TraefikRateLimitMiddlewareConfig(
                    average=rate_limit_average,
                    burst=rate_limit_burst,
                )
            )

        return cls(
            http=TraefikHTTPConfig(
                routers=routers,
                services=services,
                middlewares=middlewares,
            )
        )

