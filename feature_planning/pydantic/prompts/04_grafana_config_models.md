# Prompt 04: Grafana Configuration Pydantic Models

## Objective

Create comprehensive Pydantic models for Grafana configuration, including server settings and datasource provisioning.

## Context

The oculus-operator currently generates Grafana configurations using f-string templates in `oculus_operator/templates/grafana_config.py`. We need to replace this with Pydantic models.

## Reference Documentation

- Grafana Configuration: https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/
- Datasource Provisioning: https://grafana.com/docs/grafana/latest/administration/provisioning/#data-sources

## Prerequisites

- Complete Prompt 01 (base classes required)
- Review current `templates/grafana_config.py` for field mapping

## Files to Create

### 1. `oculus_operator/configs/grafana/__init__.py`

```python
"""Grafana configuration models."""

from oculus_operator.configs.grafana.server import (
    GrafanaPathsConfig,
    GrafanaServerConfig,
    GrafanaDatabaseConfig,
    GrafanaSecurityConfig,
    GrafanaSessionConfig,
    GrafanaAnalyticsConfig,
    GrafanaLogConfig,
    GrafanaUsersConfig,
    GrafanaAuthAnonymousConfig,
    GrafanaFullConfig,
)
from oculus_operator.configs.grafana.datasources import (
    GrafanaDatasourceConfig,
    GrafanaDatasourcesConfig,
    GrafanaJsonDataConfig,
    GrafanaSecureJsonDataConfig,
)

__all__ = [
    "GrafanaPathsConfig",
    "GrafanaServerConfig",
    "GrafanaDatabaseConfig",
    "GrafanaSecurityConfig",
    "GrafanaSessionConfig",
    "GrafanaAnalyticsConfig",
    "GrafanaLogConfig",
    "GrafanaUsersConfig",
    "GrafanaAuthAnonymousConfig",
    "GrafanaFullConfig",
    "GrafanaDatasourceConfig",
    "GrafanaDatasourcesConfig",
    "GrafanaJsonDataConfig",
    "GrafanaSecureJsonDataConfig",
]
```

### 2. `oculus_operator/configs/grafana/server.py`

