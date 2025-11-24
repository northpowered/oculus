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
                            if 'oculus-gateway' in r.metadata.name]
        assert len(gateway_resources) > 0
    
    def test_gateway_built_last(self, builder, spec):
        """Test gateway is built after backend components."""
        resources = builder.build_all('test', spec)
        
        # Find indices of components
        # Use specific names to avoid confusion with mimir-store-gateway
        mimir_distributor_idx = next((i for i, r in enumerate(resources) 
                                     if 'mimir-distributor' in r.metadata.name), -1)
        gateway_idx = next((i for i, r in enumerate(resources) 
                          if 'oculus-gateway' in r.metadata.name), -1)
        
        # Gateway should come after mimir components
        if mimir_distributor_idx != -1 and gateway_idx != -1:
            assert gateway_idx > mimir_distributor_idx
    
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
                            if 'oculus-gateway' in r.metadata.name]
        
        assert len(gateway_resources) == 0
    
    def test_gateway_default_version(self):
        """Test gateway uses default version when not specified."""
        spec = OculusSpec(
            namespace='test',
            storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
        )
        
        version = ImageManager.get_version('gateway', spec)
        assert version == '3.0'  # Default version
    
    def test_gateway_resources_have_correct_namespace(self, builder):
        """Test gateway resources use the correct namespace."""
        spec = OculusSpec(
            namespace='custom-namespace',
            storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
        )
        
        resources = builder.build_all('custom-namespace', spec)
        gateway_resources = [r for r in resources 
                            if 'oculus-gateway' in r.metadata.name]
        
        for resource in gateway_resources:
            assert resource.metadata.namespace == 'custom-namespace'
    
    def test_all_images_include_gateway(self):
        """Test get_all_images includes gateway when enabled."""
        spec = OculusSpec(
            namespace='test',
            storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
        )
        
        all_images = ImageManager.get_all_images(spec)
        
        # get_all_images returns a dict, check if 'gateway' key exists
        assert 'gateway' in all_images
        assert 'traefik' in all_images['gateway'].lower()
    
    def test_gateway_not_in_images_when_disabled(self):
        """Test get_all_images excludes gateway when disabled."""
        spec = OculusSpec(
            namespace='test',
            storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
            gateway={'enabled': False}
        )
        
        all_images = ImageManager.get_all_images(spec)
        
        # Check that gateway key is not in the dict
        assert 'gateway' not in all_images

