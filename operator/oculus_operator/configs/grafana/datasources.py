"""Grafana datasource provisioning configuration."""

from typing import Optional, Literal
from pydantic import Field
import yaml
from oculus_operator.configs.base import BaseConfig


class GrafanaTracesToLogsConfig(BaseConfig):
    """Traces to logs correlation configuration."""

    datasourceUid: str = Field(...)
    tags: list[str] = Field(default_factory=list)
    mappedTags: list[dict[str, str]] = Field(default_factory=list)
    mapTagNamesEnabled: bool = Field(default=False)
    spanStartTimeShift: str = Field(default="1h")
    spanEndTimeShift: str = Field(default="1h")
    filterByTraceID: bool = Field(default=False)
    filterBySpanID: bool = Field(default=False)


class GrafanaTracesToMetricsConfig(BaseConfig):
    """Traces to metrics correlation configuration."""

    datasourceUid: str = Field(...)
    tags: list[dict[str, str]] = Field(default_factory=list)
    queries: list[dict[str, str]] = Field(default_factory=list)


class GrafanaExemplarDestination(BaseConfig):
    """Exemplar trace ID destination."""

    name: str = Field(...)
    datasourceUid: str = Field(...)
    tags: list[str] = Field(default_factory=list)


class GrafanaJsonDataConfig(BaseConfig):
    """Datasource jsonData configuration."""

    httpMethod: Optional[Literal["GET", "POST"]] = Field(default=None)
    maxLines: Optional[int] = Field(default=None)
    prometheusType: Optional[str] = Field(default=None, description="Prometheus implementation type (e.g., 'mimir', 'prometheus', 'thanos')")
    exemplarTraceIdDestinations: Optional[list[GrafanaExemplarDestination]] = Field(
        default=None
    )
    tracesToLogsV2: Optional[GrafanaTracesToLogsConfig] = Field(default=None)
    tracesToMetrics: Optional[GrafanaTracesToMetricsConfig] = Field(default=None)
    nodeGraph: Optional[dict[str, bool]] = Field(default=None)
    search: Optional[dict[str, bool]] = Field(default=None)
    serviceMap: Optional[dict[str, str]] = Field(default=None)
    spanBar: Optional[dict[str, str]] = Field(default=None)
    httpHeaderName1: Optional[str] = Field(default=None)


class GrafanaSecureJsonDataConfig(BaseConfig):
    """Datasource secureJsonData configuration."""

    httpHeaderValue1: Optional[str] = Field(default=None)


class GrafanaDatasourceConfig(BaseConfig):
    """Single datasource configuration."""

    name: str = Field(...)
    type: Literal["prometheus", "loki", "tempo", "jaeger", "zipkin"] = Field(...)
    access: Literal["proxy", "direct"] = Field(default="proxy")
    url: str = Field(...)
    uid: Optional[str] = Field(default=None)
    isDefault: bool = Field(default=False)
    jsonData: Optional[GrafanaJsonDataConfig] = Field(default=None)
    secureJsonData: Optional[GrafanaSecureJsonDataConfig] = Field(default=None)


