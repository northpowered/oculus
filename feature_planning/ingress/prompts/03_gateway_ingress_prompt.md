# Prompt 03: Gateway Ingress Builder Implementation

## Objective

Implement Ingress resource generation in the GatewayBuilder class to create Kubernetes Ingress resources for external access to the Oculus Gateway (Traefik).

## Context

The GatewayBuilder is responsible for generating all Kubernetes resources for the gateway component. We need to add support for generating Ingress resources based on the configuration in the OculusPlatform CRD.

## Files to Modify

1. `operator/oculus_operator/builders/gateway_builder.py`
2. `operator/tests/test_gateway_ingress.py` (new file)

## Requirements

### 1. Update GatewayBuilder Class

**File**: `operator/oculus_operator/builders/gateway_builder.py`

#### Step 1: Add Imports (if not present)

```python
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)
```

#### Step 2: Update build() Method

Locate the `build()` method in the `GatewayBuilder` class and add ingress generation logic:

```python
def build(self) -> List[Dict]:
    """
    Build all Kubernetes resources for the Gateway component.
    
    Returns:
        List of Kubernetes resource dictionaries
    """
    resources = []
    
    # Existing resources
    resources.append(self._build_deployment())
    resources.append(self._build_service())
    resources.append(self._build_configmap())
    
    # RBAC resources (if they exist)
    if hasattr(self, '_build_rbac'):
        resources.extend(self._build_rbac())
    
    # ADD THIS BLOCK - Ingress resource
    if self.config.ingress and self.config.ingress.enabled:
        ingress = self._build_ingress()
        if ingress:
            resources.append(ingress)
    
    # HPA (if enabled)
    if self.config.hpa and self.config.hpa.enabled:
        resources.append(self._build_hpa())
    
    return resources
```

#### Step 3: Implement _build_ingress() Method

Add this new method to the `GatewayBuilder` class:

```python
def _build_ingress(self) -> Optional[Dict]:
    """
    Build Kubernetes Ingress resource for Gateway.
    
    Creates an Ingress resource to provide external access to the Gateway.
    Supports custom annotations, labels, TLS configuration, and path prefixes.
    
    Returns:
        Ingress resource dictionary or None if host is not specified
    """
    # Validate configuration
    if not self.config.ingress.host:
        logger.warning(
            f"Gateway ingress enabled for '{self.name}' but no host specified. "
            "Skipping ingress creation. Please set 'gateway.ingress.host' in OculusPlatform spec."
        )
        return None
    
    # Determine the path for the ingress
    path = self.config.ingress.pathPrefix if self.config.ingress.pathPrefix else "/"
    
    # Build the ingress resource
    ingress = {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "Ingress",
        "metadata": {
            "name": f"{self.name}-ingress",
            "namespace": self.namespace,
            "labels": {
                **self._base_labels(),
                "app.kubernetes.io/component": "gateway-ingress",
                **self.config.ingress.labels
            }
        },
        "spec": {
            "ingressClassName": self.config.ingress.className,
            "rules": [
                {
                    "host": self.config.ingress.host,
                    "http": {
                        "paths": [
                            {
                                "path": path,
                                "pathType": self.config.ingress.pathType,
                                "backend": {
                                    "service": {
                                        "name": self.name,
                                        "port": {
                                            "number": 80
                                        }
                                    }
                                }
                            }
                        ]
                    }
                }
            ]
        }
    }
    
    # Add annotations if provided
    if self.config.ingress.annotations:
        ingress["metadata"]["annotations"] = dict(self.config.ingress.annotations)
    
    # Add TLS configuration if enabled
    if self.config.ingress.tls and self.config.ingress.tls.enabled:
        if not self.config.ingress.tls.secretName:
            logger.warning(
                f"Gateway ingress TLS enabled for '{self.name}' but no secretName specified. "
                "Ingress will be created without TLS configuration. "
                "Please set 'gateway.ingress.tls.secretName' in OculusPlatform spec."
            )
        else:
            ingress["spec"]["tls"] = [
                {
                    "hosts": [self.config.ingress.host],
                    "secretName": self.config.ingress.tls.secretName
                }
            ]
    
    logger.info(
        f"Built Ingress resource for '{self.name}': "
        f"host={self.config.ingress.host}, path={path}, "
        f"class={self.config.ingress.className}, "
        f"tls={bool(self.config.ingress.tls and self.config.ingress.tls.enabled)}"
    )
    
    return ingress
```