```python
"""Grafana server configuration models."""

from typing import Optional, Literal
from pydantic import Field
from oculus_operator.configs.base import BaseConfig, LogLevel


class GrafanaPathsConfig(BaseConfig):
    """Grafana paths configuration ([paths] section)."""
    
    data: str = Field(default="/var/lib/grafana/data")
    logs: str = Field(default="/var/log/grafana")
    plugins: str = Field(default="/var/lib/grafana/plugins")
    provisioning: str = Field(default="/etc/grafana/provisioning")


class GrafanaServerConfig(BaseConfig):
    """Grafana server configuration ([server] section)."""
    
    domain: str = Field(...)
    root_url: str = Field(default="%(protocol)s://%(domain)s:%(http_port)s/")
    serve_from_sub_path: bool = Field(default=False)
    http_port: int = Field(default=3000, ge=1, le=65535)
    protocol: Literal["http", "https"] = Field(default="http")


class GrafanaDatabaseConfig(BaseConfig):
    """Grafana database configuration ([database] section)."""
    
    type: Literal["sqlite3", "mysql", "postgres"] = Field(default="sqlite3")
    path: str = Field(default="/var/lib/grafana/data/grafana.db")
    host: Optional[str] = Field(default=None)
    name: Optional[str] = Field(default=None)
    user: Optional[str] = Field(default=None)
    password: Optional[str] = Field(default=None)


class GrafanaSessionConfig(BaseConfig):
    """Grafana session configuration ([session] section)."""
    
    provider: Literal["memory", "file", "redis", "mysql", "postgres"] = Field(default="memory")


class GrafanaAnalyticsConfig(BaseConfig):
    """Grafana analytics configuration ([analytics] section)."""
    
    check_for_updates: bool = Field(default=True)
    reporting_enabled: bool = Field(default=False)


class GrafanaLogConfig(BaseConfig):
    """Grafana log configuration ([log] section)."""
    
    mode: Literal["console", "file", "syslog"] = Field(default="console")
    level: LogLevel = Field(default=LogLevel.INFO)


class GrafanaSecurityConfig(BaseConfig):
    """Grafana security configuration ([security] section)."""
    
    admin_user: str = Field(default="${GF_SECURITY_ADMIN_USER:-admin}")
    admin_password: str = Field(default="${GF_SECURITY_ADMIN_PASSWORD}")
    secret_key: str = Field(default="${GF_SECURITY_SECRET_KEY}")


class GrafanaUsersConfig(BaseConfig):
    """Grafana users configuration ([users] section)."""
    
    allow_sign_up: bool = Field(default=False)
    allow_org_create: bool = Field(default=False)
    auto_assign_org: bool = Field(default=True)
    auto_assign_org_role: Literal["Viewer", "Editor", "Admin"] = Field(default="Viewer")


class GrafanaAuthAnonymousConfig(BaseConfig):
    """Grafana anonymous auth configuration ([auth.anonymous] section)."""
    
    enabled: bool = Field(default=False)
    org_name: Optional[str] = Field(default=None)
    org_role: Optional[Literal["Viewer", "Editor", "Admin"]] = Field(default=None)


class GrafanaFullConfig(BaseConfig):
    """Complete Grafana configuration (grafana.ini format)."""
    
    # Metadata
    namespace: str = Field(..., exclude=True)
    
    paths: GrafanaPathsConfig = Field(default_factory=GrafanaPathsConfig)
    server: GrafanaServerConfig
    database: GrafanaDatabaseConfig = Field(default_factory=GrafanaDatabaseConfig)
    session: GrafanaSessionConfig = Field(default_factory=GrafanaSessionConfig)
    analytics: GrafanaAnalyticsConfig = Field(default_factory=GrafanaAnalyticsConfig)
    log: GrafanaLogConfig = Field(default_factory=GrafanaLogConfig)
    security: GrafanaSecurityConfig = Field(default_factory=GrafanaSecurityConfig)
    users: GrafanaUsersConfig = Field(default_factory=GrafanaUsersConfig)
    auth_anonymous: GrafanaAuthAnonymousConfig = Field(
        default_factory=GrafanaAuthAnonymousConfig,
        alias="auth.anonymous"
    )
    
    def to_ini(self) -> str:
        """Serialize to INI format for grafana.ini."""
        sections = []
        
        sections.append(self._section_to_ini("paths", self.paths))
        sections.append(self._section_to_ini("server", self.server))
        sections.append(self._section_to_ini("database", self.database))
        sections.append(self._section_to_ini("session", self.session))
        sections.append(self._section_to_ini("analytics", self.analytics))
        sections.append(self._section_to_ini("log", self.log))
        sections.append(self._section_to_ini("security", self.security))
        sections.append(self._section_to_ini("users", self.users))
        sections.append(self._section_to_ini("auth.anonymous", self.auth_anonymous))
        
        return "\n".join(sections)
    
    @staticmethod
    def _section_to_ini(section_name: str, config: BaseConfig) -> str:
        """Convert a config section to INI format."""
        lines = [f"[{section_name}]"]
        data = config.model_dump(exclude_none=True)
        for key, value in data.items():
            if isinstance(value, bool):
                value = str(value).lower()
            lines.append(f"{key} = {value}")
        return "\n".join(lines)
    
    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        domain: Optional[str] = None,
        subpath: Optional[str] = None,
    ) -> "GrafanaFullConfig":
        """Create config from OculusSpec parameters."""
        if domain is None:
            domain = f"grafana.{namespace}.local"
        
        root_url = "%(protocol)s://%(domain)s:%(http_port)s/"
        serve_from_sub_path = False
        
        if subpath:
            root_url = f"%(protocol)s://%(domain)s:%(http_port)s{subpath}/"
            serve_from_sub_path = True
        
        return cls(
            namespace=namespace,
            server=GrafanaServerConfig(
                domain=domain,
                root_url=root_url,
                serve_from_sub_path=serve_from_sub_path,
            ),
        )
```

### 3. `oculus_operator/configs/grafana/datasources.py`

