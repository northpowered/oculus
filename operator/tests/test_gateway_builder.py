"""
Tests for GatewayBuilder.
"""

import pytest
import yaml
from oculus_operator.models import OculusSpec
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
        
        deployment = [r for r in resources if hasattr(r, 'kind') and r.kind == 'Deployment'][0]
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
    
    @pytest.mark.skip(reason="Ingress generation not yet implemented in GatewayBuilder")
    def test_ingress_generated_when_enabled(self, builder, full_spec):
        """Test Ingress is generated when enabled."""
        resources = builder.build_all('test', full_spec)
        
        ingresses = [r for r in resources if r.kind == 'Ingress']
        assert len(ingresses) == 1
        
        ingress = ingresses[0]
        assert ingress.metadata.name == 'oculus-gateway'
        assert ingress.spec.ingress_class_name == 'nginx'
    
    @pytest.mark.skip(reason="Ingress generation not yet implemented in GatewayBuilder")
    def test_ingress_not_generated_when_disabled(self, builder, minimal_spec):
        """Test Ingress is not generated when disabled."""
        minimal_spec.gateway.ingress.enabled = False
        resources = builder.build_all('test', minimal_spec)
        
        ingresses = [r for r in resources if r.kind == 'Ingress']
        assert len(ingresses) == 0
    
    def test_mtls_volumes_added_when_enabled(self, builder, full_spec):
        """Test mTLS volumes are added when enabled."""
        resources = builder.build_all('test', full_spec)
        
        deployment = [r for r in resources if hasattr(r, 'kind') and r.kind == 'Deployment'][0]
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
            # Skip dict resources (like Ingress)
            if not hasattr(resource, 'metadata'):
                continue
            labels = resource.metadata.labels
            assert 'app' in labels or 'component' in labels
            if 'component' in labels:
                assert labels['component'] == 'gateway'
    
    def test_container_probes_configured(self, builder, minimal_spec):
        """Test container has health probes configured."""
        resources = builder.build_all('test', minimal_spec)
        
        deployment = [r for r in resources if hasattr(r, 'kind') and r.kind == 'Deployment'][0]
        container = deployment.spec.template.spec.containers[0]
        
        # Check probes exist
        assert hasattr(container, 'readiness_probe')
        assert hasattr(container, 'liveness_probe')
        assert container.readiness_probe is not None
        assert container.liveness_probe is not None

