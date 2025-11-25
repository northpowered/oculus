# Prompt 04: Grafana Ingress Builder Implementation

## Objective

Implement Ingress resource generation in the GrafanaBuilder class with support for subpath deployments, including automatic Grafana configuration for serving from a subpath.

## Context

The GrafanaBuilder is responsible for generating all Kubernetes resources for the Grafana component. We need to add:
1. Ingress resource generation
2. Special handling for subpath deployments (when pathPrefix is set)
3. Automatic Grafana configuration (root_url, serve_from_sub_path)
4. NGINX path rewriting annotations for subpath scenarios

## Files to Modify

1. `operator/oculus_operator/builders/grafana_builder.py`
2. `operator/tests/test_grafana_ingress.py` (new file)

## Requirements

### 1. Update GrafanaBuilder Class

**File**: `operator/oculus_operator/builders/grafana_builder.py`

#### Step 1: Update build() Method

Locate the `build()` method and add ingress generation:

```python
def build(self) -> List[Dict]:
    """
    Build all Kubernetes resources for the Grafana component.
    
    Returns:
        List of Kubernetes resource dictionaries
    """
    resources = []
    
    # Existing resources
    resources.append(self._build_deployment())
    resources.append(self._build_service())
    resources.append(self._build_configmap())
    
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

#### Step 2: Implement _build_ingress() Method

Add this new method with subpath handling:

```python
def _build_ingress(self) -> Optional[Dict]:
    """
    Build Kubernetes Ingress resource for Grafana.
    
    Handles both root path and subpath deployments. For subpath deployments:
    - Adds appropriate path rewriting annotations (NGINX-specific)
    - Uses regex pattern for proper path matching
    
    Returns:
        Ingress resource dictionary or None if host is not specified
    """
    # Validate configuration
    if not self.config.ingress.host:
        logger.warning(
            f"Grafana ingress enabled for '{self.name}' but no host specified. "
            "Skipping ingress creation. Please set 'grafana.ingress.host' in OculusPlatform spec."
        )
        return None
    
    # Determine path based on pathPrefix
    path = self.config.ingress.pathPrefix if self.config.ingress.pathPrefix else "/"
    
    # For NGINX with subpath, use regex pattern for proper path matching
    # Pattern: /grafana(/|$)(.*)
    # Matches: /grafana/ -> $2="", /grafana/dashboard -> $2="dashboard"
    if self.config.ingress.pathPrefix and self.config.ingress.className == "nginx":
        path = f"{self.config.ingress.pathPrefix}(/|$)(.*)"
        logger.debug(f"Using NGINX regex path pattern: {path}")
    
    # Build base ingress
    ingress = {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "Ingress",
        "metadata": {
            "name": f"{self.name}-ingress",
            "namespace": self.namespace,
            "labels": {
                **self._base_labels(),
                "app.kubernetes.io/component": "grafana-ingress",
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
                                            "number": 3000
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
    
    # Prepare annotations
    annotations = dict(self.config.ingress.annotations)
    
    # Add default path rewrite annotations for NGINX subpath deployment
    if self.config.ingress.pathPrefix and self.config.ingress.className == "nginx":
        # Only add if not already specified by user
        if "nginx.ingress.kubernetes.io/rewrite-target" not in annotations:
            annotations["nginx.ingress.kubernetes.io/rewrite-target"] = "/$2"
        
        if "nginx.ingress.kubernetes.io/configuration-snippet" not in annotations:
            # Redirect /grafana to /grafana/ for proper handling
            annotations["nginx.ingress.kubernetes.io/configuration-snippet"] = \
                f'rewrite ^({self.config.ingress.pathPrefix})$ $1/ redirect;'
        
        logger.info(
            f"Added NGINX path rewriting annotations for subpath: {self.config.ingress.pathPrefix}"
        )
    
    # Add annotations if any
    if annotations:
        ingress["metadata"]["annotations"] = annotations
    
    # Add TLS configuration if enabled
    if self.config.ingress.tls and self.config.ingress.tls.enabled:
        if not self.config.ingress.tls.secretName:
            logger.warning(
                f"Grafana ingress TLS enabled for '{self.name}' but no secretName specified. "
                "Ingress will be created without TLS configuration. "
                "Please set 'grafana.ingress.tls.secretName' in OculusPlatform spec."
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
        f"subpath={bool(self.config.ingress.pathPrefix)}, "
        f"tls={bool(self.config.ingress.tls and self.config.ingress.tls.enabled)}"
    )
    
    return ingress
```

#### Step 3: Update _build_configmap() Method

Modify the ConfigMap generation to include Grafana subpath configuration:

```python
def _build_configmap(self) -> Dict:
    """
    Build ConfigMap with Grafana configuration.
    
    If pathPrefix is configured in ingress, automatically adds:
    - GF_SERVER_ROOT_URL
    - GF_SERVER_SERVE_FROM_SUB_PATH
    
    Returns:
        ConfigMap resource dictionary
    """
    # Get base configmap (existing implementation)
    configmap = {
        "apiVersion": "v1",
        "kind": "ConfigMap",
        "metadata": {
            "name": f"{self.name}-config",
            "namespace": self.namespace,
            "labels": self._base_labels()
        },
        "data": {}
    }
    
    # Build grafana.ini content (existing logic or basic template)
    grafana_ini_sections = []
    
    # Add existing sections here (datasources, auth, etc.)
    # ...
    
    # ADD THIS BLOCK - Subpath configuration
    if self.config.ingress and self.config.ingress.pathPrefix:
        # Determine protocol
        protocol = "https" if (
            self.config.ingress.tls and 
            self.config.ingress.tls.enabled
        ) else "http"
        
        # Build root_url
        root_url = f"{protocol}://{self.config.ingress.host}{self.config.ingress.pathPrefix}"
        
        # Add server section for subpath
        server_section = f"""[server]
# Subpath configuration (auto-generated)
root_url = {root_url}
serve_from_sub_path = true
"""
        grafana_ini_sections.append(server_section)
        
        logger.info(
            f"Configured Grafana for subpath deployment: root_url={root_url}, "
            f"serve_from_sub_path=true"
        )
    
    # Combine all sections
    grafana_ini = "\n".join(grafana_ini_sections)
    configmap["data"]["grafana.ini"] = grafana_ini
    
    return configmap
```

**Note**: Adapt the above to fit your existing `_build_configmap()` implementation. The key is to add the `[server]` section when pathPrefix is configured.

### 2. Create Comprehensive Unit Tests

**File**: `operator/tests/test_grafana_ingress.py` (new file)

```python
"""Tests for Grafana Ingress resource generation"""
import pytest
from oculus_operator.builders.grafana_builder import GrafanaBuilder
from oculus_operator.models import (
    GrafanaConfig,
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
            bucketName="oculus"
        )
    )


class TestGrafanaIngressDisabled:
    """Tests for disabled ingress"""
    
    def test_no_ingress_when_disabled(self, storage_config):
        """Test that no ingress is created when disabled"""
        config = GrafanaConfig(
            ingress=IngressConfig(enabled=False)
        )
        builder = GrafanaBuilder(
            name="oculus-grafana",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress_resources = [r for r in resources if r.get("kind") == "Ingress"]
        
        assert len(ingress_resources) == 0


class TestGrafanaIngressRootPath:
    """Tests for root path deployment"""
    
    def test_ingress_root_path(self, storage_config):
        """Test ingress with root path (no pathPrefix)"""
        config = GrafanaConfig(
            ingress=IngressConfig(
                enabled=True,
                host="grafana.example.com",
                className="nginx"
            )
        )
        builder = GrafanaBuilder(
            name="oculus-grafana",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress_resources = [r for r in resources if r.get("kind") == "Ingress"]
        
        assert len(ingress_resources) == 1
        ingress = ingress_resources[0]
        
        # Verify structure
        assert ingress["apiVersion"] == "networking.k8s.io/v1"
        assert ingress["metadata"]["name"] == "oculus-grafana-ingress"
        
        # Verify path is root
        path = ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
        assert path == "/"
        
        # Verify backend
        backend = ingress["spec"]["rules"][0]["http"]["paths"][0]["backend"]
        assert backend["service"]["name"] == "oculus-grafana"
        assert backend["service"]["port"]["number"] == 3000


class TestGrafanaIngressSubpath:
    """Tests for subpath deployment"""
    
    def test_ingress_with_subpath_nginx(self, storage_config):
        """Test ingress with path prefix for NGINX"""
        config = GrafanaConfig(
            ingress=IngressConfig(
                enabled=True,
                host="example.com",
                pathPrefix="/grafana",
                className="nginx"
            )
        )
        builder = GrafanaBuilder(
            name="oculus-grafana",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress = [r for r in resources if r.get("kind") == "Ingress"][0]
        
        # Should use NGINX regex pattern
        path = ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
        assert path == "/grafana(/|$)(.*)"
        
        # Should have rewrite annotations
        annotations = ingress["metadata"]["annotations"]
        assert "nginx.ingress.kubernetes.io/rewrite-target" in annotations
        assert annotations["nginx.ingress.kubernetes.io/rewrite-target"] == "/$2"
        assert "nginx.ingress.kubernetes.io/configuration-snippet" in annotations
    
    def test_ingress_subpath_traefik(self, storage_config):
        """Test ingress with subpath for Traefik (no auto annotations)"""
        config = GrafanaConfig(
            ingress=IngressConfig(
                enabled=True,
                host="example.com",
                pathPrefix="/grafana",
                className="traefik"
            )
        )
        builder = GrafanaBuilder(
            name="oculus-grafana",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress = [r for r in resources if r.get("kind") == "Ingress"][0]
        
        # Should use plain path (not regex)
        path = ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
        assert path == "/grafana"
        
        # Should NOT have NGINX-specific annotations
        annotations = ingress["metadata"].get("annotations", {})
        assert "nginx.ingress.kubernetes.io/rewrite-target" not in annotations
    
    def test_subpath_respects_user_annotations(self, storage_config):
        """Test that user annotations are not overwritten"""
        custom_annotations = {
            "nginx.ingress.kubernetes.io/rewrite-target": "/custom/$2",
            "nginx.ingress.kubernetes.io/configuration-snippet": "custom snippet"
        }
        config = GrafanaConfig(
            ingress=IngressConfig(
                enabled=True,
                host="example.com",
                pathPrefix="/grafana",
                className="nginx",
                annotations=custom_annotations
            )
        )
        builder = GrafanaBuilder(
            name="oculus-grafana",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress = [r for r in resources if r.get("kind") == "Ingress"][0]
        
        # User annotations should be preserved
        annotations = ingress["metadata"]["annotations"]
        assert annotations["nginx.ingress.kubernetes.io/rewrite-target"] == "/custom/$2"
        assert annotations["nginx.ingress.kubernetes.io/configuration-snippet"] == "custom snippet"


class TestGrafanaConfigMapSubpath:
    """Tests for ConfigMap with subpath configuration"""
    
    def test_configmap_with_subpath_http(self, storage_config):
        """Test ConfigMap includes root_url for subpath (HTTP)"""
        config = GrafanaConfig(
            ingress=IngressConfig(
                enabled=True,
                host="example.com",
                pathPrefix="/grafana",
                tls=IngressTLSConfig(enabled=False)
            )
        )
        builder = GrafanaBuilder(
            name="oculus-grafana",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        configmap = [r for r in resources if r.get("kind") == "ConfigMap"][0]
        
        grafana_ini = configmap["data"]["grafana.ini"]
        assert "root_url = http://example.com/grafana" in grafana_ini
        assert "serve_from_sub_path = true" in grafana_ini
    
    def test_configmap_with_subpath_https(self, storage_config):
        """Test ConfigMap includes root_url for subpath (HTTPS)"""
        config = GrafanaConfig(
            ingress=IngressConfig(
                enabled=True,
                host="example.com",
                pathPrefix="/grafana",
                tls=IngressTLSConfig(enabled=True, secretName="tls-secret")
            )
        )
        builder = GrafanaBuilder(
            name="oculus-grafana",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        configmap = [r for r in resources if r.get("kind") == "ConfigMap"][0]
        
        grafana_ini = configmap["data"]["grafana.ini"]
        assert "root_url = https://example.com/grafana" in grafana_ini
        assert "serve_from_sub_path = true" in grafana_ini
    
    def test_configmap_without_subpath(self, storage_config):
        """Test ConfigMap without subpath config when no pathPrefix"""
        config = GrafanaConfig(
            ingress=IngressConfig(
                enabled=True,
                host="grafana.example.com"
            )
        )
        builder = GrafanaBuilder(
            name="oculus-grafana",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        configmap = [r for r in resources if r.get("kind") == "ConfigMap"][0]
        
        grafana_ini = configmap["data"]["grafana.ini"]
        # Should not contain subpath configuration
        assert "serve_from_sub_path" not in grafana_ini


class TestGrafanaIngressTLS:
    """Tests for TLS configuration"""
    
    def test_ingress_with_tls(self, storage_config):
        """Test ingress with TLS"""
        config = GrafanaConfig(
            ingress=IngressConfig(
                enabled=True,
                host="grafana.example.com",
                tls=IngressTLSConfig(enabled=True, secretName="grafana-tls")
            )
        )
        builder = GrafanaBuilder(
            name="oculus-grafana",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress = [r for r in resources if r.get("kind") == "Ingress"][0]
        
        assert "tls" in ingress["spec"]
        assert ingress["spec"]["tls"][0]["secretName"] == "grafana-tls"
        assert ingress["spec"]["tls"][0]["hosts"] == ["grafana.example.com"]


class TestGrafanaIngressComplete:
    """Tests for complete configuration"""
    
    def test_complete_ingress_configuration(self, storage_config):
        """Test with all options"""
        config = GrafanaConfig(
            ingress=IngressConfig(
                enabled=True,
                className="nginx",
                host="oculus.example.com",
                pathPrefix="/grafana",
                pathType="Prefix",
                tls=IngressTLSConfig(enabled=True, secretName="oculus-tls"),
                annotations={"custom": "annotation"},
                labels={"env": "production"}
            )
        )
        builder = GrafanaBuilder(
            name="oculus-grafana",
            namespace="oculus",
            config=config,
            storage_config=storage_config
        )
        
        resources = builder.build()
        ingress = [r for r in resources if r.get("kind") == "Ingress"][0]
        configmap = [r for r in resources if r.get("kind") == "ConfigMap"][0]
        
        # Verify ingress
        assert ingress["spec"]["ingressClassName"] == "nginx"
        assert ingress["spec"]["rules"][0]["host"] == "oculus.example.com"
        assert "/grafana" in ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
        assert ingress["spec"]["tls"][0]["secretName"] == "oculus-tls"
        assert ingress["metadata"]["labels"]["env"] == "production"
        
        # Verify configmap has subpath config
        grafana_ini = configmap["data"]["grafana.ini"]
        assert "root_url = https://oculus.example.com/grafana" in grafana_ini
        assert "serve_from_sub_path = true" in grafana_ini
```

## Validation Steps

1. **Run new tests**:
```bash
cd operator
pytest tests/test_grafana_ingress.py -v
```

2. **Run existing grafana tests** (if they exist):
```bash
pytest tests/test_grafana_builder.py -v
```

3. **Test subpath scenario manually**:
```python
from oculus_operator.builders.grafana_builder import GrafanaBuilder
from oculus_operator.models import GrafanaConfig, IngressConfig, StorageConfig, S3Config

storage = StorageConfig(s3=S3Config(endpoint="minio:9000", bucketName="test"))
grafana = GrafanaConfig(
    ingress=IngressConfig(
        enabled=True,
        host="test.local",
        pathPrefix="/grafana",
        className="nginx"
    )
)

builder = GrafanaBuilder("test-grafana", "oculus", grafana, storage)
resources = builder.build()

ingress = [r for r in resources if r["kind"] == "Ingress"][0]
configmap = [r for r in resources if r["kind"] == "ConfigMap"][0]

print("Ingress path:", ingress["spec"]["rules"][0]["http"]["paths"][0]["path"])
print("Annotations:", ingress["metadata"].get("annotations", {}))
print("\nGrafana config:\n", configmap["data"]["grafana.ini"])
```

## Expected Outcome

- `grafana_builder.py` updated with ingress generation
- Subpath deployment fully supported with automatic configuration
- NGINX path rewriting annotations added automatically
- Grafana ConfigMap includes root_url and serve_from_sub_path
- Comprehensive unit tests created
- All tests pass

## Grafana Subpath Documentation References

When implementing, consult official Grafana documentation:

- [Grafana Configuration - root_url](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/#root_url)
- [Grafana Configuration - serve_from_sub_path](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/#serve_from_sub_path)
- [Grafana Behind Reverse Proxy](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/#root_url)

## Next Steps

After completing this task:
1. Ensure all tests pass
2. Commit changes: `git commit -m "feat(grafana): Add Ingress resource generation with subpath support"`
3. Proceed to Prompt 05: Integration and Testing

