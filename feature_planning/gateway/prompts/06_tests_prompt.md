# Agent Prompt: Create Tests for Gateway Component

## Objective

Create comprehensive unit and integration tests for the gateway component to ensure reliability and maintainability.

## Context

The Oculus operator uses pytest for testing. Existing tests cover models, builders, handlers, and resource generation. Gateway tests should follow the same patterns and cover all gateway-specific functionality.

## Current State

- Test directory: `operator/tests/`
- Test configuration: `operator/tests/conftest.py`
- Existing test files: `test_models.py`, `test_handlers.py`, `test_*_builder.py`
- Test pattern: pytest with fixtures

## Task

Create test files for gateway functionality.

## Requirements

### 1. Create Test Files

Create the following test files:

#### `operator/tests/test_gateway_builder.py`
Tests for GatewayBuilder class

#### `operator/tests/test_gateway_config.py`
Tests for configuration templates

#### `operator/tests/test_gateway_integration.py`
Integration tests for gateway with other components

### 2. Test Coverage Areas

#### Unit Tests (test_gateway_builder.py)
- Resource generation (RBAC, ConfigMaps, Deployment, Services, Ingress)
- Configuration correctness
- Conditional resource creation (mTLS, rate limiting, etc.)
- Label and selector matching
- Volume mounts and configuration

#### Configuration Tests (test_gateway_config.py)
- Static configuration template rendering
- Dynamic configuration template rendering
- YAML validity
- Conditional sections
- Component-aware routing
- Namespace interpolation

#### Integration Tests (test_gateway_integration.py)
- Gateway integrates with ComponentBuilder
- Build order correctness
- Gateway enabled/disabled behavior
- Image manager integration
- End-to-end resource generation

### 3. Test Structure

Follow pytest patterns from existing tests:

```python
import pytest
from oculus_operator.models import OculusSpec
from oculus_operator.builders.gateway_builder import GatewayBuilder


class TestGatewayBuilder:
    """Test suite for GatewayBuilder."""
    
    @pytest.fixture
    def spec(self):
        """Create test OculusSpec."""
        return OculusSpec(
            namespace='test',
            storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
        )
    
    @pytest.fixture
    def builder(self):
        """Create GatewayBuilder instance."""
        return GatewayBuilder()
    
    def test_builder_initialization(self, builder):
        """Test builder initializes correctly."""
        assert builder.component_name == 'gateway'
        # ... more assertions
    
    def test_build_all_generates_resources(self, builder, spec):
        """Test build_all generates expected resources."""
        resources = builder.build_all('test', spec)
        assert len(resources) > 0
        # ... more assertions
```

## Implementation Details

### Test File 1: test_gateway_builder.py

