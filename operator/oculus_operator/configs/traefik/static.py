"""Traefik static configuration models."""

from typing import Optional, Dict, List, Literal
from pydantic import Field
from oculus_operator.configs.base import BaseConfig


class TraefikTLSClientAuthConfig(BaseConfig):
    """TLS client authentication configuration."""

    caFiles: List[str] = Field(default_factory=list)
    clientAuthType: Literal[
        "NoClientCert",
        "RequestClientCert",
        "RequireAnyClientCert",
        "VerifyClientCertIfGiven",
        "RequireAndVerifyClientCert",
    ] = Field(default="RequireAndVerifyClientCert")


class TraefikTLSOptionsEntry(BaseConfig):
    """Single TLS options entry."""

    clientAuth: Optional[TraefikTLSClientAuthConfig] = Field(default=None)
    minVersion: Optional[str] = Field(default=None)
    maxVersion: Optional[str] = Field(default=None)
    cipherSuites: Optional[List[str]] = Field(default=None)


class TraefikTLSCertificateConfig(BaseConfig):
    """TLS certificate configuration."""

    certFile: str = Field(...)
    keyFile: str = Field(...)


class TraefikTLSConfig(BaseConfig):
    """TLS configuration section."""

    options: Dict[str, TraefikTLSOptionsEntry] = Field(default_factory=dict)
    certificates: Optional[List[TraefikTLSCertificateConfig]] = Field(
        default=None
    )


class TraefikEntryPointHTTPTLSConfig(BaseConfig):
    """HTTP entrypoint TLS configuration."""

    options: Optional[str] = Field(default=None)


class TraefikEntryPointHTTPConfig(BaseConfig):
    """HTTP configuration within an entrypoint."""

    tls: Optional[TraefikEntryPointHTTPTLSConfig] = Field(default=None)


class TraefikEntryPointConfig(BaseConfig):
    """Single entrypoint configuration."""

    address: str = Field(...)
    http: Optional[TraefikEntryPointHTTPConfig] = Field(default=None)


class TraefikFileProviderConfig(BaseConfig):
    """File provider configuration."""

    directory: str = Field(default="/etc/traefik/dynamic")
    watch: bool = Field(default=True)


class TraefikProvidersConfig(BaseConfig):
    """Traefik providers configuration."""

    file: Optional[TraefikFileProviderConfig] = Field(default=None)


class TraefikPingConfig(BaseConfig):
    """Ping/health check configuration."""

    entryPoint: str = Field(default="web")


class TraefikLogConfig(BaseConfig):
    """Logging configuration."""

    level: str = Field(default="INFO")
    format: Literal["common", "json"] = Field(default="json")


class TraefikAccessLogConfig(BaseConfig):
    """Access log configuration."""

    format: Literal["common", "json"] = Field(default="json")
    filePath: Optional[str] = Field(default=None)


class TraefikPrometheusConfig(BaseConfig):
    """Prometheus metrics configuration."""

    entryPoint: str = Field(default="metrics")
    addEntryPointsLabels: bool = Field(default=True)
    addServicesLabels: bool = Field(default=True)
    addRoutersLabels: bool = Field(default=False)


class TraefikMetricsConfig(BaseConfig):
    """Metrics configuration."""

    prometheus: Optional[TraefikPrometheusConfig] = Field(default=None)


class TraefikAPIConfig(BaseConfig):
    """API and Dashboard configuration."""

    dashboard: bool = Field(default=True, description="Enable Traefik dashboard")
    insecure: bool = Field(
        default=False,
        description="Enable insecure mode (dashboard on entrypoint)",
    )


class TraefikStaticConfig(BaseConfig):
    """Complete Traefik static configuration."""

    entryPoints: Dict[str, TraefikEntryPointConfig] = Field(
        default_factory=dict
    )
    providers: TraefikProvidersConfig = Field(
        default_factory=TraefikProvidersConfig
    )
    api: Optional[TraefikAPIConfig] = Field(default=None)
    ping: TraefikPingConfig = Field(default_factory=TraefikPingConfig)
    log: TraefikLogConfig = Field(default_factory=TraefikLogConfig)
    accessLog: Optional[TraefikAccessLogConfig] = Field(default=None)
    metrics: Optional[TraefikMetricsConfig] = Field(default=None)
    tls: Optional[TraefikTLSConfig] = Field(default=None)

    @classmethod
    def from_oculus_spec(
        cls,
        enable_metrics: bool = True,
        enable_access_log: bool = True,
        enable_dashboard: bool = True,
        mtls_enabled: bool = False,
        mtls_client_auth: str = "RequireAndVerifyClientCert",
        mtls_ca_path: Optional[str] = None,
        mtls_cert_path: Optional[str] = None,
        mtls_key_path: Optional[str] = None,
    ) -> "TraefikStaticConfig":
        """Create static config from OculusSpec parameters."""
        # Build entrypoints
        entrypoints = {
            "web": TraefikEntryPointConfig(address=":8080"),
            "websecure": TraefikEntryPointConfig(
                address=":8443",
                http=TraefikEntryPointHTTPConfig(
                    tls=TraefikEntryPointHTTPTLSConfig(
                        options="default" if mtls_enabled else None
                    )
                ),
            ),
            "metrics": TraefikEntryPointConfig(address=":9090"),
        }

        # Build providers
        providers = TraefikProvidersConfig(
            file=TraefikFileProviderConfig(
                directory="/etc/traefik/dynamic",
                watch=True,
            )
        )

        # Build API/Dashboard config
        api = None
        if enable_dashboard:
            api = TraefikAPIConfig(
                dashboard=True,
                insecure=False,  # We use dynamic routes instead to avoid port conflict
            )

        # Build metrics config
        metrics = None
        if enable_metrics:
            metrics = TraefikMetricsConfig(
                prometheus=TraefikPrometheusConfig(
                    entryPoint="metrics",
                    addEntryPointsLabels=True,
                    addServicesLabels=True,
                )
            )

        # Build access log config
        access_log = None
        if enable_access_log:
            access_log = TraefikAccessLogConfig(format="json")

        # Build TLS config
        tls = None
        if mtls_enabled:
            tls_options = {}
            tls_certs = []

            if mtls_ca_path:
                tls_options["default"] = TraefikTLSOptionsEntry(
                    clientAuth=TraefikTLSClientAuthConfig(
                        caFiles=[mtls_ca_path],
                        clientAuthType=mtls_client_auth,
                    )
                )

            if mtls_cert_path and mtls_key_path:
                tls_certs.append(
                    TraefikTLSCertificateConfig(
                        certFile=mtls_cert_path,
                        keyFile=mtls_key_path,
                    )
                )

            tls = TraefikTLSConfig(
                options=tls_options,
                certificates=tls_certs if tls_certs else None,
            )

        return cls(
            entryPoints=entrypoints,
            providers=providers,
            api=api,
            ping=TraefikPingConfig(entryPoint="web"),
            log=TraefikLogConfig(level="INFO", format="json"),
            accessLog=access_log,
            metrics=metrics,
            tls=tls,
        )

