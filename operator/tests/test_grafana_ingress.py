"""Tests for Grafana Ingress resource generation"""

import pytest
from oculus_operator.builders.grafana_builder import GrafanaBuilder
from oculus_operator.models import OculusSpec


class TestGrafanaIngressDisabled:
    """Tests for disabled ingress"""

    @pytest.fixture
    def builder(self):
        """Create GrafanaBuilder instance."""
        return GrafanaBuilder()

    def test_no_ingress_when_disabled(self, builder):
        """Test that no ingress is created when disabled"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            grafana={"enabled": True, "ingress": {"enabled": False}},
        )

        resources = builder.build_all("test", spec)
        ingress_resources = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]

        assert len(ingress_resources) == 0

    def test_no_ingress_when_none(self, builder):
        """Test that no ingress is created when config is None"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            grafana={"enabled": True, "ingress": None},
        )

        resources = builder.build_all("test", spec)
        ingress_resources = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]

        assert len(ingress_resources) == 0


class TestGrafanaIngressRootPath:
    """Tests for root path deployment"""

    @pytest.fixture
    def builder(self):
        """Create GrafanaBuilder instance."""
        return GrafanaBuilder()

    def test_ingress_root_path(self, builder):
        """Test ingress with root path (no pathPrefix)"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "grafana.example.com",
                    "className": "nginx",
                },
            },
        )

        resources = builder.build_all("test", spec)
        ingress_resources = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ]

        assert len(ingress_resources) == 1
        ingress = ingress_resources[0]

        # Verify structure
        assert ingress["apiVersion"] == "networking.k8s.io/v1"
        assert ingress["metadata"]["name"] == "grafana-ingress"
        assert ingress["metadata"]["namespace"] == "test"

        # Verify path is root
        path = ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
        assert path == "/"

        # Verify backend
        backend = ingress["spec"]["rules"][0]["http"]["paths"][0]["backend"]
        assert backend["service"]["name"] == "grafana"
        assert backend["service"]["port"]["number"] == 3000


class TestGrafanaIngressSubpath:
    """Tests for subpath deployment"""

    @pytest.fixture
    def builder(self):
        """Create GrafanaBuilder instance."""
        return GrafanaBuilder()

    def test_ingress_with_subpath_nginx(self, builder):
        """Test ingress with path prefix for NGINX"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "example.com",
                    "pathPrefix": "/grafana",
                    "className": "nginx",
                },
            },
        )

        resources = builder.build_all("test", spec)
        ingress = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Should use NGINX regex pattern
        path = ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
        assert path == "/grafana(/|$)(.*)"

        # Should have rewrite annotations
        annotations = ingress["metadata"]["annotations"]
        assert "nginx.ingress.kubernetes.io/rewrite-target" in annotations
        assert annotations["nginx.ingress.kubernetes.io/rewrite-target"] == "/$2"
        assert "nginx.ingress.kubernetes.io/configuration-snippet" in annotations
        assert (
            "rewrite ^(/grafana)$ $1/ redirect;"
            in annotations["nginx.ingress.kubernetes.io/configuration-snippet"]
        )

    def test_ingress_subpath_traefik(self, builder):
        """Test ingress with subpath for Traefik (no auto annotations)"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "example.com",
                    "pathPrefix": "/grafana",
                    "className": "traefik",
                },
            },
        )

        resources = builder.build_all("test", spec)
        ingress = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Should use plain path (not regex)
        path = ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
        assert path == "/grafana"

        # Should NOT have NGINX-specific annotations
        annotations = ingress["metadata"].get("annotations", {})
        assert "nginx.ingress.kubernetes.io/rewrite-target" not in annotations

    def test_subpath_respects_user_annotations(self, builder):
        """Test that user annotations are not overwritten"""
        custom_annotations = {
            "nginx.ingress.kubernetes.io/rewrite-target": "/custom/$2",
            "nginx.ingress.kubernetes.io/configuration-snippet": "custom snippet",
        }
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "example.com",
                    "pathPrefix": "/grafana",
                    "className": "nginx",
                    "annotations": custom_annotations,
                },
            },
        )

        resources = builder.build_all("test", spec)
        ingress = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # User annotations should be preserved
        annotations = ingress["metadata"]["annotations"]
        assert annotations["nginx.ingress.kubernetes.io/rewrite-target"] == "/custom/$2"
        assert (
            annotations["nginx.ingress.kubernetes.io/configuration-snippet"]
            == "custom snippet"
        )


class TestGrafanaConfigMapSubpath:
    """Tests for ConfigMap with subpath configuration"""

    @pytest.fixture
    def builder(self):
        """Create GrafanaBuilder instance."""
        return GrafanaBuilder()

    def test_configmap_with_subpath_http(self, builder):
        """Test ConfigMap includes root_url for subpath (HTTP)"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "example.com",
                    "pathPrefix": "/grafana",
                    "tls": {"enabled": False},
                },
            },
        )

        resources = builder.build_all("test", spec)
        configmap = [
            r
            for r in resources
            if hasattr(r, "kind")
            and r.kind == "ConfigMap"
            and "config" in r.metadata.name
        ][0]

        grafana_ini = configmap.data["grafana.ini"]
        assert "root_url = http://example.com/grafana" in grafana_ini
        assert "serve_from_sub_path = true" in grafana_ini

    def test_configmap_with_subpath_https(self, builder):
        """Test ConfigMap includes root_url for subpath (HTTPS)"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "example.com",
                    "pathPrefix": "/grafana",
                    "tls": {"enabled": True, "secretName": "tls-secret"},
                },
            },
        )

        resources = builder.build_all("test", spec)
        configmap = [
            r
            for r in resources
            if hasattr(r, "kind")
            and r.kind == "ConfigMap"
            and "config" in r.metadata.name
        ][0]

        grafana_ini = configmap.data["grafana.ini"]
        assert "root_url = https://example.com/grafana" in grafana_ini
        assert "serve_from_sub_path = true" in grafana_ini

    def test_configmap_without_subpath(self, builder):
        """Test ConfigMap without subpath config when no pathPrefix"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            grafana={
                "enabled": True,
                "ingress": {"enabled": True, "host": "grafana.example.com"},
            },
        )

        resources = builder.build_all("test", spec)
        configmap = [
            r
            for r in resources
            if hasattr(r, "kind")
            and r.kind == "ConfigMap"
            and "config" in r.metadata.name
        ][0]

        grafana_ini = configmap.data["grafana.ini"]
        # Should not contain auto-generated subpath configuration
        assert "# Subpath configuration (auto-generated for ingress)" not in grafana_ini


