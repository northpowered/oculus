# Prompt 09: Traefik (Gateway) Configuration Pydantic Models

## Objective

Create comprehensive Pydantic models for Traefik configuration used by the Gateway component, enabling type-safe configuration generation for both static and dynamic configurations.

## Context

The oculus-operator uses Traefik as its Gateway component for routing external traffic to internal observability services. The current implementation uses dictionary-building methods in `templates/gateway_config.py`. We need to create Pydantic models that:
1. Model Traefik's static configuration (entrypoints, providers, TLS, metrics)
2. Model Traefik's dynamic configuration (routers, services, middlewares)
3. Provide type-safe generation with proper validation

## Reference Documentation

- Traefik Static Configuration: https://doc.traefik.io/traefik/reference/static-configuration/file/
- Traefik Dynamic Configuration: https://doc.traefik.io/traefik/reference/dynamic-configuration/file/
- Traefik Routing: https://doc.traefik.io/traefik/routing/overview/

## Prerequisites

- Complete Prompts 01-08 (base infrastructure and testing)
- Review current `templates/gateway_config.py` for existing logic

## Files to Create

### 1. `oculus_operator/configs/traefik/__init__.py`

```python
"""Traefik configuration models for Gateway component."""

from oculus_operator.configs.traefik.static import (
    TraefikEntryPointConfig,
    TraefikProvidersConfig,
    TraefikLogConfig,
    TraefikMetricsConfig,
    TraefikTLSOptionsConfig,
    TraefikStaticConfig,
)
from oculus_operator.configs.traefik.dynamic import (
    TraefikRouterConfig,
    TraefikServiceConfig,
    TraefikLoadBalancerConfig,
    TraefikMiddlewareConfig,
    TraefikHTTPConfig,
    TraefikDynamicConfig,
)

__all__ = [
    # Static
    "TraefikEntryPointConfig",
    "TraefikProvidersConfig",
    "TraefikLogConfig",
    "TraefikMetricsConfig",
    "TraefikTLSOptionsConfig",
    "TraefikStaticConfig",
    # Dynamic
    "TraefikRouterConfig",
    "TraefikServiceConfig",
    "TraefikLoadBalancerConfig",
    "TraefikMiddlewareConfig",
    "TraefikHTTPConfig",
    "TraefikDynamicConfig",
]
```

### 2. `oculus_operator/configs/traefik/static.py`

```python
"""Traefik static configuration models."""

from typing import Optional, Dict, List, Literal
from pydantic import Field
from oculus_operator.configs.base import BaseConfig, LogLevel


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
    certificates: Optional[List[TraefikTLSCertificateConfig]] = Field(default=None)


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


class TraefikStaticConfig(BaseConfig):
    """Complete Traefik static configuration."""
    
    entryPoints: Dict[str, TraefikEntryPointConfig] = Field(default_factory=dict)
    providers: TraefikProvidersConfig = Field(default_factory=TraefikProvidersConfig)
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
            ping=TraefikPingConfig(entryPoint="web"),
            log=TraefikLogConfig(level="INFO", format="json"),
            accessLog=access_log,
            metrics=metrics,
            tls=tls,
        )
```

### 3. `oculus_operator/configs/traefik/dynamic.py`

