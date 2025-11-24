"""
Traefik configuration templates for Gateway.
"""

import yaml
import logging
from typing import Dict, Any, Optional
from oculus_operator.models import OculusSpec
from oculus_operator.templates.base import ConfigTemplate

logger = logging.getLogger(__name__)


class TraefikStaticConfigTemplate(ConfigTemplate):
    """Template for Traefik static configuration."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """
        Render static configuration.

        Args:
            namespace: Kubernetes namespace
            spec: OculusSpec

        Returns:
            YAML string of static configuration
        """
        config = self._build_config(namespace, spec)
        return yaml.dump(config, default_flow_style=False, sort_keys=False)

    def _build_config(self, namespace: str, spec: OculusSpec) -> Dict[str, Any]:
        """Build configuration dictionary."""
        config = {
            "entryPoints": self._build_entrypoints(spec),
            "providers": self._build_providers(),
            "ping": {"entryPoint": "web"},
            "log": self._build_logging(spec),
        }

        # Add metrics if enabled
        if spec.gateway.routing and spec.gateway.routing.enable_metrics:
            config["metrics"] = self._build_metrics()

        # Add access log if enabled
        if spec.gateway.routing and spec.gateway.routing.enable_access_log:
            config["accessLog"] = {"format": "json"}

        # Add TLS configuration if mTLS enabled
        tls_config = self._build_tls(spec)
        if tls_config:
            config["tls"] = tls_config

        return config

    def _build_entrypoints(self, spec: OculusSpec) -> Dict[str, Any]:
        """Build entrypoints configuration."""
        entrypoints = {
            "web": {"address": ":8080"},
            "websecure": {
                "address": ":8443",
                "http": {"tls": {}}
            },
            "metrics": {"address": ":9090"}
        }

        # Add TLS options to websecure if mTLS enabled
        if spec.gateway.mtls and spec.gateway.mtls.enabled:
            entrypoints["websecure"]["http"]["tls"]["options"] = "default"

        return entrypoints

    def _build_providers(self) -> Dict[str, Any]:
        """Build providers configuration."""
        return {
            "file": {
                "directory": "/etc/traefik/dynamic",
                "watch": True
            }
        }

    def _build_metrics(self) -> Dict[str, Any]:
        """Build metrics configuration."""
        return {
            "prometheus": {
                "entryPoint": "metrics",
                "addEntryPointsLabels": True,
                "addServicesLabels": True
            }
        }

    def _build_logging(self, spec: OculusSpec) -> Dict[str, Any]:
        """Build logging configuration."""
        return {
            "level": "INFO",
            "format": "json"
        }

    def _build_tls(self, spec: OculusSpec) -> Optional[Dict[str, Any]]:
        """Build TLS configuration if mTLS enabled."""
        if not spec.gateway.mtls or not spec.gateway.mtls.enabled:
            return None

        tls_config = {
            "options": {
                "default": {
                    "clientAuth": {
                        "caFiles": ["/etc/traefik/certs/ca/ca.crt"],
                        "clientAuthType": spec.gateway.mtls.client_auth
                    }
                }
            }
        }

        # Add certificates if server cert secret is provided
        if spec.gateway.mtls.server_cert_secret_name:
            tls_config["certificates"] = [
                {
                    "certFile": "/etc/traefik/certs/tls.crt",
                    "keyFile": "/etc/traefik/certs/tls.key"
                }
            ]

        return tls_config


class TraefikDynamicConfigTemplate(ConfigTemplate):
    """Template for Traefik dynamic configuration."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """
        Render dynamic configuration.

        Args:
            namespace: Kubernetes namespace
            spec: OculusSpec

        Returns:
            YAML string of dynamic configuration
        """
        config = self._build_config(namespace, spec)
        return yaml.dump(config, default_flow_style=False, sort_keys=False)

    def _build_config(self, namespace: str, spec: OculusSpec) -> Dict[str, Any]:
        """Build configuration dictionary."""
        return {
            "http": {
                "routers": self._build_routers(spec),
                "services": self._build_services(namespace, spec),
                "middlewares": self._build_middlewares(spec)
            }
        }

    def _build_routers(self, spec: OculusSpec) -> Dict[str, Any]:
        """Build HTTP routers."""
        routers = {}

        # Build middleware list
        middlewares = ["tenant-header"]
        if spec.gateway.routing and spec.gateway.routing.enable_compression:
            middlewares.append("compression")

        # Mimir routes
        if self._should_enable_component(spec, 'mimir'):
            routers["mimir-write"] = {
                "rule": "PathPrefix(`/api/v1/push`)",
                "service": "mimir-distributor",
                "entryPoints": ["websecure"],
                "middlewares": middlewares.copy()
            }
            routers["mimir-query"] = {
                "rule": "PathPrefix(`/prometheus/`)",
                "service": "mimir-query-frontend",
                "entryPoints": ["websecure"],
                "middlewares": middlewares + ["strip-prefix-prometheus"]
            }

        # Loki routes
        if self._should_enable_component(spec, 'loki'):
            routers["loki-write"] = {
                "rule": "PathPrefix(`/loki/api/v1/push`)",
                "service": "loki-distributor",
                "entryPoints": ["websecure"],
                "middlewares": middlewares.copy()
            }
            routers["loki-query"] = {
                "rule": "PathPrefix(`/loki/api/v1/query`) || PathPrefix(`/loki/api/v1/labels`) || PathPrefix(`/loki/api/v1/label/`)",
                "service": "loki-query-frontend",
                "entryPoints": ["websecure"],
                "middlewares": middlewares.copy()
            }

        # Tempo routes
        if self._should_enable_component(spec, 'tempo'):
            routers["tempo-write"] = {
                "rule": "PathPrefix(`/api/v2/spans`) || PathPrefix(`/v1/traces`)",
                "service": "tempo-distributor",
                "entryPoints": ["websecure"],
                "middlewares": middlewares.copy()
            }
            routers["tempo-query"] = {
                "rule": "PathPrefix(`/api/traces/`) || PathPrefix(`/api/search/`) || PathPrefix(`/api/echo`)",
                "service": "tempo-query-frontend",
                "entryPoints": ["websecure"],
                "middlewares": middlewares.copy()
            }

        return routers

    def _build_services(self, namespace: str, spec: OculusSpec) -> Dict[str, Any]:
        """Build backend services."""
        services = {}

        # Get health check configuration
        health_check = self._get_health_check_config(spec)

        # Mimir services
        if self._should_enable_component(spec, 'mimir'):
            services["mimir-distributor"] = self._create_service_config(
                namespace, "mimir-distributor", 8080, health_check
            )
            services["mimir-query-frontend"] = self._create_service_config(
                namespace, "mimir-query-frontend", 8080, health_check
            )

        # Loki services
        if self._should_enable_component(spec, 'loki'):
            services["loki-distributor"] = self._create_service_config(
                namespace, "loki-distributor", 8080, health_check
            )
            services["loki-query-frontend"] = self._create_service_config(
                namespace, "loki-query-frontend", 8080, health_check
            )

        # Tempo services
        if self._should_enable_component(spec, 'tempo'):
            services["tempo-distributor"] = self._create_service_config(
                namespace, "tempo-distributor", 8080, health_check
            )
            services["tempo-query-frontend"] = self._create_service_config(
                namespace, "tempo-query-frontend", 8080, health_check
            )

        return services

    def _create_service_config(
        self, 
        namespace: str, 
        service_name: str, 
        port: int,
        health_check: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Create service configuration."""
        config = {
            "loadBalancer": {
                "servers": [
                    {"url": f"http://{service_name}.{namespace}.svc.cluster.local:{port}"}
                ]
            }
        }

        if health_check:
            config["loadBalancer"]["healthCheck"] = health_check

        return config

    def _get_health_check_config(self, spec: OculusSpec) -> Optional[Dict[str, Any]]:
        """Get health check configuration."""
        if not spec.gateway.health_check or not spec.gateway.health_check.enabled:
            return None

        return {
            "path": spec.gateway.health_check.path,
            "interval": spec.gateway.health_check.interval,
            "timeout": spec.gateway.health_check.timeout
        }

    def _build_middlewares(self, spec: OculusSpec) -> Dict[str, Any]:
        """Build middlewares."""
        middlewares = {}

        # Tenant header middleware
        default_tenant = self.get_default_tenant(spec)
        middlewares["tenant-header"] = {
            "headers": {
                "customRequestHeaders": {
                    "X-Scope-OrgID": default_tenant
                }
            }
        }

        # Strip prefix middleware for Prometheus path
        middlewares["strip-prefix-prometheus"] = {
            "stripPrefix": {
                "prefixes": ["/prometheus"]
            }
        }

        # Compression middleware
        if spec.gateway.routing and spec.gateway.routing.enable_compression:
            middlewares["compression"] = {
                "compress": {}
            }

        # Rate limit middleware
        if spec.gateway.routing and spec.gateway.routing.rate_limit and spec.gateway.routing.rate_limit.enabled:
            rate_limit = spec.gateway.routing.rate_limit
            middlewares["rate-limit"] = {
                "rateLimit": {
                    "average": rate_limit.average,
                    "burst": rate_limit.burst,
                    "period": rate_limit.period
                }
            }

        # CORS middleware
        if spec.gateway.routing and spec.gateway.routing.cors and spec.gateway.routing.cors.enabled:
            cors = spec.gateway.routing.cors
            cors_config = {
                "accessControlAllowMethods": cors.allow_methods,
                "accessControlAllowOriginList": cors.allow_origins or [],
                "accessControlMaxAge": 100,
            }
            if cors.allow_headers:
                cors_config["accessControlAllowHeaders"] = cors.allow_headers
            
            middlewares["cors"] = {
                "headers": cors_config
            }

        return middlewares

    def _should_enable_component(self, spec: OculusSpec, component: str) -> bool:
        """Check if component is enabled."""
        if component == 'mimir':
            return spec.mimir and spec.mimir.enabled
        elif component == 'loki':
            return spec.loki and spec.loki.enabled
        elif component == 'tempo':
            return spec.tempo and spec.tempo.enabled
        return False