class GrafanaDatasourcesConfig(BaseConfig):
    """Datasources provisioning configuration."""

    apiVersion: int = Field(default=1)
    datasources: list[GrafanaDatasourceConfig] = Field(default_factory=list)

    def to_yaml(self) -> str:
        """Override to preserve field ordering."""
        data = self.model_dump(exclude_none=True, by_alias=True)
        return yaml.dump(data, default_flow_style=False, sort_keys=False, allow_unicode=True)

    @classmethod
    def for_namespace(
        cls,
        namespace: str,
        multitenancy_enabled: bool = True,
        default_tenant: str = "default",
        use_gateway: bool = True,
        gateway_port: int = 80,
        use_unified_routes: bool = False,
    ) -> "GrafanaDatasourcesConfig":
        """Create datasources config for a namespace.
        
        Args:
            namespace: Kubernetes namespace
            multitenancy_enabled: Enable multi-tenancy headers
            default_tenant: Default tenant ID
            use_gateway: Use gateway for datasources (recommended)
            gateway_port: Gateway service port (default: 80)
            use_unified_routes: Use unified API routes (/api/v1/metrics/*, etc.)
                NOTE: Currently limited by Grafana's hardcoded paths.
                Set to True for future compatibility or custom proxy setups.
        
        Returns:
            GrafanaDatasourcesConfig with all datasources configured
        """
        # Determine base URLs based on whether to use gateway
        if use_gateway:
            # Use gateway with native or unified API paths
            gateway_base = f"http://oculus-gateway.{namespace}.svc.cluster.local:{gateway_port}"
            
            if use_unified_routes:
                # Unified API paths: /api/v1/metrics/*, /api/v1/logs/*, /api/v1/traces/*
                # NOTE: Grafana datasources hardcode their paths:
                # - Prometheus appends: /api/v1/query, /api/v1/query_range, etc.
                # - Loki appends: /loki/api/v1/query, /loki/api/v1/labels, etc.
                # - Tempo appends: /api/search, /api/traces/*, etc.
                #
                # For unified routes to work, we'd need:
                # - Prometheus URL: http://gateway/??? so that http://gateway/???/api/v1/query = http://gateway/api/v1/metrics/query
                # This is impossible without Grafana supporting custom path prefixes.
                #
                # Future solution: When Grafana adds jsonData.pathPrefix support
                # For now: Use native routes (use_unified_routes=False)
                mimir_url = f"{gateway_base}/api/v1/metrics"  # Will result in /api/v1/metrics/api/v1/query ❌
                loki_url = f"{gateway_base}/api/v1/logs"      # Will result in /api/v1/logs/loki/api/v1/query ❌  
                tempo_url = f"{gateway_base}/api/v1/traces"   # Will result in /api/v1/traces/api/search ❌
            else:
                # Native API paths (works with current Grafana)
                # Grafana appends standard paths which match native routes (priority 1)
                mimir_url = gateway_base  # Grafana appends /api/v1/* → gateway routes to Mimir
                loki_url = gateway_base   # Grafana appends /loki/api/v1/* → gateway routes to Loki
                tempo_url = gateway_base  # Grafana appends /api/* → gateway routes to Tempo
        else:
            # Direct connection to services
            mimir_url = f"http://mimir-query-frontend.{namespace}.svc.cluster.local:8080"
            loki_url = f"http://loki-query-frontend.{namespace}.svc.cluster.local:3100"
            tempo_url = f"http://tempo-querier.{namespace}.svc.cluster.local:3200"
        
        # Mimir (Prometheus-compatible)
        # Always set tenant header to "default" for Mimir
        mimir_ds = GrafanaDatasourceConfig(
            name="Mimir",
            type="prometheus",
            access="proxy",
            url=mimir_url,
            isDefault=True,
            jsonData=GrafanaJsonDataConfig(
                httpMethod="POST",
                prometheusType="mimir",
                httpHeaderName1="X-Scope-OrgID",
                exemplarTraceIdDestinations=[
                    GrafanaExemplarDestination(
                        name="traceID",
                        datasourceUid="tempo",
                        tags=[],
                    )
                ],
            ),
            secureJsonData=GrafanaSecureJsonDataConfig(httpHeaderValue1="default"),
        )

        # Loki
        loki_ds = GrafanaDatasourceConfig(
            name="Loki",
            type="loki",
            access="proxy",
            url=loki_url,
            jsonData=GrafanaJsonDataConfig(maxLines=1000),
        )

        # Tempo
        tempo_ds = GrafanaDatasourceConfig(
            name="Tempo",
            type="tempo",
            access="proxy",
            url=tempo_url,
            uid="tempo",
            jsonData=GrafanaJsonDataConfig(
                httpMethod="GET",
                tracesToLogsV2=GrafanaTracesToLogsConfig(
                    datasourceUid="loki",
                    tags=["job", "instance", "pod", "namespace"],
                    mappedTags=[{"key": "service.name", "value": "service"}],
                ),
                tracesToMetrics=GrafanaTracesToMetricsConfig(
                    datasourceUid="mimir",
                    tags=[
                        {"key": "service.name", "value": "service"},
                        {"key": "job"},
                    ],
                    queries=[
                        {
                            "name": "Sample query",
                            "query": "sum(rate(tempo_spanmetrics_latency_bucket{$$__tags}[5m]))",
                        }
                    ],
                ),
                nodeGraph={"enabled": True},
                search={"hide": False},
                serviceMap={"datasourceUid": "mimir"},
                spanBar={"type": "Tag", "tag": "http.path"},
            ),
        )

        # Add tenant header to Loki and Tempo if multitenancy enabled
        # (Mimir already has tenant header set above)
        if multitenancy_enabled:
            for ds in [loki_ds, tempo_ds]:
                if ds.jsonData is None:
                    ds.jsonData = GrafanaJsonDataConfig()
                ds.jsonData.httpHeaderName1 = "X-Scope-OrgID"
                ds.secureJsonData = GrafanaSecureJsonDataConfig(
                    httpHeaderValue1=f"${{{default_tenant.upper()}_TENANT_ID:-{default_tenant}}}"
                )

        return cls(
            apiVersion=1,
            datasources=[mimir_ds, loki_ds, tempo_ds],
        )