```python
"""
Tests for GatewayBuilder.
"""

import pytest
import yaml
from oculus_operator.models import OculusSpec, GatewayConfig
from oculus_operator.builders.gateway_builder import GatewayBuilder


class TestGatewayBuilder:
    """Test suite for GatewayBuilder."""
    
    @pytest.fixture
    def minimal_spec(self):
        """Minimal OculusSpec for testing."""
        return OculusSpec(
            namespace='test',
            storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
        )
    
    @pytest.fixture
    def full_spec(self):
        """Full OculusSpec with all gateway options."""
        return OculusSpec(
            namespace='test',
            storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
            gateway={
                'enabled': True,
                'replicas': 5,
                'mtls': {
                    'enabled': True,
                    'caSecretName': 'test-ca',
                    'serverCertSecretName': 'test-cert'
                },
                'ingress': {
                    'enabled': True,
                    'className': 'nginx',
                    'host': 'test.example.com',
                    'tls': {'enabled': True, 'secretName': 'test-tls'}
                },
                'routing': {
                    'enableCompression': True,
                    'rateLimit': {
                        'enabled': True,
                        'average': 1000,
                        'burst': 500
                    }
                }
            }
        )
    
    @pytest.fixture
    def builder(self):
        """Create GatewayBuilder instance."""
        return GatewayBuilder()
    
    # Initialization Tests
    def test_builder_initialization(self, builder):
        """Test builder initializes correctly."""
        assert builder.component_name == 'gateway'
        assert hasattr(builder, 'configmap_gen')
        assert hasattr(builder, 'deployment_gen')
        assert hasattr(builder, 'service_gen')
    
    # Resource Generation Tests
    def test_build_all_with_enabled_gateway(self, builder, minimal_spec):
        """Test build_all generates resources when gateway enabled."""
        resources = builder.build_all('test', minimal_spec)
        assert len(resources) > 0
        
        # Check resource types
        kinds = [r.kind for r in resources]
        assert 'ServiceAccount' in kinds
        assert 'Role' in kinds
        assert 'RoleBinding' in kinds
        assert 'ConfigMap' in kinds
        assert 'Deployment' in kinds
        assert 'Service' in kinds
    
    def test_build_all_with_disabled_gateway(self, builder, minimal_spec):
        """Test build_all returns empty when gateway disabled."""
        minimal_spec.gateway.enabled = False
        resources = builder.build_all('test', minimal_spec)
        assert len(resources) == 0
    
    def test_rbac_resources_generated(self, builder, minimal_spec):
        """Test RBAC resources are generated correctly."""
        resources = builder.build_all('test', minimal_spec)
        
        sa = [r for r in resources if r.kind == 'ServiceAccount'][0]
        assert sa.metadata.name == 'oculus-gateway'
        assert sa.metadata.namespace == 'test'
        
        role = [r for r in resources if r.kind == 'Role'][0]
        assert role.metadata.name == 'oculus-gateway'
        
        rb = [r for r in resources if r.kind == 'RoleBinding'][0]
        assert rb.metadata.name == 'oculus-gateway'
    
    def test_configmaps_generated(self, builder, minimal_spec):
        """Test ConfigMaps are generated."""
        resources = builder.build_all('test', minimal_spec)
        
        configmaps = [r for r in resources if r.kind == 'ConfigMap']
        assert len(configmaps) == 2  # static and dynamic
        
        names = [cm.metadata.name for cm in configmaps]
        assert 'oculus-gateway-static-config' in names
        assert 'oculus-gateway-dynamic-config' in names
    
    def test_static_config_content(self, builder, minimal_spec):
        """Test static configuration content is valid."""
        resources = builder.build_all('test', minimal_spec)
        
        static_cm = [r for r in resources 
                     if r.kind == 'ConfigMap' 
                     and 'static' in r.metadata.name][0]
        
        config_yaml = static_cm.data.get('traefik.yaml')
        assert config_yaml is not None
        
        # Parse YAML to verify structure
        config = yaml.safe_load(config_yaml)
        assert 'entryPoints' in config
        assert 'providers' in config
        assert 'metrics' in config
    
    def test_dynamic_config_content(self, builder, minimal_spec):
        """Test dynamic configuration content is valid."""
        resources = builder.build_all('test', minimal_spec)
        
        dynamic_cm = [r for r in resources 
                      if r.kind == 'ConfigMap' 
                      and 'dynamic' in r.metadata.name][0]
        
        config_yaml = dynamic_cm.data.get('dynamic-config.yaml')
        assert config_yaml is not None
        
        # Parse YAML to verify structure
        config = yaml.safe_load(config_yaml)
        assert 'http' in config
        assert 'routers' in config['http']
        assert 'services' in config['http']
        assert 'middlewares' in config['http']
    
    def test_deployment_generated(self, builder, minimal_spec):
        """Test Deployment is generated correctly."""
        resources = builder.build_all('test', minimal_spec)
        
        deployment = [r for r in resources if r.kind == 'Deployment'][0]
        assert deployment.metadata.name == 'oculus-gateway'
        assert deployment.spec.replicas == 3  # default
        
        # Check container
        container = deployment.spec.template.spec.containers[0]
        assert container.name == 'traefik'
        assert len(container.ports) == 3  # web, websecure, metrics
    
    def test_deployment_with_custom_replicas(self, builder, full_spec):
        """Test Deployment uses custom replica count."""
        resources = builder.build_all('test', full_spec)
        
        deployment = [r for r in resources if r.kind == 'Deployment'][0]
        assert deployment.spec.replicas == 5
    
    def test_services_generated(self, builder, minimal_spec):
        """Test Services are generated."""
        resources = builder.build_all('test', minimal_spec)
        
        services = [r for r in resources if r.kind == 'Service']
        assert len(services) >= 2  # main and metrics
        
        names = [s.metadata.name for s in services]
        assert 'oculus-gateway' in names
        assert 'oculus-gateway-metrics' in names
    
    def test_main_service_ports(self, builder, minimal_spec):
        """Test main Service has correct ports."""
        resources = builder.build_all('test', minimal_spec)
        
        main_svc = [r for r in resources 
                    if r.kind == 'Service' 
                    and r.metadata.name == 'oculus-gateway'][0]
        
        ports = {p.name: (p.port, p.target_port) for p in main_svc.spec.ports}
        assert 'http' in ports
        assert 'https' in ports
        assert ports['http'] == (80, 8080)
        assert ports['https'] == (443, 8443)
    
    def test_ingress_generated_when_enabled(self, builder, full_spec):
        """Test Ingress is generated when enabled."""
        resources = builder.build_all('test', full_spec)
        
        ingresses = [r for r in resources if r.kind == 'Ingress']
        assert len(ingresses) == 1
        
        ingress = ingresses[0]
        assert ingress.metadata.name == 'oculus-gateway'
        assert ingress.spec.ingress_class_name == 'nginx'
    
    def test_ingress_not_generated_when_disabled(self, builder, minimal_spec):
        """Test Ingress is not generated when disabled."""
        minimal_spec.gateway.ingress.enabled = False
        resources = builder.build_all('test', minimal_spec)
        
        ingresses = [r for r in resources if r.kind == 'Ingress']
        assert len(ingresses) == 0
    
    def test_mtls_volumes_added_when_enabled(self, builder, full_spec):
        """Test mTLS volumes are added when enabled."""
        resources = builder.build_all('test', full_spec)
        
        deployment = [r for r in resources if r.kind == 'Deployment'][0]
        volume_names = [v.name for v in deployment.spec.template.spec.volumes]
        
        assert 'tls-certs' in volume_names
        
        # Check volume mounts
        container = deployment.spec.template.spec.containers[0]
        mount_names = [vm.name for vm in container.volume_mounts]
        assert 'tls-certs' in mount_names
    
    def test_labels_consistent(self, builder, minimal_spec):
        """Test all resources have consistent labels."""
        resources = builder.build_all('test', minimal_spec)
        
        for resource in resources:
            labels = resource.metadata.labels
            assert 'app' in labels or 'component' in labels
            if 'component' in labels:
                assert labels['component'] == 'gateway'
```

