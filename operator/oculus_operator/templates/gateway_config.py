"""
Traefik configuration templates for Gateway.
"""

import yaml
import logging
from typing import Dict, Any, Optional
from oculus_operator.models import OculusSpec
from oculus_operator.templates.base import ConfigTemplate
from oculus_operator.constants.ports import (
    MIMIR_PORTS,
    LOKI_PORTS,
    TEMPO_PORTS,
    GATEWAY_PORTS,
)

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

        # Add API/Dashboard if enabled
        if spec.gateway.routing and spec.gateway.routing.enable_dashboard:
            config["api"] = {
                "dashboard": True,
                # Note: No "insecure: true" - instead, we explicitly route via
                # dynamic config to avoid Traefik creating a default "traefik"
                # entrypoint on port 8080 which conflicts with "web" entrypoint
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
            "web": {"address": f":{GATEWAY_PORTS.web}"},
            "websecure": {
                "address": f":{GATEWAY_PORTS.websecure}",
                "http": {"tls": {}}
            },
            "metrics": {"address": f":{GATEWAY_PORTS.metrics}"}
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
        """Build HTTP routers.
        
        Unified API routes:
        - /api/v1/metrics/* -> Mimir
        - /api/v1/logs/* -> Loki  
        - /api/v1/traces/* -> Tempo
        
        Native Grafana routes (for datasource compatibility):
        - /api/v1/* -> Mimir (Prometheus API)
        - /loki/api/v1/* -> Loki (Loki API)
        - /api/* -> Tempo (Tempo API)
        """
        # #region agent log
        import json
        debug_log = {
            "location": "gateway_config.py:168",
            "message": "Building routers - entry point",
            "data": {
                "loki_enabled": self._should_enable_component(spec, 'loki'),
                "mimir_enabled": self._should_enable_component(spec, 'mimir'),
                "tempo_enabled": self._should_enable_component(spec, 'tempo')
            },
            "timestamp": __import__('time').time() * 1000,
            "sessionId": "debug-session",
            "hypothesisId": "H1"
        }
        try:
            with open('/Users/northpowered/projects/oculus/.cursor/debug.log', 'a') as f:
                f.write(json.dumps(debug_log) + '\n')
        except: pass
        # #endregion
        
        routers = {}

        # Build middleware list
        middlewares = ["tenant-header"]
        if spec.gateway.routing and spec.gateway.routing.enable_compression:
            middlewares.append("compression")

        # =================================================================
        # Mimir routes - Unified API (/api/v1/metrics/*)
        # =================================================================
        if self._should_enable_component(spec, 'mimir'):
            # Write endpoint: /api/v1/metrics/push -> Mimir /api/v1/push
            routers["metrics-write"] = {
                "rule": "PathPrefix(`/api/v1/metrics/push`)",
                "service": "mimir-distributor",
                "entryPoints": ["web", "websecure"],
                "middlewares": middlewares + ["rewrite-metrics-push"],
                "priority": 10  # Higher priority than native routes
            }
            # Query endpoints: /api/v1/metrics/* -> Mimir /prometheus/api/v1/*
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
            routers["metrics-query"] = {
                "rule": (
                    "PathPrefix(`/api/v1/metrics/query`) || "
                    "PathPrefix(`/api/v1/metrics/query_range`) || "
                    "PathPrefix(`/api/v1/metrics/query_exemplars`) || "
                    "PathPrefix(`/api/v1/metrics/series`) || "
                    "PathPrefix(`/api/v1/metrics/active_series`) || "
                    "PathPrefix(`/api/v1/metrics/labels`) || "
                    "PathPrefix(`/api/v1/metrics/label/`) || "
                    "PathPrefix(`/api/v1/metrics/metadata`) || "
                    "PathPrefix(`/api/v1/metrics/read`) || "
                    "PathPrefix(`/api/v1/metrics/cardinality/`)"
                ),
                "service": "mimir-query-frontend",
                "entryPoints": ["web", "websecure"],
                "middlewares": middlewares + ["rewrite-metrics-query"],
                "priority": 10  # Higher priority than native routes
            }
            
            
            # Native Prometheus API routes for Grafana datasource compatibility
            # These have LOWEST priority (1) to avoid conflicts with unified routes
            # Grafana Prometheus datasource hardcodes /api/v1/* paths
            routers["prometheus-native"] = {
                "rule": "PathPrefix(`/api/v1/`)",
                "service": "mimir-query-frontend",
                "entryPoints": ["web", "websecure"],
                "middlewares": middlewares + ["rewrite-prometheus-query"],
                "priority": 1  # LOWEST priority - only matches if unified routes don't
            }

        # =================================================================
        # Loki routes - Unified API (/api/v1/logs/*)
        # =================================================================
        if self._should_enable_component(spec, 'loki'):
            # Write endpoint: /api/v1/logs/push -> Loki /loki/api/v1/push
            routers["logs-write"] = {
                "rule": "PathPrefix(`/api/v1/logs/push`)",
                "service": "loki-distributor",
                "entryPoints": ["web", "websecure"],
                "middlewares": middlewares + ["rewrite-logs-push"],
                "priority": 10
            }
            # Query endpoints: /api/v1/logs/* -> Loki /loki/api/v1/*
            # Note: Using loki-querier due to missing query-scheduler
            routers["logs-query"] = {
                "rule": (
                    "PathPrefix(`/api/v1/logs/query`) || "
                    "PathPrefix(`/api/v1/logs/labels`) || "
                    "PathPrefix(`/api/v1/logs/label/`) || "
                    "PathPrefix(`/api/v1/logs/tail`)"
                ),
                "service": "loki-querier",
                "entryPoints": ["web", "websecure"],
                "middlewares": middlewares + ["rewrite-logs-query"],
                "priority": 10
            }

            # #region agent log
            # Debug log: Adding loki-native-push router
            import json
            debug_log = {
                "location": "gateway_config.py:275",
                "message": "Building Loki routers",
                "data": {
                    "adding_native_push": True,
                    "push_service": "loki-distributor",
                    "push_priority": 5,
                    "query_service": "loki-querier",
                    "query_priority": 1
                },
                "timestamp": __import__('time').time() * 1000,
                "sessionId": "debug-session",
                "hypothesisId": "H3"
            }
            try:
                with open('/Users/northpowered/projects/oculus/.cursor/debug.log', 'a') as f:
                    f.write(json.dumps(debug_log) + '\n')
            except: pass
            # #endregion
            
            # Native Loki API write endpoint - must have HIGHER priority than catch-all
            # This ensures /loki/api/v1/push goes to distributor, not querier
            routers["loki-native-push"] = {
                "rule": "PathPrefix(`/loki/api/v1/push`)",
                "service": "loki-distributor",
                "entryPoints": ["web", "websecure"],
                "middlewares": middlewares,
                "priority": 5  # Higher than catch-all (1), lower than unified routes (10)
            }
            
            # Native Loki API routes for Grafana datasource (reads only)
            # These have LOWEST priority (1) to avoid conflicts
            # Grafana Loki datasource hardcodes /loki/api/v1/* paths
            # Note: Using loki-querier for query operations
            routers["loki-native"] = {
                "rule": "PathPrefix(`/loki/api/v1/`)",
                "service": "loki-querier",
                "entryPoints": ["web", "websecure"],
                "middlewares": middlewares,
                "priority": 1  # LOWEST priority - catches remaining /loki/* requests
            }

        # =================================================================
        # Tempo routes - Unified API (/api/v1/traces/*)
        # =================================================================
        if self._should_enable_component(spec, 'tempo'):
            # Write endpoint: /api/v1/traces/push -> Tempo /v1/traces (OTLP)
            routers["traces-write"] = {
                "rule": "PathPrefix(`/api/v1/traces/push`)",
                "service": "tempo-distributor",
                "entryPoints": ["web", "websecure"],
                "middlewares": middlewares + ["rewrite-traces-push"],
                "priority": 10
            }
            # Query endpoints: /api/v1/traces/* -> Tempo /api/*
            routers["traces-query"] = {
                "rule": (
                    "PathPrefix(`/api/v1/traces/query`) || "
                    "PathPrefix(`/api/v1/traces/search`)"
                ),
                "service": "tempo-querier",
                "entryPoints": ["web", "websecure"],
                "middlewares": middlewares + ["rewrite-traces-query"],
                "priority": 10
            }
            
            
            # Native Tempo API routes for Grafana datasource compatibility
            # These have LOWEST priority (1) to avoid conflicts with unified routes
            # Grafana Tempo datasource hardcodes /api/* paths  
            routers["tempo-native"] = {
                "rule": "PathPrefix(`/api/search`) || PathPrefix(`/api/traces/`)",
                "service": "tempo-querier",
                "entryPoints": ["web", "websecure"],
                "middlewares": middlewares,
                "priority": 1  # LOWEST priority
            }

        # =================================================================
        # Traefik Dashboard & API Routes (if dashboard enabled)
        # =================================================================
        if spec.gateway.routing and spec.gateway.routing.enable_dashboard:
            # Dashboard UI - accessible on metrics entrypoint
            routers["dashboard"] = {
                "rule": "PathPrefix(`/dashboard`) || PathPrefix(`/api`)",
                "service": "api@internal",  # Special internal service
                "entryPoints": ["metrics"],  # Only on metrics port
                "priority": 100  # Highest priority
            }

        # #region agent log
        import json
        debug_log = {
            "location": "gateway_config.py:331",
            "message": "Routers built - returning",
            "data": {
                "router_count": len(routers),
                "router_names": list(routers.keys()),
                "loki_routers": [k for k in routers.keys() if 'loki' in k or 'logs' in k]
            },
            "timestamp": __import__('time').time() * 1000,
            "sessionId": "debug-session",
            "hypothesisId": "H1"
        }
        try:
            with open('/Users/northpowered/projects/oculus/.cursor/debug.log', 'a') as f:
                f.write(json.dumps(debug_log) + '\n')
        except: pass
        # #endregion
        
        return routers

    def _build_services(self, namespace: str, spec: OculusSpec) -> Dict[str, Any]:
        """Build backend services."""
        services = {}

        # Get health check configuration
        health_check = self._get_health_check_config(spec)

        # Mimir services (uses port 8080)
        if self._should_enable_component(spec, 'mimir'):
            services["mimir-distributor"] = self._create_service_config(
                namespace, "mimir-distributor", MIMIR_PORTS.http, health_check
            )
            services["mimir-query-frontend"] = self._create_service_config(
                namespace, "mimir-query-frontend", MIMIR_PORTS.http, health_check
            )

        # Loki services (uses port 3100)
        if self._should_enable_component(spec, 'loki'):
            services["loki-distributor"] = self._create_service_config(
                namespace, "loki-distributor", LOKI_PORTS.http, health_check
            )
            # Using loki-querier directly instead of query-frontend
            # due to missing query-scheduler component
            services["loki-querier"] = self._create_service_config(
                namespace, "loki-querier", LOKI_PORTS.http, health_check
            )

        # Tempo services (uses port 3200)
        if self._should_enable_component(spec, 'tempo'):
            services["tempo-distributor"] = self._create_service_config(
                namespace, "tempo-distributor", TEMPO_PORTS.http, health_check
            )
            services["tempo-querier"] = self._create_service_config(
                namespace, "tempo-querier", TEMPO_PORTS.http, health_check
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

        # =============================================================
        # Metrics (Mimir) path rewriting middlewares
        # =============================================================
        # /api/v1/metrics/push -> /api/v1/push
        middlewares["rewrite-metrics-push"] = {
            "replacePathRegex": {
                "regex": "^/api/v1/metrics/push",
                "replacement": "/api/v1/push"
            }
        }
        # /api/v1/metrics/query -> /prometheus/api/v1/query
        middlewares["rewrite-metrics-query"] = {
            "replacePathRegex": {
                "regex": "^/api/v1/metrics/(.*)",
                "replacement": "/prometheus/api/v1/$1"
            }
        }
        # Native Prometheus API (for Grafana): /api/v1/* -> /prometheus/api/v1/*
        middlewares["rewrite-prometheus-query"] = {
            "replacePathRegex": {
                "regex": "^/api/v1/(.*)",
                "replacement": "/prometheus/api/v1/$1"
            }
        }

        # =============================================================
        # Logs (Loki) path rewriting middlewares
        # =============================================================
        # /api/v1/logs/push -> /loki/api/v1/push
        middlewares["rewrite-logs-push"] = {
            "replacePathRegex": {
                "regex": "^/api/v1/logs/push",
                "replacement": "/loki/api/v1/push"
            }
        }
        # /api/v1/logs/query -> /loki/api/v1/query
        middlewares["rewrite-logs-query"] = {
            "replacePathRegex": {
                "regex": "^/api/v1/logs/(.*)",
                "replacement": "/loki/api/v1/$1"
            }
        }

        # =============================================================
        # Traces (Tempo) path rewriting middlewares
        # =============================================================
        # /api/v1/traces/push -> /v1/traces (OTLP endpoint)
        middlewares["rewrite-traces-push"] = {
            "replacePathRegex": {
                "regex": "^/api/v1/traces/push",
                "replacement": "/v1/traces"
            }
        }
        # /api/v1/traces/query -> /api/traces
        # /api/v1/traces/search -> /api/search
        middlewares["rewrite-traces-query"] = {
            "replacePathRegex": {
                "regex": "^/api/v1/traces/(.*)",
                "replacement": "/api/$1"
            }
        }

        # Legacy: Strip prefix middleware for Prometheus path (deprecated)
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