```python
"""Traefik dynamic configuration models."""

from typing import Optional, Dict, List, Literal
from pydantic import Field, field_validator
from oculus_operator.configs.base import BaseConfig


class TraefikServerConfig(BaseConfig):
    """Backend server configuration."""
    
    url: str = Field(...)
    
    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("Server URL must start with http:// or https://")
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
                f"Rule must contain at least one valid matcher: {valid_matchers}"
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


class TraefikMiddlewareConfig(BaseConfig):
    """Generic middleware configuration."""
    
    headers: Optional[TraefikHeadersMiddlewareConfig] = Field(default=None)
    stripPrefix: Optional[TraefikStripPrefixMiddlewareConfig] = Field(default=None)
    compress: Optional[TraefikCompressMiddlewareConfig] = Field(default=None)
    rateLimit: Optional[TraefikRateLimitMiddlewareConfig] = Field(default=None)


class TraefikHTTPConfig(BaseConfig):
    """HTTP configuration section."""
    
    routers: Dict[str, TraefikRouterConfig] = Field(default_factory=dict)
    services: Dict[str, TraefikServiceConfig] = Field(default_factory=dict)
    middlewares: Dict[str, TraefikMiddlewareConfig] = Field(default_factory=dict)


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
        
        # Mimir routes and services
        if mimir_enabled:
            routers["mimir-write"] = TraefikRouterConfig(
                rule="PathPrefix(`/api/v1/push`)",
                service="mimir-distributor",
                entryPoints=["websecure"],
                middlewares=base_middlewares.copy(),
            )
            routers["mimir-query"] = TraefikRouterConfig(
                rule="PathPrefix(`/prometheus/`)",
                service="mimir-query-frontend",
                entryPoints=["websecure"],
                middlewares=base_middlewares + ["strip-prefix-prometheus"],
            )
            
            services["mimir-distributor"] = TraefikServiceConfig(
                loadBalancer=TraefikLoadBalancerConfig(
                    servers=[TraefikServerConfig(
                        url=f"http://mimir-distributor.{namespace}.svc.cluster.local:8080"
                    )],
                    healthCheck=health_check,
                )
            )
            services["mimir-query-frontend"] = TraefikServiceConfig(
                loadBalancer=TraefikLoadBalancerConfig(
                    servers=[TraefikServerConfig(
                        url=f"http://mimir-query-frontend.{namespace}.svc.cluster.local:8080"
                    )],
                    healthCheck=health_check,
                )
            )
        
        # Loki routes and services
        if loki_enabled:
            routers["loki-write"] = TraefikRouterConfig(
                rule="PathPrefix(`/loki/api/v1/push`)",
                service="loki-distributor",
                entryPoints=["websecure"],
                middlewares=base_middlewares.copy(),
            )
            routers["loki-query"] = TraefikRouterConfig(
                rule="PathPrefix(`/loki/api/v1/query`) || PathPrefix(`/loki/api/v1/labels`) || PathPrefix(`/loki/api/v1/label/`)",
                service="loki-query-frontend",
                entryPoints=["websecure"],
                middlewares=base_middlewares.copy(),
            )
            
            services["loki-distributor"] = TraefikServiceConfig(
                loadBalancer=TraefikLoadBalancerConfig(
                    servers=[TraefikServerConfig(
                        url=f"http://loki-distributor.{namespace}.svc.cluster.local:3100"
                    )],
                    healthCheck=health_check,
                )
            )
            services["loki-query-frontend"] = TraefikServiceConfig(
                loadBalancer=TraefikLoadBalancerConfig(
                    servers=[TraefikServerConfig(
                        url=f"http://loki-query-frontend.{namespace}.svc.cluster.local:3100"
                    )],
                    healthCheck=health_check,
                )
            )
        
        # Tempo routes and services
        if tempo_enabled:
            routers["tempo-write"] = TraefikRouterConfig(
                rule="PathPrefix(`/api/v2/spans`) || PathPrefix(`/v1/traces`)",
                service="tempo-distributor",
                entryPoints=["websecure"],
                middlewares=base_middlewares.copy(),
            )
            routers["tempo-query"] = TraefikRouterConfig(
                rule="PathPrefix(`/api/traces/`) || PathPrefix(`/api/search/`) || PathPrefix(`/api/echo`)",
                service="tempo-query-frontend",
                entryPoints=["websecure"],
                middlewares=base_middlewares.copy(),
            )
            
            services["tempo-distributor"] = TraefikServiceConfig(
                loadBalancer=TraefikLoadBalancerConfig(
                    servers=[TraefikServerConfig(
                        url=f"http://tempo-distributor.{namespace}.svc.cluster.local:3200"
                    )],
                    healthCheck=health_check,
                )
            )
            services["tempo-query-frontend"] = TraefikServiceConfig(
                loadBalancer=TraefikLoadBalancerConfig(
                    servers=[TraefikServerConfig(
                        url=f"http://tempo-querier.{namespace}.svc.cluster.local:3200"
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
```

### 4. Update `oculus_operator/renderers/traefik_renderer.py`