### Test File 2: test_gateway_config.py

```python
"""
Tests for gateway configuration templates.
"""

import pytest
import yaml
from oculus_operator.models import OculusSpec
from oculus_operator.templates.gateway_config import (
    TraefikStaticConfigTemplate,
    TraefikDynamicConfigTemplate
)


class TestStaticConfigTemplate:
    """Test static configuration template."""
    
    @pytest.fixture
    def template(self):
        """Create template instance."""
        return TraefikStaticConfigTemplate()
    
    @pytest.fixture
    def spec(self):
        """Create test spec."""
        return OculusSpec(
            namespace='test',
            storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
        )
    
    def test_template_renders(self, template, spec):
        """Test template renders without errors."""
        result = template.render('test', spec)
        assert result is not None
        assert len(result) > 0
    
    def test_output_is_valid_yaml(self, template, spec):
        """Test output is valid YAML."""
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        assert isinstance(config, dict)
    
    def test_entrypoints_present(self, template, spec):
        """Test entrypoints are defined."""
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        assert 'entryPoints' in config
        assert 'web' in config['entryPoints']
        assert 'websecure' in config['entryPoints']
        assert 'metrics' in config['entryPoints']
    
    def test_metrics_configured(self, template, spec):
        """Test metrics are configured."""
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        assert 'metrics' in config
        assert 'prometheus' in config['metrics']
    
    def test_access_log_when_enabled(self, template, spec):
        """Test access log is included when enabled."""
        spec.gateway.routing.enable_access_log = True
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        assert 'accessLog' in config
    
    def test_no_access_log_when_disabled(self, template, spec):
        """Test access log is not included when disabled."""
        spec.gateway.routing.enable_access_log = False
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        assert 'accessLog' not in config
    
    def test_tls_config_when_mtls_enabled(self, template, spec):
        """Test TLS config is included when mTLS enabled."""
        spec.gateway.mtls = {
            'enabled': True,
            'caSecretName': 'test-ca',
            'serverCertSecretName': 'test-cert'
        }
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        assert 'tls' in config
        assert 'options' in config['tls']


class TestDynamicConfigTemplate:
    """Test dynamic configuration template."""
    
    @pytest.fixture
    def template(self):
        """Create template instance."""
        return TraefikDynamicConfigTemplate()
    
    @pytest.fixture
    def spec(self):
        """Create test spec."""
        return OculusSpec(
            namespace='test',
            storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
        )
    
    def test_template_renders(self, template, spec):
        """Test template renders without errors."""
        result = template.render('test', spec)
        assert result is not None
        assert len(result) > 0
    
    def test_output_is_valid_yaml(self, template, spec):
        """Test output is valid YAML."""
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        assert isinstance(config, dict)
    
    def test_http_section_present(self, template, spec):
        """Test HTTP section is present."""
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        assert 'http' in config
        assert 'routers' in config['http']
        assert 'services' in config['http']
        assert 'middlewares' in config['http']
    
    def test_routers_for_enabled_components(self, template, spec):
        """Test routers are created for enabled components."""
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        routers = config['http']['routers']
        
        # Mimir enabled by default
        assert 'mimir-write' in routers
        assert 'mimir-query' in routers
        
        # Loki enabled by default
        assert 'loki-write' in routers
        assert 'loki-query' in routers
        
        # Tempo enabled by default
        assert 'tempo-write' in routers
        assert 'tempo-query' in routers
    
    def test_no_routers_for_disabled_components(self, template, spec):
        """Test no routers for disabled components."""
        spec.mimir.enabled = False
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        routers = config['http']['routers']
        
        # Mimir routers should not be present
        assert 'mimir-write' not in routers
        assert 'mimir-query' not in routers
    
    def test_services_have_health_checks(self, template, spec):
        """Test services have health checks configured."""
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        services = config['http']['services']
        
        for service_name, service_config in services.items():
            assert 'loadBalancer' in service_config
            assert 'healthCheck' in service_config['loadBalancer']
    
    def test_tenant_header_middleware(self, template, spec):
        """Test tenant header middleware is present."""
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        middlewares = config['http']['middlewares']
        assert 'tenant-header' in middlewares
    
    def test_compression_middleware_when_enabled(self, template, spec):
        """Test compression middleware when enabled."""
        spec.gateway.routing.enable_compression = True
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        middlewares = config['http']['middlewares']
        assert 'compression' in middlewares
    
    def test_rate_limit_middleware_when_enabled(self, template, spec):
        """Test rate limit middleware when enabled."""
        spec.gateway.routing.rate_limit = {
            'enabled': True,
            'average': 1000,
            'burst': 500
        }
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        middlewares = config['http']['middlewares']
        assert 'rate-limit' in middlewares
    
    def test_namespace_in_service_urls(self, template, spec):
        """Test namespace is used in service URLs."""
        result = template.render('test-namespace', spec)
        config = yaml.safe_load(result)
        
        services = config['http']['services']
        
        for service_name, service_config in services.items():
            servers = service_config['loadBalancer']['servers']
            for server in servers:
                assert 'test-namespace' in server['url']
```