```python
"""Grafana datasource provisioning configuration."""

from typing import Optional, List, Dict, Any, Literal
from pydantic import Field
from oculus_operator.configs.base import BaseConfig


class GrafanaTracesToLogsConfig(BaseConfig):
    """Traces to logs correlation configuration."""
    
    datasourceUid: str = Field(...)
    tags: List[str] = Field(default_factory=list)
    mappedTags: List[Dict[str, str]] = Field(default_factory=list)
    mapTagNamesEnabled: bool = Field(default=False)
    spanStartTimeShift: str = Field(default="1h")
    spanEndTimeShift: str = Field(default="1h")
    filterByTraceID: bool = Field(default=False)
    filterBySpanID: bool = Field(default=False)


class GrafanaTracesToMetricsConfig(BaseConfig):
    """Traces to metrics correlation configuration."""
    
    datasourceUid: str = Field(...)
    tags: List[Dict[str, str]] = Field(default_factory=list)
    queries: List[Dict[str, str]] = Field(default_factory=list)


class GrafanaExemplarDestination(BaseConfig):
    """Exemplar trace ID destination."""
    
    name: str = Field(...)
    datasourceUid: str = Field(...)
    tags: List[str] = Field(default_factory=list)


class GrafanaJsonDataConfig(BaseConfig):
    """Datasource jsonData configuration."""
    
    httpMethod: Optional[Literal["GET", "POST"]] = Field(default=None)
    maxLines: Optional[int] = Field(default=None)
    exemplarTraceIdDestinations: Optional[List[GrafanaExemplarDestination]] = Field(default=None)
    tracesToLogs: Optional[GrafanaTracesToLogsConfig] = Field(default=None)
    tracesToMetrics: Optional[GrafanaTracesToMetricsConfig] = Field(default=None)
    nodeGraph: Optional[Dict[str, bool]] = Field(default=None)
    search: Optional[Dict[str, bool]] = Field(default=None)
    serviceMap: Optional[Dict[str, str]] = Field(default=None)
    spanBar: Optional[Dict[str, str]] = Field(default=None)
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
    datasources: List[GrafanaDatasourceConfig] = Field(default_factory=list)
    
    def to_yaml(self) -> str:
        """Override to preserve field ordering."""
        import yaml
        data = self.model_dump(exclude_none=True)
        return yaml.dump(data, default_flow_style=False, sort_keys=False)
    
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
                tracesToLogs=GrafanaTracesToLogsConfig(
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
```

## Unique Aspects of Grafana Configuration

1. **INI Format**: Main grafana.ini uses INI format, not YAML
2. **Section Names**: Uses dotted section names like `[auth.anonymous]`
3. **Environment Variables**: Uses Grafana's `${...}` syntax for env vars
4. **Datasources**: Uses YAML for provisioning files

## Validation Steps

1. **Run Type Checks**:
```bash
mypy oculus_operator/configs/grafana/
```

2. **Create Unit Tests** in `tests/test_configs/test_grafana_configs.py`:

```python
import pytest
from oculus_operator.configs.grafana import (
    GrafanaFullConfig,
    GrafanaDatasourcesConfig,
    GrafanaServerConfig,
)


class TestGrafanaFullConfig:
    def test_from_oculus_spec_default(self):
        config = GrafanaFullConfig.from_oculus_spec(namespace="oculus")
        assert config.server.domain == "grafana.oculus.local"
        assert config.server.serve_from_sub_path is False
    
    def test_from_oculus_spec_with_subpath(self):
        config = GrafanaFullConfig.from_oculus_spec(
            namespace="oculus",
            subpath="/grafana",
        )
        assert config.server.serve_from_sub_path is True
        assert "/grafana/" in config.server.root_url
    
    def test_to_ini(self):
        config = GrafanaFullConfig.from_oculus_spec(namespace="oculus")
        ini_output = config.to_ini()
        assert "[paths]" in ini_output
        assert "[server]" in ini_output
        assert "[security]" in ini_output


class TestGrafanaDatasourcesConfig:
    def test_for_namespace(self):
        config = GrafanaDatasourcesConfig.for_namespace(
            namespace="oculus",
            multitenancy_enabled=True,
        )
        assert len(config.datasources) == 3
        assert config.datasources[0].name == "Mimir"
        assert config.datasources[1].name == "Loki"
        assert config.datasources[2].name == "Tempo"
    
    def test_multitenancy_headers(self):
        config = GrafanaDatasourcesConfig.for_namespace(
            namespace="oculus",
            multitenancy_enabled=True,
        )
        for ds in config.datasources:
            assert ds.jsonData.httpHeaderName1 == "X-Scope-OrgID"
            assert ds.secureJsonData is not None
    
    def test_to_yaml(self):
        config = GrafanaDatasourcesConfig.for_namespace(namespace="oculus")
        yaml_output = config.to_yaml()
        assert "apiVersion: 1" in yaml_output
        assert "datasources:" in yaml_output
```

## Security Considerations

1. **Credentials**: Never include actual passwords in configs
2. **Use Environment Variables**: All secrets should reference env vars
3. **Secret Key**: Use `${GF_SECURITY_SECRET_KEY}` for session encryption

```python
# Good - uses environment variable
admin_password: str = Field(default="${GF_SECURITY_ADMIN_PASSWORD}")

# Bad - hardcoded credential
admin_password: str = Field(default="admin")  # NEVER DO THIS
```

## Expected Outcome

- Complete Pydantic models for Grafana server configuration
- Complete Pydantic models for datasource provisioning
- INI serialization for grafana.ini
- YAML serialization for datasources.yaml
- Proper environment variable handling

## Next Steps

After completing this task:
1. Run all tests: `pytest tests/test_configs/test_grafana_configs.py`
2. Proceed to Prompt 05: Template Refactoring

