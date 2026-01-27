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
            self.spec.gateway is not None and
            self.spec.gateway.mtls is not None and
            self.spec.gateway.mtls.enabled
        )

        config = TraefikStaticConfig.from_oculus_spec(
            enable_metrics=(
                self.spec.gateway.routing.enable_metrics
                if (self.spec.gateway and self.spec.gateway.routing)
                else True
            ),
            enable_access_log=(
                self.spec.gateway.routing.enable_access_log
                if (self.spec.gateway and self.spec.gateway.routing)
                else True
            ),
            enable_dashboard=(
                self.spec.gateway.routing.enable_dashboard
                if (self.spec.gateway and self.spec.gateway.routing)
                else True
            ),
            mtls_enabled=mtls_enabled,
            mtls_client_auth=(
                self.spec.gateway.mtls.client_auth
                if mtls_enabled
                else "RequireAndVerifyClientCert"
            ),
            mtls_ca_path="/etc/traefik/certs/ca/ca.crt" if mtls_enabled else None,
            mtls_cert_path="/etc/traefik/certs/tls.crt" if mtls_enabled else None,
            mtls_key_path="/etc/traefik/certs/tls.key" if mtls_enabled else None,
        )

        return config.to_yaml()

    def _render_dynamic(self) -> str:
        """Render dynamic configuration."""
        routing = (
            self.spec.gateway.routing
            if self.spec.gateway else None
        )
        health_check = (
            self.spec.gateway.health_check
            if self.spec.gateway else None
        )

        config = TraefikDynamicConfig.from_oculus_spec(
            namespace=self.namespace,
            mimir_enabled=(
                self.spec.mimir.enabled
                if self.spec.mimir else True
            ),
            loki_enabled=(
                self.spec.loki.enabled
                if self.spec.loki else True
            ),
            tempo_enabled=(
                self.spec.tempo.enabled
                if self.spec.tempo else True
            ),
            default_tenant=self.spec.multitenancy.default_tenant,
            enable_compression=(
                routing.enable_compression if routing else True
            ),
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