### Test File 3: test_gateway_integration.py

```python
"""
Integration tests for gateway component.
"""

import pytest
from oculus_operator.models import OculusSpec
from oculus_operator.builders.component_builder import ComponentBuilder
from oculus_operator.image_manager import ImageManager


class TestGatewayIntegration:
    """Integration tests for gateway."""
    
    @pytest.fixture
    def spec(self):
        """Create test spec."""
        return OculusSpec(
            namespace='test',
            storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
        )
    
    @pytest.fixture
    def builder(self):
        """Create ComponentBuilder."""
        return ComponentBuilder()
    
    def test_gateway_in_component_builder(self, builder):
        """Test gateway is registered in ComponentBuilder."""
        assert 'gateway' in builder.builders
    
    def test_gateway_resources_included_in_build_all(self, builder, spec):
        """Test gateway resources are included in build_all."""
        resources = builder.build_all('test', spec)
        
        gateway_resources = [r for r in resources 
                            if 'gateway' in r.metadata.name.lower()]
        assert len(gateway_resources) > 0
    
    def test_gateway_built_last(self, builder, spec):
        """Test gateway is built after backend components."""
        resources = builder.build_all('test', spec)
        
        # Find indices of components
        mimir_idx = next(i for i, r in enumerate(resources) 
                        if 'mimir' in r.metadata.name.lower())
        gateway_idx = next(i for i, r in enumerate(resources) 
                          if 'gateway' in r.metadata.name.lower())
        
        assert gateway_idx > mimir_idx
    
    def test_image_manager_has_gateway(self):
        """Test ImageManager includes gateway image."""
        spec = OculusSpec(
            namespace='test',
            storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
        )
        
        image = ImageManager.get_image('gateway', spec)
        assert 'traefik' in image.lower()
    
    def test_gateway_version_from_spec(self):
        """Test gateway uses version from spec."""
        spec = OculusSpec(
            namespace='test',
            storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
            gateway={'version': '3.1'}
        )
        
        version = ImageManager.get_version('gateway', spec)
        assert version == '3.1'
    
    def test_gateway_disabled_no_resources(self, builder):
        """Test no gateway resources when disabled."""
        spec = OculusSpec(
            namespace='test',
            storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
            gateway={'enabled': False}
        )
        
        resources = builder.build_all('test', spec)
        gateway_resources = [r for r in resources 
                            if 'gateway' in r.metadata.name.lower()]
        
        assert len(gateway_resources) == 0
```

