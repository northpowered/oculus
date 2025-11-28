"""Integration tests for builder ingress creation."""

import pytest
from unittest.mock import MagicMock
from kubernetes import client
from oculus_operator.builders.grafana_builder import GrafanaBuilder
from oculus_operator.builders.gateway_builder import GatewayBuilder


class TestGrafanaBuilderIngress:
    """Test GrafanaBuilder ingress creation."""
    
    @pytest.fixture
    def builder(self):
        """Create GrafanaBuilder instance."""
        return GrafanaBuilder()
    
    @pytest.fixture
    def mock_spec(self):
        """Create mock spec for testing."""
        spec = MagicMock()
        spec.grafana.enabled = True
        spec.grafana.ingress.enabled = True
        spec.grafana.ingress.host = "oculus.localhost"
        spec.grafana.ingress.path_prefix = "/grafana"
        spec.grafana.ingress.class_name = "traefik"
        spec.grafana.ingress.path_type = "Prefix"
        spec.grafana.ingress.annotations = {}
        spec.grafana.ingress.labels = {"env": "test"}
        spec.grafana.ingress.tls = None
        return spec
    
    def test_returns_v1ingress(self, builder, mock_spec):
        """Verify _build_ingress returns V1Ingress type."""
        result = builder._build_ingress("oculus-01", mock_spec)
        assert isinstance(result, client.V1Ingress)
    
    def test_ingress_name(self, builder, mock_spec):
        """Verify ingress name is correct."""
        result = builder._build_ingress("oculus-01", mock_spec)
        assert result.metadata.name == "grafana-ingress"
    
    def test_ingress_namespace(self, builder, mock_spec):
        """Verify ingress namespace is correct."""
        result = builder._build_ingress("oculus-01", mock_spec)
        assert result.metadata.namespace == "oculus-01"
    
    def test_returns_none_without_host(self, builder):
        """Verify None returned when host is not specified."""
        spec = MagicMock()
        spec.grafana.ingress.host = None
        
        result = builder._build_ingress("oculus-01", spec)
        assert result is None
    
    def test_ingress_class_name(self, builder, mock_spec):
        """Verify ingress class name is set correctly."""
        result = builder._build_ingress("oculus-01", mock_spec)
        assert result.spec.ingress_class_name == "traefik"
    
    def test_custom_labels_applied(self, builder, mock_spec):
        """Verify custom labels are applied."""
        result = builder._build_ingress("oculus-01", mock_spec)
        assert result.metadata.labels["env"] == "test"


class TestGatewayBuilderIngress:
    """Test GatewayBuilder ingress creation."""
    
    @pytest.fixture
    def builder(self):
        """Create GatewayBuilder instance."""
        return GatewayBuilder()
    
    @pytest.fixture
    def mock_spec(self):
        """Create mock spec for testing."""
        spec = MagicMock()
        spec.gateway.enabled = True
        spec.gateway.ingress.enabled = True
        spec.gateway.ingress.host = "oculus.localhost"
        spec.gateway.ingress.path_prefix = "/api"
        spec.gateway.ingress.class_name = "traefik"
        spec.gateway.ingress.path_type = "Prefix"
        spec.gateway.ingress.annotations = {"key": "value"}
        spec.gateway.ingress.labels = {}
        spec.gateway.ingress.tls = None
        return spec
    
    def test_returns_v1ingress(self, builder, mock_spec):
        """Verify _build_ingress returns V1Ingress type."""
        result = builder._build_ingress("oculus-01", mock_spec)
        assert isinstance(result, client.V1Ingress)
    
    def test_ingress_name(self, builder, mock_spec):
        """Verify ingress name includes 'oculus-' prefix."""
        result = builder._build_ingress("oculus-01", mock_spec)
        assert result.metadata.name == "oculus-gateway-ingress"
    
    def test_annotations_preserved(self, builder, mock_spec):
        """Verify custom annotations are preserved."""
        result = builder._build_ingress("oculus-01", mock_spec)
        assert result.metadata.annotations["key"] == "value"
    
    def test_path_prefix_applied(self, builder, mock_spec):
        """Verify path prefix is applied."""
        result = builder._build_ingress("oculus-01", mock_spec)
        path = result.spec.rules[0].http.paths[0].path
        assert path == "/api"
    
    def test_backend_service_name(self, builder, mock_spec):
        """Verify backend service name is correct."""
        result = builder._build_ingress("oculus-01", mock_spec)
        backend = result.spec.rules[0].http.paths[0].backend
        assert backend.service.name == "oculus-gateway"
    
    def test_returns_none_without_host(self, builder):
        """Verify None returned when host is not specified."""
        spec = MagicMock()
        spec.gateway.ingress.host = None
        
        result = builder._build_ingress("oculus-01", spec)
        assert result is None

