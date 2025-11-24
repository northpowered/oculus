"""Integration tests for Ingress feature across Gateway and Grafana"""

import pytest
from oculus_operator.models import OculusSpec
from oculus_operator.builders.gateway_builder import GatewayBuilder
from oculus_operator.builders.grafana_builder import GrafanaBuilder


@pytest.fixture
def base_spec():
    """Base OculusSpec for tests"""
    return {
        "namespace": "test",
        "storage": {"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
    }


class TestBothIngressesEnabled:
    """Tests for platform with both Gateway and Grafana ingresses enabled"""

    def test_both_ingresses_created(self, base_spec):
        """Test that both ingresses are created when enabled"""
        spec = OculusSpec(
            **base_spec,
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "gateway.example.com",
                    "className": "nginx",
                },
            },
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "grafana.example.com",
                    "className": "nginx",
                },
            },
        )

        gateway_builder = GatewayBuilder()
        grafana_builder = GrafanaBuilder()

        gateway_resources = gateway_builder.build_all("test", spec)
        grafana_resources = grafana_builder.build_all("test", spec)

        gateway_ingresses = [
            r
            for r in gateway_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]
        grafana_ingresses = [
            r
            for r in grafana_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]

        assert len(gateway_ingresses) == 1, "Gateway should have one ingress"
        assert len(grafana_ingresses) == 1, "Grafana should have one ingress"

        # Verify different hosts
        assert gateway_ingresses[0]["spec"]["rules"][0]["host"] == "gateway.example.com"
        assert grafana_ingresses[0]["spec"]["rules"][0]["host"] == "grafana.example.com"

    def test_shared_hostname_different_paths(self, base_spec):
        """Test Gateway and Grafana on same host with different paths"""
        spec = OculusSpec(
            **base_spec,
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "oculus.example.com",
                    "pathPrefix": "/api",
                    "className": "nginx",
                },
            },
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "oculus.example.com",
                    "pathPrefix": "/grafana",
                    "className": "nginx",
                },
            },
        )

        gateway_builder = GatewayBuilder()
        grafana_builder = GrafanaBuilder()

        gateway_resources = gateway_builder.build_all("test", spec)
        grafana_resources = grafana_builder.build_all("test", spec)

        gateway_ingress = [
            r
            for r in gateway_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]
        grafana_ingress = [
            r
            for r in grafana_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Both should have same host
        assert gateway_ingress["spec"]["rules"][0]["host"] == "oculus.example.com"
        assert grafana_ingress["spec"]["rules"][0]["host"] == "oculus.example.com"

        # But different paths
        gateway_path = gateway_ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
        grafana_path = grafana_ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
        assert "/api" in gateway_path
        assert "/grafana" in grafana_path

    def test_both_ingresses_have_unique_names(self, base_spec):
        """Test that ingress resources have unique names"""
        spec = OculusSpec(
            **base_spec,
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "oculus.example.com",
                    "pathPrefix": "/api",
                },
            },
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "oculus.example.com",
                    "pathPrefix": "/grafana",
                },
            },
        )

        gateway_builder = GatewayBuilder()
        grafana_builder = GrafanaBuilder()

        gateway_resources = gateway_builder.build_all("test", spec)
        grafana_resources = grafana_builder.build_all("test", spec)

        gateway_ingress = [
            r
            for r in gateway_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]
        grafana_ingress = [
            r
            for r in grafana_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Names should be different
        gateway_name = gateway_ingress["metadata"]["name"]
        grafana_name = grafana_ingress["metadata"]["name"]
        assert gateway_name != grafana_name
        assert "gateway" in gateway_name
        assert "grafana" in grafana_name


class TestIngressConfiguration:
    """Tests for various ingress configurations"""

    def test_gateway_only(self, base_spec):
        """Test Gateway ingress only"""
        spec = OculusSpec(
            **base_spec,
            gateway={
                "enabled": True,
                "ingress": {"enabled": True, "host": "gateway.test.com"},
            },
            grafana={"enabled": True, "ingress": {"enabled": False}},
        )

        gateway_builder = GatewayBuilder()
        grafana_builder = GrafanaBuilder()

        gateway_resources = gateway_builder.build_all("test", spec)
        grafana_resources = grafana_builder.build_all("test", spec)

        gateway_ingresses = [
            r
            for r in gateway_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]
        grafana_ingresses = [
            r
            for r in grafana_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]

        assert len(gateway_ingresses) == 1
        assert len(grafana_ingresses) == 0

    def test_grafana_only(self, base_spec):
        """Test Grafana ingress only"""
        spec = OculusSpec(
            **base_spec,
            gateway={"enabled": True, "ingress": {"enabled": False}},
            grafana={
                "enabled": True,
                "ingress": {"enabled": True, "host": "grafana.test.com"},
            },
        )

        gateway_builder = GatewayBuilder()
        grafana_builder = GrafanaBuilder()

        gateway_resources = gateway_builder.build_all("test", spec)
        grafana_resources = grafana_builder.build_all("test", spec)

        gateway_ingresses = [
            r
            for r in gateway_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]
        grafana_ingresses = [
            r
            for r in grafana_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]

        assert len(gateway_ingresses) == 0
        assert len(grafana_ingresses) == 1

    def test_both_disabled(self, base_spec):
        """Test both ingresses disabled"""
        spec = OculusSpec(
            **base_spec,
            gateway={"enabled": True, "ingress": {"enabled": False}},
            grafana={"enabled": True, "ingress": {"enabled": False}},
        )

        gateway_builder = GatewayBuilder()
        grafana_builder = GrafanaBuilder()

        gateway_resources = gateway_builder.build_all("test", spec)
        grafana_resources = grafana_builder.build_all("test", spec)

        gateway_ingresses = [
            r
            for r in gateway_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]
        grafana_ingresses = [
            r
            for r in grafana_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]

        assert len(gateway_ingresses) == 0
        assert len(grafana_ingresses) == 0

    def test_neither_specified(self, base_spec):
        """Test when ingress config is not specified at all"""
        spec = OculusSpec(
            **base_spec, gateway={"enabled": True}, grafana={"enabled": True}
        )

        gateway_builder = GatewayBuilder()
        grafana_builder = GrafanaBuilder()

        gateway_resources = gateway_builder.build_all("test", spec)
        grafana_resources = grafana_builder.build_all("test", spec)

        gateway_ingresses = [
            r
            for r in gateway_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]
        grafana_ingresses = [
            r
            for r in grafana_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]

        # Should not create ingresses when not configured
        assert len(gateway_ingresses) == 0
        assert len(grafana_ingresses) == 0


class TestTLSConfiguration:
    """Tests for TLS across multiple ingresses"""

    def test_both_with_tls_different_secrets(self, base_spec):
        """Test both ingresses with different TLS secrets"""
        spec = OculusSpec(
            **base_spec,
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "gateway.example.com",
                    "tls": {"enabled": True, "secretName": "gateway-tls"},
                },
            },
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "grafana.example.com",
                    "tls": {"enabled": True, "secretName": "grafana-tls"},
                },
            },
        )

        gateway_builder = GatewayBuilder()
        grafana_builder = GrafanaBuilder()

        gateway_resources = gateway_builder.build_all("test", spec)
        grafana_resources = grafana_builder.build_all("test", spec)

        gateway_ingress = [
            r
            for r in gateway_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]
        grafana_ingress = [
            r
            for r in grafana_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Verify different TLS secrets
        assert gateway_ingress["spec"]["tls"][0]["secretName"] == "gateway-tls"
        assert grafana_ingress["spec"]["tls"][0]["secretName"] == "grafana-tls"

    def test_shared_hostname_shared_tls_secret(self, base_spec):
        """Test shared hostname and TLS secret"""
        spec = OculusSpec(
            **base_spec,
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "oculus.example.com",
                    "pathPrefix": "/api",
                    "tls": {"enabled": True, "secretName": "oculus-tls"},
                },
            },
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "oculus.example.com",
                    "pathPrefix": "/grafana",
                    "tls": {"enabled": True, "secretName": "oculus-tls"},
                },
            },
        )

        gateway_builder = GatewayBuilder()
        grafana_builder = GrafanaBuilder()

        gateway_resources = gateway_builder.build_all("test", spec)
        grafana_resources = grafana_builder.build_all("test", spec)

        gateway_ingress = [
            r
            for r in gateway_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]
        grafana_ingress = [
            r
            for r in grafana_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Both should reference same TLS secret
        assert gateway_ingress["spec"]["tls"][0]["secretName"] == "oculus-tls"
        assert grafana_ingress["spec"]["tls"][0]["secretName"] == "oculus-tls"

        # Both should have same host in TLS config
        assert gateway_ingress["spec"]["tls"][0]["hosts"] == ["oculus.example.com"]
        assert grafana_ingress["spec"]["tls"][0]["hosts"] == ["oculus.example.com"]

    def test_mixed_tls_one_enabled_one_disabled(self, base_spec):
        """Test one ingress with TLS, one without"""
        spec = OculusSpec(
            **base_spec,
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "gateway.example.com",
                    "tls": {"enabled": True, "secretName": "gateway-tls"},
                },
            },
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "grafana.example.com",
                    "tls": {"enabled": False},
                },
            },
        )

        gateway_builder = GatewayBuilder()
        grafana_builder = GrafanaBuilder()

        gateway_resources = gateway_builder.build_all("test", spec)
        grafana_resources = grafana_builder.build_all("test", spec)

        gateway_ingress = [
            r
            for r in gateway_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]
        grafana_ingress = [
            r
            for r in grafana_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Gateway should have TLS
        assert "tls" in gateway_ingress["spec"]
        assert gateway_ingress["spec"]["tls"][0]["secretName"] == "gateway-tls"

        # Grafana should not have TLS
        assert "tls" not in grafana_ingress["spec"]


class TestIngressControllers:
    """Tests for different ingress controllers"""

    def test_nginx_ingress_controller(self, base_spec):
        """Test configuration for NGINX ingress controller"""
        spec = OculusSpec(
            **base_spec,
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "gateway.example.com",
                    "className": "nginx",
                    "annotations": {
                        "nginx.ingress.kubernetes.io/proxy-body-size": "100m"
                    },
                },
            },
        )

        builder = GatewayBuilder()
        resources = builder.build_all("test", spec)
        ingress = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        assert ingress["spec"]["ingressClassName"] == "nginx"
        assert (
            "nginx.ingress.kubernetes.io/proxy-body-size"
            in ingress["metadata"]["annotations"]
        )

    def test_traefik_ingress_controller(self, base_spec):
        """Test configuration for Traefik ingress controller"""
        spec = OculusSpec(
            **base_spec,
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "gateway.example.com",
                    "className": "traefik",
                    "annotations": {
                        "traefik.ingress.kubernetes.io/router.entrypoints": "websecure"
                    },
                },
            },
        )

        builder = GatewayBuilder()
        resources = builder.build_all("test", spec)
        ingress = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        assert ingress["spec"]["ingressClassName"] == "traefik"
        assert (
            "traefik.ingress.kubernetes.io/router.entrypoints"
            in ingress["metadata"]["annotations"]
        )

    def test_mixed_ingress_controllers(self, base_spec):
        """Test Gateway with NGINX and Grafana with Traefik"""
        spec = OculusSpec(
            **base_spec,
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "gateway.example.com",
                    "className": "nginx",
                },
            },
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "grafana.example.com",
                    "className": "traefik",
                },
            },
        )

        gateway_builder = GatewayBuilder()
        grafana_builder = GrafanaBuilder()

        gateway_resources = gateway_builder.build_all("test", spec)
        grafana_resources = grafana_builder.build_all("test", spec)

        gateway_ingress = [
            r
            for r in gateway_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]
        grafana_ingress = [
            r
            for r in grafana_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Different ingress classes
        assert gateway_ingress["spec"]["ingressClassName"] == "nginx"
        assert grafana_ingress["spec"]["ingressClassName"] == "traefik"


class TestPathConfiguration:
    """Tests for path prefix configurations"""

    def test_gateway_root_grafana_subpath(self, base_spec):
        """Test common scenario: Gateway at root, Grafana at subpath"""
        spec = OculusSpec(
            **base_spec,
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "gateway.example.com",
                    "pathPrefix": "",  # Root path
                },
            },
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "oculus.example.com",
                    "pathPrefix": "/grafana",
                },
            },
        )

        gateway_builder = GatewayBuilder()
        grafana_builder = GrafanaBuilder()

        gateway_resources = gateway_builder.build_all("test", spec)
        grafana_resources = grafana_builder.build_all("test", spec)

        gateway_ingress = [
            r
            for r in gateway_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]
        grafana_ingress = [
            r
            for r in grafana_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Gateway should have root path
        gateway_path = gateway_ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
        assert gateway_path == "/"

        # Grafana should have subpath
        grafana_path = grafana_ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
        assert "/grafana" in grafana_path

    def test_multiple_path_types(self, base_spec):
        """Test different path types"""
        spec = OculusSpec(
            **base_spec,
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "gateway.example.com",
                    "pathType": "Exact",
                },
            },
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "grafana.example.com",
                    "pathType": "Prefix",
                },
            },
        )

        gateway_builder = GatewayBuilder()
        grafana_builder = GrafanaBuilder()

        gateway_resources = gateway_builder.build_all("test", spec)
        grafana_resources = grafana_builder.build_all("test", spec)

        gateway_ingress = [
            r
            for r in gateway_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]
        grafana_ingress = [
            r
            for r in grafana_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Different path types
        assert (
            gateway_ingress["spec"]["rules"][0]["http"]["paths"][0]["pathType"]
            == "Exact"
        )
        assert (
            grafana_ingress["spec"]["rules"][0]["http"]["paths"][0]["pathType"]
            == "Prefix"
        )


class TestLabelsAndAnnotations:
    """Tests for labels and annotations across ingresses"""

    def test_custom_labels_on_both(self, base_spec):
        """Test custom labels on both ingresses"""
        spec = OculusSpec(
            **base_spec,
            gateway={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "gateway.example.com",
                    "labels": {"environment": "production", "team": "platform"},
                },
            },
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "grafana.example.com",
                    "labels": {"environment": "production", "team": "observability"},
                },
            },
        )

        gateway_builder = GatewayBuilder()
        grafana_builder = GrafanaBuilder()

        gateway_resources = gateway_builder.build_all("test", spec)
        grafana_resources = grafana_builder.build_all("test", spec)

        gateway_ingress = [
            r
            for r in gateway_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]
        grafana_ingress = [
            r
            for r in grafana_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Verify custom labels
        assert gateway_ingress["metadata"]["labels"]["team"] == "platform"
        assert grafana_ingress["metadata"]["labels"]["team"] == "observability"

        # Both should have environment label
        assert gateway_ingress["metadata"]["labels"]["environment"] == "production"
        assert grafana_ingress["metadata"]["labels"]["environment"] == "production"

    def test_component_labels_present(self, base_spec):
        """Test that component-specific labels are added"""
        spec = OculusSpec(
            **base_spec,
            gateway={
                "enabled": True,
                "ingress": {"enabled": True, "host": "gateway.example.com"},
            },
            grafana={
                "enabled": True,
                "ingress": {"enabled": True, "host": "grafana.example.com"},
            },
        )

        gateway_builder = GatewayBuilder()
        grafana_builder = GrafanaBuilder()

        gateway_resources = gateway_builder.build_all("test", spec)
        grafana_resources = grafana_builder.build_all("test", spec)

        gateway_ingress = [
            r
            for r in gateway_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]
        grafana_ingress = [
            r
            for r in grafana_resources
            if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Component labels should be present
        assert (
            gateway_ingress["metadata"]["labels"]["app.kubernetes.io/component"]
            == "gateway-ingress"
        )
        assert (
            grafana_ingress["metadata"]["labels"]["app.kubernetes.io/component"]
            == "grafana-ingress"
        )


class TestResourceIntegration:
    """Tests for integration with other resources"""

    def test_ingress_does_not_break_other_resources(self, base_spec):
        """Test that adding ingress doesn't affect other resources"""
        spec = OculusSpec(
            **base_spec,
            gateway={
                "enabled": True,
                "replicas": 3,
                "ingress": {"enabled": True, "host": "gateway.example.com"},
            },
        )

        builder = GatewayBuilder()
        resources = builder.build_all("test", spec)

        # Should still have all expected resources
        has_serviceaccount = any(
            hasattr(r, "kind") and r.kind == "ServiceAccount" for r in resources
        )
        has_deployment = any(
            hasattr(r, "kind") and r.kind == "Deployment" for r in resources
        )
        has_service = any(hasattr(r, "kind") and r.kind == "Service" for r in resources)
        has_ingress = any(
            isinstance(r, dict) and r.get("kind") == "Ingress" for r in resources
        )

        assert has_serviceaccount
        assert has_deployment
        assert has_service
        assert has_ingress

    def test_resource_count_with_ingress(self, base_spec):
        """Test total resource count includes ingress"""
        spec_without_ingress = OculusSpec(**base_spec, gateway={"enabled": True})
        spec_with_ingress = OculusSpec(
            **base_spec,
            gateway={
                "enabled": True,
                "ingress": {"enabled": True, "host": "gateway.example.com"},
            },
        )

        builder = GatewayBuilder()

        resources_without = builder.build_all("test", spec_without_ingress)
        resources_with = builder.build_all("test", spec_with_ingress)

        # With ingress should have one more resource
        assert len(resources_with) == len(resources_without) + 1