## Testing Commands

```bash
# Run all gateway tests
cd operator
pytest tests/test_gateway_*.py -v

# Run with coverage
pytest tests/test_gateway_*.py -v --cov=oculus_operator.builders.gateway_builder --cov=oculus_operator.templates.gateway_config

# Run specific test class
pytest tests/test_gateway_builder.py::TestGatewayBuilder -v

# Run specific test
pytest tests/test_gateway_builder.py::TestGatewayBuilder::test_build_all_with_enabled_gateway -v

# Run with output
pytest tests/test_gateway_*.py -v -s
```

## Validation Checklist

- [ ] All test files created
- [ ] Tests follow existing patterns
- [ ] Fixtures used appropriately
- [ ] All major functionality covered
- [ ] Edge cases tested
- [ ] Integration tests verify component interaction
- [ ] All tests pass
- [ ] No test warnings
- [ ] Coverage > 80%

## Expected Output

```
tests/test_gateway_builder.py .................... PASSED
tests/test_gateway_config.py ................. PASSED
tests/test_gateway_integration.py ....... PASSED

======================== 45 passed in 2.34s ========================
```

## Next Steps

1. Run tests to verify all pass
2. Fix any failing tests
3. Add more edge case tests if needed
4. Proceed to: `07_documentation_prompt.md`

## References

- Existing tests: `operator/tests/test_mimir_builder.py`
- Test fixtures: `operator/tests/conftest.py`
- Pytest docs: https://docs.pytest.org/

