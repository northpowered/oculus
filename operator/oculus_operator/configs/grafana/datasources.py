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
    ) -> "GrafanaDatasourcesConfig":
        """Create datasources config for a namespace."""
        # Mimir (Prometheus-compatible)
        mimir_ds = GrafanaDatasourceConfig(
            name="Mimir",
            type="prometheus",
            access="proxy",
            url=f"http://mimir-query-frontend.{namespace}.svc.cluster.local:8080",
            isDefault=True,
            jsonData=GrafanaJsonDataConfig(
                httpMethod="POST",
                exemplarTraceIdDestinations=[
                    GrafanaExemplarDestination(
                        name="traceID",
                        datasourceUid="tempo",
                        tags=[],
                    )
                ],
            ),
        )

        # Loki
        loki_ds = GrafanaDatasourceConfig(
            name="Loki",
            type="loki",
            access="proxy",
            url=f"http://loki-query-frontend.{namespace}.svc.cluster.local:3100",
            jsonData=GrafanaJsonDataConfig(maxLines=1000),
        )

        # Tempo
        tempo_ds = GrafanaDatasourceConfig(
            name="Tempo",
            type="tempo",
            access="proxy",
            url=f"http://tempo-querier.{namespace}.svc.cluster.local:3200",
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

        # Add tenant header if multitenancy enabled
        if multitenancy_enabled:
            for ds in [mimir_ds, loki_ds, tempo_ds]:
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