class TestGrafanaIngressTLS:
    """Tests for TLS configuration"""

    @pytest.fixture
    def builder(self):
        """Create GrafanaBuilder instance."""
        return GrafanaBuilder()

    def test_ingress_with_tls(self, builder):
        """Test ingress with TLS"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "grafana.example.com",
                    "tls": {"enabled": True, "secretName": "grafana-tls"},
                },
            },
        )

        resources = builder.build_all("test", spec)
        ingress = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        assert "tls" in ingress["spec"]
        assert ingress["spec"]["tls"][0]["secretName"] == "grafana-tls"
        assert ingress["spec"]["tls"][0]["hosts"] == ["grafana.example.com"]

    def test_ingress_without_tls_secret_name(self, builder):
        """Test ingress with TLS enabled but no secret name"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "grafana.example.com",
                    "tls": {"enabled": True, "secretName": None},
                },
            },
        )

        resources = builder.build_all("test", spec)
        ingress = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Should not have TLS section if secret name is missing
        assert "tls" not in ingress["spec"]


class TestGrafanaIngressLabels:
    """Tests for custom labels"""

    @pytest.fixture
    def builder(self):
        """Create GrafanaBuilder instance."""
        return GrafanaBuilder()

    def test_ingress_with_labels(self, builder):
        """Test ingress with custom labels"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "host": "grafana.example.com",
                    "labels": {"environment": "production", "monitoring": "enabled"},
                },
            },
        )

        resources = builder.build_all("test", spec)
        ingress = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]

        # Verify custom labels are present
        assert ingress["metadata"]["labels"]["environment"] == "production"
        assert ingress["metadata"]["labels"]["monitoring"] == "enabled"

        # Verify component label is added
        assert (
            ingress["metadata"]["labels"]["app.kubernetes.io/component"]
            == "grafana-ingress"
        )


class TestGrafanaIngressComplete:
    """Tests for complete configuration"""

    @pytest.fixture
    def builder(self):
        """Create GrafanaBuilder instance."""
        return GrafanaBuilder()

    def test_complete_ingress_configuration(self, builder):
        """Test with all options"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            grafana={
                "enabled": True,
                "ingress": {
                    "enabled": True,
                    "className": "nginx",
                    "host": "oculus.example.com",
                    "pathPrefix": "/grafana",
                    "pathType": "Prefix",
                    "tls": {"enabled": True, "secretName": "oculus-tls"},
                    "annotations": {"custom": "annotation"},
                    "labels": {"env": "production"},
                },
            },
        )

        resources = builder.build_all("test", spec)
        ingress = [
            r for r in resources if isinstance(r, dict) and r.get("kind") == "Ingress"
        ][0]
        configmap = [
            r
            for r in resources
            if hasattr(r, "kind")
            and r.kind == "ConfigMap"
            and "config" in r.metadata.name
        ][0]

        # Verify ingress
        assert ingress["spec"]["ingressClassName"] == "nginx"
        assert ingress["spec"]["rules"][0]["host"] == "oculus.example.com"
        assert "/grafana" in ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
        assert ingress["spec"]["tls"][0]["secretName"] == "oculus-tls"
        assert ingress["metadata"]["labels"]["env"] == "production"
        assert ingress["metadata"]["annotations"]["custom"] == "annotation"

        # Verify configmap has subpath config
        grafana_ini = configmap.data["grafana.ini"]
        assert "root_url = https://oculus.example.com/grafana" in grafana_ini
        assert "serve_from_sub_path = true" in grafana_ini

    def test_ingress_integrates_with_other_resources(self, builder):
        """Test that ingress generation doesn't break other resources"""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://minio:9000", "bucketName": "test"}},
            grafana={
                "enabled": True,
                "replicas": 2,
                "ingress": {"enabled": True, "host": "grafana.example.com"},
            },
        )

        resources = builder.build_all("test", spec)

        # Check that all expected resources are still generated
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
        has_configmap = any(
            hasattr(r, "kind") and r.kind == "ConfigMap" for r in resources
        )

        assert has_serviceaccount, "ServiceAccount should be generated"
        assert has_deployment, "Deployment should be generated"
        assert has_service, "Service should be generated"
        assert has_ingress, "Ingress should be generated"
        assert has_configmap, "ConfigMap should be generated"