### 2. Create Comprehensive Unit Tests

**File**: `operator/tests/test_gateway_ingress.py` (new file)

```python
"""Tests for Gateway Ingress resource generation"""
import pytest
from oculus_operator.builders.gateway_builder import GatewayBuilder
from oculus_operator.models import (
    GatewayConfig,
    IngressConfig,
    IngressTLSConfig,
    StorageConfig,
    S3Config
)


@pytest.fixture
def storage_config():
    """Basic storage configuration for tests"""
    return StorageConfig(
        backend="s3",
        s3=S3Config(
            endpoint="minio.oculus.svc:9000",
            bucketName="oculus",
            accessKeyId="test",
            secretAccessKey="test"
        )
    )


class TestGatewayIngressDisabled:
    """Tests for disabled ingress"""
    
    def test_no_ingress_when_disabled(self, storage_config):
        """Test that no ingress is created when disabled"""
        config = GatewayConfig(
            ingress=IngressConfig(enabled=False)
        )
        builder = GatewayBuilder(
            name="oculus-gateway",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress_resources = [r for r in resources if r.get("kind") == "Ingress"]
        
        assert len(ingress_resources) == 0
    
    def test_no_ingress_when_none(self, storage_config):
        """Test that no ingress is created when config is None"""
        config = GatewayConfig(ingress=None)
        builder = GatewayBuilder(
            name="oculus-gateway",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress_resources = [r for r in resources if r.get("kind") == "Ingress"]
        
        assert len(ingress_resources) == 0


class TestGatewayIngressBasic:
    """Tests for basic ingress configuration"""
    
    def test_ingress_created_when_enabled(self, storage_config):
        """Test that ingress is created when enabled with host"""
        config = GatewayConfig(
            ingress=IngressConfig(
                enabled=True,
                host="gateway.example.com",
                className="nginx"
            )
        )
        builder = GatewayBuilder(
            name="oculus-gateway",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress_resources = [r for r in resources if r.get("kind") == "Ingress"]
        
        assert len(ingress_resources) == 1
        ingress = ingress_resources[0]
        
        # Verify basic structure
        assert ingress["apiVersion"] == "networking.k8s.io/v1"
        assert ingress["kind"] == "Ingress"
        assert ingress["metadata"]["name"] == "oculus-gateway-ingress"
        assert ingress["metadata"]["namespace"] == "oculus"
        
        # Verify spec
        assert ingress["spec"]["ingressClassName"] == "nginx"
        assert len(ingress["spec"]["rules"]) == 1
        assert ingress["spec"]["rules"][0]["host"] == "gateway.example.com"
        
        # Verify path
        path_config = ingress["spec"]["rules"][0]["http"]["paths"][0]
        assert path_config["path"] == "/"
        assert path_config["pathType"] == "Prefix"
        
        # Verify backend
        backend = path_config["backend"]
        assert backend["service"]["name"] == "oculus-gateway"
        assert backend["service"]["port"]["number"] == 80
    
    def test_no_ingress_without_host(self, storage_config):
        """Test that ingress is not created when host is missing"""
        config = GatewayConfig(
            ingress=IngressConfig(enabled=True, host=None)
        )
        # This should work because validator only checks when creating IngressConfig
        # But builder should handle None host gracefully
        builder = GatewayBuilder(
            name="oculus-gateway",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress_resources = [r for r in resources if r.get("kind") == "Ingress"]
        
        # Should not create ingress without host
        assert len(ingress_resources) == 0


class TestGatewayIngressTLS:
    """Tests for TLS configuration"""
    
    def test_ingress_with_tls(self, storage_config):
        """Test ingress with TLS configuration"""
        config = GatewayConfig(
            ingress=IngressConfig(
                enabled=True,
                host="gateway.example.com",
                tls=IngressTLSConfig(
                    enabled=True,
                    secretName="gateway-tls-secret"
                )
            )
        )
        builder = GatewayBuilder(
            name="oculus-gateway",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress = [r for r in resources if r.get("kind") == "Ingress"][0]
        
        # Verify TLS configuration
        assert "tls" in ingress["spec"]
        assert len(ingress["spec"]["tls"]) == 1
        tls_config = ingress["spec"]["tls"][0]
        assert tls_config["secretName"] == "gateway-tls-secret"
        assert tls_config["hosts"] == ["gateway.example.com"]
    
    def test_ingress_without_tls_secret_name(self, storage_config):
        """Test ingress with TLS enabled but no secret name"""
        config = GatewayConfig(
            ingress=IngressConfig(
                enabled=True,
                host="gateway.example.com",
                tls=IngressTLSConfig(enabled=True, secretName=None)
            )
        )
        builder = GatewayBuilder(
            name="oculus-gateway",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress = [r for r in resources if r.get("kind") == "Ingress"][0]
        
        # Should not have TLS section if secret name is missing
        assert "tls" not in ingress["spec"]


class TestGatewayIngressAnnotations:
    """Tests for custom annotations"""
    
    def test_ingress_with_annotations(self, storage_config):
        """Test ingress with custom annotations"""
        annotations = {
            "nginx.ingress.kubernetes.io/proxy-body-size": "100m",
            "nginx.ingress.kubernetes.io/proxy-read-timeout": "300",
            "cert-manager.io/cluster-issuer": "letsencrypt-prod"
        }
        config = GatewayConfig(
            ingress=IngressConfig(
                enabled=True,
                host="gateway.example.com",
                annotations=annotations
            )
        )
        builder = GatewayBuilder(
            name="oculus-gateway",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress = [r for r in resources if r.get("kind") == "Ingress"][0]
        
        # Verify annotations
        assert "annotations" in ingress["metadata"]
        assert ingress["metadata"]["annotations"] == annotations


class TestGatewayIngressLabels:
    """Tests for custom labels"""
    
    def test_ingress_with_labels(self, storage_config):
        """Test ingress with custom labels"""
        custom_labels = {
            "environment": "production",
            "monitoring": "enabled"
        }
        config = GatewayConfig(
            ingress=IngressConfig(
                enabled=True,
                host="gateway.example.com",
                labels=custom_labels
            )
        )
        builder = GatewayBuilder(
            name="oculus-gateway",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress = [r for r in resources if r.get("kind") == "Ingress"][0]
        
        # Verify custom labels are present
        for key, value in custom_labels.items():
            assert ingress["metadata"]["labels"][key] == value
        
        # Verify component label is added
        assert ingress["metadata"]["labels"]["app.kubernetes.io/component"] == "gateway-ingress"


class TestGatewayIngressPathPrefix:
    """Tests for path prefix configuration"""
    
    def test_ingress_with_path_prefix(self, storage_config):
        """Test ingress with custom path prefix"""
        config = GatewayConfig(
            ingress=IngressConfig(
                enabled=True,
                host="example.com",
                pathPrefix="/api"
            )
        )
        builder = GatewayBuilder(
            name="oculus-gateway",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress = [r for r in resources if r.get("kind") == "Ingress"][0]
        
        # Verify path
        path = ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
        assert path == "/api"
    
    def test_ingress_with_different_path_type(self, storage_config):
        """Test ingress with Exact path type"""
        config = GatewayConfig(
            ingress=IngressConfig(
                enabled=True,
                host="gateway.example.com",
                pathType="Exact"
            )
        )
        builder = GatewayBuilder(
            name="oculus-gateway",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress = [r for r in resources if r.get("kind") == "Ingress"][0]
        
        # Verify pathType
        path_type = ingress["spec"]["rules"][0]["http"]["paths"][0]["pathType"]
        assert path_type == "Exact"


class TestGatewayIngressComplete:
    """Tests for complete ingress configuration"""
    
    def test_ingress_full_configuration(self, storage_config):
        """Test ingress with all options configured"""
        config = GatewayConfig(
            ingress=IngressConfig(
                enabled=True,
                className="traefik",
                host="gateway.oculus.example.com",
                pathPrefix="/gateway",
                pathType="Prefix",
                tls=IngressTLSConfig(
                    enabled=True,
                    secretName="gateway-tls"
                ),
                annotations={
                    "traefik.ingress.kubernetes.io/router.entrypoints": "websecure",
                    "traefik.ingress.kubernetes.io/router.tls": "true"
                },
                labels={
                    "app": "oculus",
                    "tier": "gateway"
                }
            )
        )
        builder = GatewayBuilder(
            name="oculus-gateway",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress = [r for r in resources if r.get("kind") == "Ingress"][0]
        
        # Verify all configurations
        assert ingress["spec"]["ingressClassName"] == "traefik"
        assert ingress["spec"]["rules"][0]["host"] == "gateway.oculus.example.com"
        assert ingress["spec"]["rules"][0]["http"]["paths"][0]["path"] == "/gateway"
        assert ingress["spec"]["rules"][0]["http"]["paths"][0]["pathType"] == "Prefix"
        assert ingress["spec"]["tls"][0]["secretName"] == "gateway-tls"
        assert len(ingress["metadata"]["annotations"]) == 2
        assert ingress["metadata"]["labels"]["app"] == "oculus"
```

