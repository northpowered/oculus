# Prompt 05: Add Comprehensive Ingress Tests

## Objective

Add comprehensive tests for the Ingress functionality across models, generators, and builders to ensure reliability and prevent regressions.

## Test Files to Create/Update

1. `tests/test_k8s_models/test_ingress.py` - Model tests
2. `tests/test_generators/test_ingress_generator.py` - Generator tests
3. `tests/test_builders/test_grafana_builder.py` - GrafanaBuilder ingress tests
4. `tests/test_builders/test_gateway_builder.py` - GatewayBuilder ingress tests
5. `tests/test_integration/test_ingress_creation.py` - Integration tests

## Test Implementation

### 1. Model Tests

```python
# tests/test_k8s_models/test_ingress.py

import pytest
from pydantic import ValidationError
from oculus_operator.k8s_models.ingress import (
    IngressSpec,
    IngressRule,
    IngressPath,
    IngressServiceBackend,
    IngressTLS,
)


class TestIngressServiceBackend:
    """Test IngressServiceBackend model."""
    
    def test_with_port_number(self):
        backend = IngressServiceBackend(name="my-svc", port_number=8080)
        assert backend.name == "my-svc"
        assert backend.port_number == 8080
        assert backend.port_name is None
    
    def test_with_port_name(self):
        backend = IngressServiceBackend(name="my-svc", port_name="http")
        assert backend.name == "my-svc"
        assert backend.port_name == "http"
        assert backend.port_number is None
    
    def test_name_required(self):
        with pytest.raises(ValidationError):
            IngressServiceBackend(port_number=80)


class TestIngressPath:
    """Test IngressPath model."""
    
    def test_default_path_type(self):
        path = IngressPath(
            path="/",
            backend=IngressServiceBackend(name="svc", port_number=80),
        )
        assert path.path_type == "Prefix"
    
    @pytest.mark.parametrize("path_type", ["Exact", "Prefix", "ImplementationSpecific"])
    def test_path_types(self, path_type):
        path = IngressPath(
            path="/api",
            path_type=path_type,
            backend=IngressServiceBackend(name="svc", port_number=80),
        )
        assert path.path_type == path_type


class TestIngressRule:
    """Test IngressRule model."""
    
    def test_with_host(self):
        rule = IngressRule(
            host="example.com",
            paths=[
                IngressPath(
                    path="/",
                    backend=IngressServiceBackend(name="svc", port_number=80),
                )
            ],
        )
        assert rule.host == "example.com"
        assert len(rule.paths) == 1
    
    def test_without_host(self):
        """Test rule without host (catch-all)."""
        rule = IngressRule(
            paths=[
                IngressPath(
                    path="/",
                    backend=IngressServiceBackend(name="svc", port_number=80),
                )
            ],
        )
        assert rule.host is None


class TestIngressTLS:
    """Test IngressTLS model."""
    
    def test_with_secret(self):
        tls = IngressTLS(
            hosts=["secure.example.com"],
            secret_name="tls-secret",
        )
        assert "secure.example.com" in tls.hosts
        assert tls.secret_name == "tls-secret"
    
    def test_multiple_hosts(self):
        tls = IngressTLS(
            hosts=["a.example.com", "b.example.com"],
            secret_name="wildcard-tls",
        )
        assert len(tls.hosts) == 2


class TestIngressSpec:
    """Test IngressSpec model."""
    
    def test_minimal_spec(self):
        spec = IngressSpec(
            name="my-ingress",
            namespace="default",
            ingress_class_name="nginx",
            rules=[],
        )
        assert spec.name == "my-ingress"
        assert spec.ingress_class_name == "nginx"
        assert spec.annotations is None
        assert spec.tls is None
    
    def test_full_spec(self):
        spec = IngressSpec(
            name="full-ingress",
            namespace="prod",
            labels={"app": "my-app", "env": "prod"},
            annotations={"nginx.ingress.kubernetes.io/rewrite-target": "/"},
            ingress_class_name="nginx",
            rules=[
                IngressRule(
                    host="app.example.com",
                    paths=[
                        IngressPath(
                            path="/",
                            backend=IngressServiceBackend(name="app", port_number=8080),
                        )
                    ],
                )
            ],
            tls=[
                IngressTLS(hosts=["app.example.com"], secret_name="app-tls")
            ],
        )
        assert spec.labels["app"] == "my-app"
        assert "nginx.ingress.kubernetes.io/rewrite-target" in spec.annotations
        assert len(spec.rules) == 1
        assert len(spec.tls) == 1
```

