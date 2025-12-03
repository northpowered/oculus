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
    
    def test_tls_config_when_mtls_enabled(self, template):
        """Test TLS config is included when mTLS enabled."""
        # Create a new spec with mTLS enabled
        spec = OculusSpec(
            namespace='test',
            storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
            gateway={
                'mtls': {
                    'enabled': True,
                    'caSecretName': 'test-ca',
                    'serverCertSecretName': 'test-cert'
                }
            }
        )
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        assert 'tls' in config
        assert 'options' in config['tls']
    
    def test_file_provider_configured(self, template, spec):
        """Test file provider is configured for dynamic config."""
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        assert 'providers' in config
        assert 'file' in config['providers']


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
        assert 'metrics-write' in routers
        assert 'metrics-query' in routers
        
        # Loki enabled by default
        assert 'logs-write' in routers
        assert 'logs-query' in routers
        
        # Tempo enabled by default
        assert 'traces-write' in routers
        assert 'traces-query' in routers
    
    def test_no_routers_for_disabled_components(self, template, spec):
        """Test no routers for disabled components."""
        spec.mimir.enabled = False
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        routers = config['http']['routers']
        
        # Mimir routers should not be present
        assert 'metrics-write' not in routers
        assert 'metrics-query' not in routers
    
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
    
    def test_rate_limit_middleware_when_enabled(self, template):
        """Test rate limit middleware when enabled."""
        # Create a new spec with rate limiting enabled
        spec = OculusSpec(
            namespace='test',
            storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
            gateway={
                'routing': {
                    'rateLimit': {
                        'enabled': True,
                        'average': 1000,
                        'burst': 500
                    }
                }
            }
        )
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        middlewares = config['http']['middlewares']
        assert 'rate-limit' in middlewares
    
    def test_cors_middleware_when_enabled(self, template):
        """Test CORS middleware when enabled."""
        # Create a new spec with CORS enabled
        spec = OculusSpec(
            namespace='test',
            storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
            gateway={
                'routing': {
                    'cors': {
                        'enabled': True,
                        'allowedOrigins': ['*'],
                        'allowedMethods': ['GET', 'POST'],
                        'allowedHeaders': ['*']
                    }
                }
            }
        )
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        middlewares = config['http']['middlewares']
        assert 'cors' in middlewares
    
    def test_namespace_in_service_urls(self, template, spec):
        """Test namespace is used in service URLs."""
        result = template.render('test-namespace', spec)
        config = yaml.safe_load(result)
        
        services = config['http']['services']
        
        for service_name, service_config in services.items():
            servers = service_config['loadBalancer']['servers']
            for server in servers:
                assert 'test-namespace' in server['url']
    
    def test_strip_prefix_middleware(self, template, spec):
        """Test strip-prefix middleware is configured."""
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        middlewares = config['http']['middlewares']
        # Should have strip-prefix-{component} middlewares for each component
        assert any('strip-prefix' in mw for mw in middlewares.keys())
    
    def test_router_rules_include_path_prefix(self, template, spec):
        """Test router rules include PathPrefix."""
        result = template.render('test', spec)
        config = yaml.safe_load(result)
        
        routers = config['http']['routers']
        
        for router_name, router_config in routers.items():
            assert 'rule' in router_config
            assert 'PathPrefix' in router_config['rule']