## Validation Steps

1. **Run new tests**:
```bash
cd operator
pytest tests/test_gateway_ingress.py -v
```

2. **Run existing gateway tests**:
```bash
pytest tests/test_gateway_builder.py -v
```

3. **Test in isolation**:
```python
from oculus_operator.builders.gateway_builder import GatewayBuilder
from oculus_operator.models import GatewayConfig, IngressConfig, StorageConfig, S3Config

storage = StorageConfig(
    s3=S3Config(
        endpoint="minio:9000",
        bucketName="test"
    )
)

gateway = GatewayConfig(
    ingress=IngressConfig(
        enabled=True,
        host="test.local",
        className="nginx"
    )
)

builder = GatewayBuilder("test-gateway", "oculus", gateway, storage)
resources = builder.build()

ingress = [r for r in resources if r["kind"] == "Ingress"][0]
print(f"Ingress created: {ingress['metadata']['name']}")
print(f"Host: {ingress['spec']['rules'][0]['host']}")
```

4. **Check for regressions**:
```bash
pytest operator/tests/ -v
```

## Expected Outcome

- `gateway_builder.py` updated with ingress generation
- `_build_ingress()` method implemented
- `build()` method updated to call ingress generation
- Comprehensive unit tests created
- All tests pass (new and existing)
- No regression in existing gateway functionality
- Ingress resources generated correctly for various configurations

## Common Issues and Solutions

1. **Missing _base_labels() method**: Ensure the builder inherits from BaseComponentBuilder or implements this method
2. **Port number**: Gateway service typically exposes port 80, verify this matches your service configuration
3. **Logger not configured**: Add logger import and initialization
4. **Storage config required**: Some builders may require storage config in __init__, adjust fixture accordingly

## References

- [Kubernetes Ingress API](https://kubernetes.io/docs/reference/kubernetes-api/service-resources/ingress-v1/)
- [NGINX Ingress Annotations](https://kubernetes.github.io/ingress-nginx/user-guide/nginx-configuration/annotations/)
- [Traefik Kubernetes Ingress](https://doc.traefik.io/traefik/routing/providers/kubernetes-ingress/)

## Next Steps

After completing this task:
1. Ensure all tests pass
2. Commit changes: `git commit -m "feat(gateway): Add Ingress resource generation"`
3. Proceed to Prompt 04: Grafana Ingress Builder