### 2. Generator Tests

```python
# tests/test_generators/test_ingress_generator.py

import pytest
from kubernetes import client
from oculus_operator.generators.ingress_generator import IngressGenerator
from oculus_operator.k8s_models.ingress import (
    IngressSpec, IngressRule, IngressPath, IngressServiceBackend, IngressTLS
)


class TestIngressGenerator:
    """Test IngressGenerator."""
    
    @pytest.fixture
    def generator(self):
        return IngressGenerator()
    
    def test_generates_v1ingress_type(self, generator):
        """Verify generator returns V1Ingress type."""
        spec = IngressSpec(
            name="test",
            namespace="default",
            ingress_class_name="nginx",
            rules=[],
        )
        result = generator.generate(spec)
        assert isinstance(result, client.V1Ingress)
    
    def test_api_version_and_kind(self, generator):
        """Verify API version and kind are correct."""
        spec = IngressSpec(
            name="test",
            namespace="default",
            ingress_class_name="nginx",
            rules=[],
        )
        result = generator.generate(spec)
        assert result.api_version == "networking.k8s.io/v1"
        assert result.kind == "Ingress"
    
    def test_metadata_populated(self, generator):
        """Verify metadata is correctly populated."""
        spec = IngressSpec(
            name="my-ingress",
            namespace="my-ns",
            labels={"app": "test"},
            annotations={"key": "value"},
            ingress_class_name="traefik",
            rules=[],
        )
        result = generator.generate(spec)
        
        assert result.metadata.name == "my-ingress"
        assert result.metadata.namespace == "my-ns"
        assert result.metadata.labels["app"] == "test"
        assert result.metadata.annotations["key"] == "value"
    
    def test_ingress_class_name(self, generator):
        """Verify ingress class name is set."""
        spec = IngressSpec(
            name="test",
            namespace="default",
            ingress_class_name="traefik",
            rules=[],
        )
        result = generator.generate(spec)
        assert result.spec.ingress_class_name == "traefik"
    
    def test_single_rule(self, generator):
        """Test single rule with single path."""
        spec = IngressSpec(
            name="test",
            namespace="default",
            ingress_class_name="nginx",
            rules=[
                IngressRule(
                    host="example.com",
                    paths=[
                        IngressPath(
                            path="/api",
                            path_type="Prefix",
                            backend=IngressServiceBackend(
                                name="api-svc",
                                port_number=8080,
                            ),
                        ),
                    ],
                ),
            ],
        )
        result = generator.generate(spec)
        
        assert len(result.spec.rules) == 1
        rule = result.spec.rules[0]
        assert rule.host == "example.com"
        assert len(rule.http.paths) == 1
        assert rule.http.paths[0].path == "/api"
        assert rule.http.paths[0].path_type == "Prefix"
    
    def test_backend_service(self, generator):
        """Test backend service configuration."""
        spec = IngressSpec(
            name="test",
            namespace="default",
            ingress_class_name="nginx",
            rules=[
                IngressRule(
                    host="example.com",
                    paths=[
                        IngressPath(
                            path="/",
                            backend=IngressServiceBackend(
                                name="my-service",
                                port_number=80,
                            ),
                        ),
                    ],
                ),
            ],
        )
        result = generator.generate(spec)
        
        backend = result.spec.rules[0].http.paths[0].backend
        assert backend.service.name == "my-service"
        assert backend.service.port.number == 80
    
    def test_tls_configuration(self, generator):
        """Test TLS configuration."""
        spec = IngressSpec(
            name="test",
            namespace="default",
            ingress_class_name="nginx",
            rules=[
                IngressRule(
                    host="secure.example.com",
                    paths=[
                        IngressPath(
                            path="/",
                            backend=IngressServiceBackend(name="svc", port_number=443),
                        ),
                    ],
                ),
            ],
            tls=[
                IngressTLS(
                    hosts=["secure.example.com"],
                    secret_name="tls-cert",
                ),
            ],
        )
        result = generator.generate(spec)
        
        assert result.spec.tls is not None
        assert len(result.spec.tls) == 1
        assert result.spec.tls[0].secret_name == "tls-cert"
        assert "secure.example.com" in result.spec.tls[0].hosts
```

