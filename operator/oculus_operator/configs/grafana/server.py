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
    path: Optional[str] = Field(default=None)
    host: Optional[str] = Field(default=None)
    port: Optional[int] = Field(default=None)
    name: Optional[str] = Field(default=None)
    user: Optional[str] = Field(default=None)
    password: Optional[str] = Field(default=None)
    ssl_mode: Optional[str] = Field(default=None)


class GrafanaSessionConfig(BaseConfig):
    """Grafana session configuration ([session] section)."""

    provider: Literal["memory", "file", "redis", "mysql", "postgres"] = Field(
        default="memory"
    )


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
        default_factory=GrafanaAuthAnonymousConfig, alias="auth.anonymous"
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

        return "\n\n".join(sections)

    @staticmethod
    def _section_to_ini(section_name: str, config: BaseConfig) -> str:
        """Convert a config section to INI format."""
        lines = [f"[{section_name}]"]
        data = config.model_dump(exclude_none=True, by_alias=False)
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
        database_config: Optional[dict] = None,
    ) -> "GrafanaFullConfig":
        """Create config from OculusSpec parameters."""
        if domain is None:
            domain = f"grafana.{namespace}.local"

        root_url = "%(protocol)s://%(domain)s:%(http_port)s/"
        serve_from_sub_path = False

        if subpath:
            root_url = f"%(protocol)s://%(domain)s:%(http_port)s{subpath}/"
            serve_from_sub_path = True

        # Build database configuration
        db_config = GrafanaDatabaseConfig()
        if database_config:
            # Only set path for sqlite3, for other databases use host/port/name
            path_value = None
            if database_config.get("type") == "sqlite3":
                path_value = database_config.get("path", "/var/lib/grafana/data/grafana.db")
            
            db_config = GrafanaDatabaseConfig(
                type=database_config.get("type", "sqlite3"),
                path=path_value,
                host=database_config.get("host"),
                port=database_config.get("port"),
                name=database_config.get("name"),
                user=database_config.get("user"),
                password=database_config.get("password"),
                ssl_mode=database_config.get("ssl_mode"),
            )

        return cls(
            namespace=namespace,
            server=GrafanaServerConfig(
                domain=domain,
                root_url=root_url,
                serve_from_sub_path=serve_from_sub_path,
            ),
            database=db_config,
        )