```python
"""Traefik configuration renderer for Gateway."""

from typing import Literal
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.configs.traefik import (
    TraefikStaticConfig,
    TraefikDynamicConfig,
)


TraefikComponent = Literal["static", "dynamic"]


class TraefikRenderer(ConfigRenderer):
    """Renderer for Traefik (Gateway) configurations."""
    
    def render(self, component: TraefikComponent) -> str:
        """Render Traefik configuration."""
        match component:
            case "static":
                return self._render_static()
            case "dynamic":
                return self._render_dynamic()
            case _:
                raise ValueError(f"Unknown Traefik component: {component}")
    
    def _render_static(self) -> str:
        """Render static configuration."""
        mtls_enabled = (
            self.spec.gateway.mtls is not None and 
            self.spec.gateway.mtls.enabled
        )
        
        config = TraefikStaticConfig.from_oculus_spec(
            enable_metrics=(
                self.spec.gateway.routing.enable_metrics
                if self.spec.gateway.routing else True
            ),
            enable_access_log=(
                self.spec.gateway.routing.enable_access_log
                if self.spec.gateway.routing else True
            ),
            mtls_enabled=mtls_enabled,
            mtls_client_auth=(
                self.spec.gateway.mtls.client_auth
                if mtls_enabled else "RequireAndVerifyClientCert"
            ),
            mtls_ca_path="/etc/traefik/certs/ca/ca.crt" if mtls_enabled else None,
            mtls_cert_path="/etc/traefik/certs/tls.crt" if mtls_enabled else None,
            mtls_key_path="/etc/traefik/certs/tls.key" if mtls_enabled else None,
        )
        
        return config.to_yaml()
    
    def _render_dynamic(self) -> str:
        """Render dynamic configuration."""
        routing = self.spec.gateway.routing
        health_check = self.spec.gateway.health_check
        
        config = TraefikDynamicConfig.from_oculus_spec(
            namespace=self.namespace,
            mimir_enabled=self.spec.mimir.enabled if self.spec.mimir else True,
            loki_enabled=self.spec.loki.enabled if self.spec.loki else True,
            tempo_enabled=self.spec.tempo.enabled if self.spec.tempo else True,
            default_tenant=self.spec.multitenancy.default_tenant,
            enable_compression=routing.enable_compression if routing else True,
            rate_limit_enabled=(
                routing.rate_limit.enabled
                if routing and routing.rate_limit else False
            ),
            rate_limit_average=(
                routing.rate_limit.average
                if routing and routing.rate_limit else None
            ),
            rate_limit_burst=(
                routing.rate_limit.burst
                if routing and routing.rate_limit else None
            ),
            health_check_enabled=(
                health_check.enabled if health_check else True
            ),
            health_check_path=(
                health_check.path if health_check else "/ready"
            ),
            health_check_interval=(
                health_check.interval if health_check else "10s"
            ),
            health_check_timeout=(
                health_check.timeout if health_check else "3s"
            ),
        )
        
        return config.to_yaml()
```

## Validation Steps

1. **Run Type Checks**:
```bash
mypy oculus_operator/configs/traefik/
```

2. **Create Unit Tests** in `tests/test_configs/test_traefik_configs.py`:

```python
import pytest
import yaml
from pydantic import ValidationError
from oculus_operator.configs.traefik import (
    TraefikStaticConfig,
    TraefikDynamicConfig,
    TraefikRouterConfig,
    TraefikServerConfig,
)


class TestTraefikStaticConfig:
    def test_from_oculus_spec_defaults(self):
        config = TraefikStaticConfig.from_oculus_spec()
        
        assert "web" in config.entryPoints
        assert "websecure" in config.entryPoints
        assert "metrics" in config.entryPoints
        assert config.entryPoints["web"].address == ":8080"
    
    def test_mtls_enabled(self):
        config = TraefikStaticConfig.from_oculus_spec(
            mtls_enabled=True,
            mtls_ca_path="/certs/ca.crt",
            mtls_cert_path="/certs/tls.crt",
            mtls_key_path="/certs/tls.key",
        )
        
        assert config.tls is not None
        assert "default" in config.tls.options
        assert config.entryPoints["websecure"].http.tls.options == "default"


class TestTraefikDynamicConfig:
    def test_from_oculus_spec_all_enabled(self):
        config = TraefikDynamicConfig.from_oculus_spec(
            namespace="oculus",
            mimir_enabled=True,
            loki_enabled=True,
            tempo_enabled=True,
        )
        
        # Check routers
        assert "mimir-write" in config.http.routers
        assert "loki-write" in config.http.routers
        assert "tempo-write" in config.http.routers
        
        # Check services
        assert "mimir-distributor" in config.http.services
        assert "loki-distributor" in config.http.services
        assert "tempo-distributor" in config.http.services
        
        # Check middlewares
        assert "tenant-header" in config.http.middlewares
        assert "compression" in config.http.middlewares
    
    def test_namespace_in_service_urls(self):
        config = TraefikDynamicConfig.from_oculus_spec(
            namespace="test-namespace",
            mimir_enabled=True,
        )
        
        service = config.http.services["mimir-distributor"]
        assert "test-namespace" in service.loadBalancer.servers[0].url


class TestTraefikRouterConfig:
    def test_valid_rule(self):
        router = TraefikRouterConfig(
            rule="PathPrefix(`/api`)",
            service="my-service",
        )
        assert router.rule == "PathPrefix(`/api`)"
    
    def test_invalid_rule(self):
        with pytest.raises(ValidationError):
            TraefikRouterConfig(
                rule="invalid-rule",  # No valid matcher
                service="my-service",
            )


class TestTraefikServerConfig:
    def test_valid_url(self):
        server = TraefikServerConfig(url="http://service:8080")
        assert server.url == "http://service:8080"
    
    def test_invalid_url(self):
        with pytest.raises(ValidationError):
            TraefikServerConfig(url="service:8080")  # Missing scheme
```

## Expected Outcome

- Complete Pydantic models for Traefik static configuration
- Complete Pydantic models for Traefik dynamic configuration (routers, services, middlewares)
- Type-safe configuration with proper validation
- Clean YAML serialization

## Next Steps

After completing this task:
1. Run all tests: `pytest tests/test_configs/test_traefik_configs.py`
2. Proceed to Prompt 10: Consul Configuration Models