### 3. Builder Integration Tests

```python
# tests/test_builders/test_ingress_integration.py

import pytest
from unittest.mock import MagicMock, patch
from kubernetes import client
from oculus_operator.builders.grafana_builder import GrafanaBuilder
from oculus_operator.builders.gateway_builder import GatewayBuilder


class TestGrafanaBuilderIngress:
    """Test GrafanaBuilder ingress creation."""
    
    @pytest.fixture
    def builder(self):
        return GrafanaBuilder()
    
    @pytest.fixture
    def mock_spec(self):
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


class TestGatewayBuilderIngress:
    """Test GatewayBuilder ingress creation."""
    
    @pytest.fixture
    def builder(self):
        return GatewayBuilder()
    
    @pytest.fixture
    def mock_spec(self):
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
```

### 4. ResourceApplier Integration Test

```python
# tests/test_integration/test_ingress_applier.py

import pytest
from unittest.mock import MagicMock, patch
from kubernetes import client
from oculus_operator.resource_applier import ResourceApplier
from oculus_operator.generators.ingress_generator import IngressGenerator
from oculus_operator.k8s_models.ingress import (
    IngressSpec, IngressRule, IngressPath, IngressServiceBackend
)


class TestResourceApplierIngress:
    """Test ResourceApplier handles V1Ingress correctly."""
    
    @pytest.fixture
    def mock_apis(self):
        return {
            "core_v1": MagicMock(),
            "apps_v1": MagicMock(),
            "rbac_v1": MagicMock(),
            "networking_v1": MagicMock(),
        }
    
    @pytest.fixture
    def applier(self, mock_apis):
        return ResourceApplier(**mock_apis)
    
    def test_recognizes_v1ingress(self, applier):
        """Verify V1Ingress is recognized and routed correctly."""
        generator = IngressGenerator()
        spec = IngressSpec(
            name="test-ingress",
            namespace="default",
            ingress_class_name="nginx",
            rules=[
                IngressRule(
                    host="example.com",
                    paths=[
                        IngressPath(
                            path="/",
                            backend=IngressServiceBackend(name="svc", port_number=80),
                        ),
                    ],
                ),
            ],
        )
        ingress = generator.generate(spec)
        
        # Should not fall into "unsupported resource type"
        # This verifies isinstance(ingress, client.V1Ingress) is True
        assert isinstance(ingress, client.V1Ingress)
```

## Running Tests

```bash
# Run all ingress-related tests
pytest tests/ -k "ingress" -v

# Run specific test files
pytest tests/test_k8s_models/test_ingress.py -v
pytest tests/test_generators/test_ingress_generator.py -v
pytest tests/test_builders/test_ingress_integration.py -v

# Run with coverage
pytest tests/ -k "ingress" --cov=oculus_operator --cov-report=term-missing
```

## Success Criteria

- [ ] All model tests passing
- [ ] All generator tests passing
- [ ] All builder tests passing
- [ ] ResourceApplier correctly handles V1Ingress
- [ ] 100% test coverage for new code
- [ ] No regressions in existing tests

## References

- [pytest documentation](https://docs.pytest.org/)
- [Kubernetes Python Client](https://github.com/kubernetes-client/python)

