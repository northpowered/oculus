# Implementation Plan for Ingress Feature

## Overview

This document provides a detailed, step-by-step implementation plan for adding Ingress support to the Oculus platform for both Gateway and Grafana components.

## Prerequisites

- Existing Oculus operator codebase
- Gateway (Traefik) component already implemented
- Grafana component already implemented
- Understanding of Kubernetes Ingress resources
- Access to test environment with ingress controller

## Phase 1: CRD Updates

### Duration: 1-2 days

### Tasks

#### 1.1 Enhance Gateway Ingress Configuration
**File**: `helm/oculus-operator/templates/crd.yaml`

**Location**: `spec.properties.gateway.properties.ingress` (already exists around line 380)

**Changes**:
1. Add `pathPrefix` field
2. Add `pathType` field
3. Add `labels` field
4. Ensure `annotations` is properly defined

**Action Items**:
- [ ] Locate existing `gateway.ingress` section in CRD
- [ ] Add new fields according to CRD_SPEC.md
- [ ] Verify YAML syntax
- [ ] Test CRD validation with `kubectl apply --dry-run=client`

#### 1.2 Add Grafana Ingress Configuration
**File**: `helm/oculus-operator/templates/crd.yaml`

**Location**: After `spec.properties.grafana.properties.hpa` (around line 305)

**Changes**:
1. Create entire `ingress` section for Grafana
2. Include all fields: enabled, className, host, pathPrefix, pathType, tls, annotations, labels
3. Set appropriate defaults (enabled: false)

**Action Items**:
- [ ] Add complete `grafana.ingress` section
- [ ] Set default values appropriately
- [ ] Verify YAML indentation matches existing structure
- [ ] Test CRD validation

#### 1.3 Validate CRD Changes
**Commands**:
```bash
# Validate YAML syntax
yamllint helm/oculus-operator/templates/crd.yaml

# Validate CRD structure
kubectl apply --dry-run=client -f helm/oculus-operator/templates/crd.yaml

# If CRD already exists, validate update
kubectl apply --dry-run=server -f helm/oculus-operator/templates/crd.yaml
```

**Action Items**:
- [ ] Run validation commands
- [ ] Fix any syntax errors
- [ ] Verify all required fields are present
- [ ] Check default values

### Deliverables
- Updated CRD YAML with both ingress configurations
- Validation test results
- Commit: "feat(crd): Add ingress configuration for Gateway and Grafana"

---

## Phase 2: Pydantic Models Update

### Duration: 1-2 days

### Tasks

#### 2.1 Create Ingress Configuration Models
**File**: `operator/oculus_operator/models.py`

**New Classes**:

```python
class IngressTLSConfig(BaseModel):
    """TLS configuration for Kubernetes Ingress"""
    enabled: bool = True
    secretName: Optional[str] = Field(None, description="Name of TLS secret")
    
    class Config:
        extra = "forbid"


class IngressConfig(BaseModel):
    """Base Ingress configuration"""
    enabled: bool = True
    className: str = Field(default="nginx", description="Ingress class name")
    host: Optional[str] = Field(None, description="Ingress hostname")
    pathPrefix: str = Field(default="", description="Optional path prefix")
    pathType: Literal["Prefix", "Exact", "ImplementationSpecific"] = Field(
        default="Prefix", 
        description="Path type for Kubernetes Ingress"
    )
    tls: Optional[IngressTLSConfig] = None
    annotations: Dict[str, str] = Field(default_factory=dict)
    labels: Dict[str, str] = Field(default_factory=dict)
    
    class Config:
        extra = "forbid"
    
    @validator('pathPrefix')
    def validate_path_prefix(cls, v):
        if v and not v.startswith('/'):
            raise ValueError('pathPrefix must start with /')
        if v and v.endswith('/'):
            raise ValueError('pathPrefix must not end with /')
        return v
    
    @validator('host')
    def validate_host_if_enabled(cls, v, values):
        if values.get('enabled') and not v:
            raise ValueError('host is required when ingress is enabled')
        return v
```

**Action Items**:
- [ ] Add IngressTLSConfig class
- [ ] Add IngressConfig class with validators
- [ ] Add appropriate imports (Literal, Optional, Dict, etc.)
- [ ] Add docstrings
- [ ] Test model validation with pytest

#### 2.2 Update GatewayConfig Model
**File**: `operator/oculus_operator/models.py`

**Location**: Find existing `GatewayConfig` class

**Changes**:
```python
class GatewayConfig(BaseModel):
    enabled: bool = True
    replicas: int = 3
    version: str = "3.0"
    resources: Optional[ResourceConfig] = None
    hpa: Optional[HPAConfig] = None
    ingress: Optional[IngressConfig] = None  # ADD THIS LINE
    mtls: Optional[GatewayMTLSConfig] = None
    routing: Optional[GatewayRoutingConfig] = None
    service: Optional[GatewayServiceConfig] = None
    healthCheck: Optional[GatewayHealthCheckConfig] = None
```

**Action Items**:
- [ ] Locate GatewayConfig class
- [ ] Add `ingress: Optional[IngressConfig]` field
- [ ] Verify it doesn't break existing tests
- [ ] Update any type hints

#### 2.3 Update GrafanaConfig Model
**File**: `operator/oculus_operator/models.py`

**Location**: Find existing `GrafanaConfig` class

**Changes**:
```python
class GrafanaConfig(BaseModel):
    enabled: bool = True
    replicas: int = 2
    version: str = "10.2.0"
    resources: Optional[ResourceConfig] = None
    hpa: Optional[HPAConfig] = None
    ingress: Optional[IngressConfig] = None  # ADD THIS LINE
```

**Action Items**:
- [ ] Locate GrafanaConfig class
- [ ] Add `ingress: Optional[IngressConfig]` field
- [ ] Verify it doesn't break existing tests
- [ ] Update any type hints

#### 2.4 Test Model Validation

**Create test file**: `operator/tests/test_ingress_models.py`

```python
import pytest
from oculus_operator.models import IngressConfig, IngressTLSConfig


def test_ingress_config_valid():
    config = IngressConfig(
        enabled=True,
        host="gateway.example.com",
        className="nginx",
        pathPrefix="/api"
    )
    assert config.enabled is True
    assert config.host == "gateway.example.com"
    assert config.pathPrefix == "/api"


def test_ingress_config_path_validation():
    # Should raise error if path doesn't start with /
    with pytest.raises(ValueError):
        IngressConfig(host="test.com", pathPrefix="api")
    
    # Should raise error if path ends with /
    with pytest.raises(ValueError):
        IngressConfig(host="test.com", pathPrefix="/api/")


def test_ingress_config_requires_host_when_enabled():
    # Should raise error if enabled but no host
    with pytest.raises(ValueError):
        IngressConfig(enabled=True, host=None)
    
    # Should not raise error if disabled and no host
    config = IngressConfig(enabled=False, host=None)
    assert config.enabled is False


def test_ingress_tls_config():
    tls = IngressTLSConfig(enabled=True, secretName="my-tls-secret")
    assert tls.enabled is True
    assert tls.secretName == "my-tls-secret"
```

**Action Items**:
- [ ] Create test file
- [ ] Add comprehensive tests
- [ ] Run tests: `pytest operator/tests/test_ingress_models.py`
- [ ] Verify all tests pass

### Deliverables
- Updated models.py with ingress configuration classes
- Updated GatewayConfig and GrafanaConfig
- Comprehensive unit tests
- All tests passing
- Commit: "feat(models): Add Ingress configuration models"

---

## Phase 3: Gateway Ingress Builder

### Duration: 2-3 days

### Tasks

#### 3.1 Update GatewayBuilder Class
**File**: `operator/oculus_operator/builders/gateway_builder.py`

**Changes**:

##### 3.1.1 Update build() Method

Locate the `build()` method and add ingress generation:

```python
def build(self) -> List[Dict]:
    """Build all Gateway resources"""
    resources = []
    
    # Existing resources
    resources.append(self._build_deployment())
    resources.append(self._build_service())
    resources.append(self._build_configmap())
    resources.extend(self._build_rbac())
    
    # Add ingress if enabled
    if self.config.ingress and self.config.ingress.enabled:
        ingress = self._build_ingress()
        if ingress:
            resources.append(ingress)
    
    # HPA
    if self.config.hpa and self.config.hpa.enabled:
        resources.append(self._build_hpa())
    
    return resources
```

##### 3.1.2 Add _build_ingress() Method

Add new method to GatewayBuilder class:

```python
def _build_ingress(self) -> Optional[Dict]:
    """
    Build Kubernetes Ingress resource for Gateway.
    
    Returns:
        Ingress resource dict or None if host is not specified
    """
    if not self.config.ingress.host:
        logger.warning(
            f"Gateway ingress enabled for {self.name} but no host specified. "
            "Skipping ingress creation."
        )
        return None
    
    # Determine path
    path = self.config.ingress.pathPrefix or "/"
    
    # Build base ingress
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
    
    # Add TLS configuration
    if self.config.ingress.tls and self.config.ingress.tls.enabled:
        if not self.config.ingress.tls.secretName:
            logger.warning(
                f"Gateway ingress TLS enabled for {self.name} but no secretName specified. "
                "Ingress will be created without TLS."
            )
        else:
            ingress["spec"]["tls"] = [
                {
                    "hosts": [self.config.ingress.host],
                    "secretName": self.config.ingress.tls.secretName
                }
            ]
    
    logger.info(
        f"Built ingress for {self.name}: host={self.config.ingress.host}, "
        f"path={path}, class={self.config.ingress.className}"
    )
    
    return ingress
```

**Action Items**:
- [ ] Locate gateway_builder.py file
- [ ] Find build() method and add ingress check
- [ ] Add _build_ingress() method
- [ ] Add appropriate imports (Optional, logger, etc.)
- [ ] Test method with various configurations

#### 3.2 Create Unit Tests
**File**: `operator/tests/test_gateway_ingress.py`

Create comprehensive tests:

```python
import pytest
from oculus_operator.builders.gateway_builder import GatewayBuilder
from oculus_operator.models import GatewayConfig, IngressConfig, IngressTLSConfig


def test_gateway_ingress_disabled():
    """Test that ingress is not created when disabled"""
    config = GatewayConfig(
        ingress=IngressConfig(enabled=False)
    )
    builder = GatewayBuilder(
        name="oculus-gateway",
        namespace="oculus",
        config=config,
        storage_config=None
    )
    
    resources = builder.build()
    ingress_resources = [r for r in resources if r.get("kind") == "Ingress"]
    assert len(ingress_resources) == 0


def test_gateway_ingress_enabled_basic():
    """Test basic ingress creation"""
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
        storage_config=None
    )
    
    resources = builder.build()
    ingress_resources = [r for r in resources if r.get("kind") == "Ingress"]
    assert len(ingress_resources) == 1
    
    ingress = ingress_resources[0]
    assert ingress["apiVersion"] == "networking.k8s.io/v1"
    assert ingress["kind"] == "Ingress"
    assert ingress["metadata"]["name"] == "oculus-gateway-ingress"
    assert ingress["metadata"]["namespace"] == "oculus"
    assert ingress["spec"]["ingressClassName"] == "nginx"
    assert ingress["spec"]["rules"][0]["host"] == "gateway.example.com"


def test_gateway_ingress_with_tls():
    """Test ingress with TLS configuration"""
    config = GatewayConfig(
        ingress=IngressConfig(
            enabled=True,
            host="gateway.example.com",
            tls=IngressTLSConfig(
                enabled=True,
                secretName="gateway-tls"
            )
        )
    )
    builder = GatewayBuilder(
        name="oculus-gateway",
        namespace="oculus",
        config=config,
        storage_config=None
    )
    
    resources = builder.build()
    ingress = [r for r in resources if r.get("kind") == "Ingress"][0]
    
    assert "tls" in ingress["spec"]
    assert ingress["spec"]["tls"][0]["secretName"] == "gateway-tls"
    assert ingress["spec"]["tls"][0]["hosts"] == ["gateway.example.com"]


def test_gateway_ingress_with_annotations():
    """Test ingress with custom annotations"""
    config = GatewayConfig(
        ingress=IngressConfig(
            enabled=True,
            host="gateway.example.com",
            annotations={
                "nginx.ingress.kubernetes.io/proxy-body-size": "100m",
                "cert-manager.io/cluster-issuer": "letsencrypt-prod"
            }
        )
    )
    builder = GatewayBuilder(
        name="oculus-gateway",
        namespace="oculus",
        config=config,
        storage_config=None
    )
    
    resources = builder.build()
    ingress = [r for r in resources if r.get("kind") == "Ingress"][0]
    
    assert "annotations" in ingress["metadata"]
    assert ingress["metadata"]["annotations"]["nginx.ingress.kubernetes.io/proxy-body-size"] == "100m"


def test_gateway_ingress_with_path_prefix():
    """Test ingress with path prefix"""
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
        storage_config=None
    )
    
    resources = builder.build()
    ingress = [r for r in resources if r.get("kind") == "Ingress"][0]
    
    path = ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
    assert path == "/api"
```

**Action Items**:
- [ ] Create test file
- [ ] Implement all test cases
- [ ] Run tests: `pytest operator/tests/test_gateway_ingress.py -v`
- [ ] Verify all tests pass
- [ ] Add tests to CI/CD pipeline

### Deliverables
- Updated gateway_builder.py with ingress support
- Comprehensive unit tests
- All tests passing
- Commit: "feat(gateway): Add Ingress resource generation"

---

## Phase 4: Grafana Ingress Builder

### Duration: 2-3 days

### Tasks

#### 4.1 Update GrafanaBuilder Class
**File**: `operator/oculus_operator/builders/grafana_builder.py`

**Changes**:

##### 4.1.1 Update build() Method

```python
def build(self) -> List[Dict]:
    """Build all Grafana resources"""
    resources = []
    
    # Existing resources
    resources.append(self._build_deployment())
    resources.append(self._build_service())
    resources.append(self._build_configmap())
    
    # Add ingress if enabled
    if self.config.ingress and self.config.ingress.enabled:
        ingress = self._build_ingress()
        if ingress:
            resources.append(ingress)
    
    # HPA if enabled
    if self.config.hpa and self.config.hpa.enabled:
        resources.append(self._build_hpa())
    
    return resources
```

##### 4.1.2 Add _build_ingress() Method

```python
def _build_ingress(self) -> Optional[Dict]:
    """
    Build Kubernetes Ingress resource for Grafana.
    
    Handles both root path and subpath deployments.
    For subpath deployments, adds appropriate path rewriting annotations.
    
    Returns:
        Ingress resource dict or None if host is not specified
    """
    if not self.config.ingress.host:
        logger.warning(
            f"Grafana ingress enabled for {self.name} but no host specified. "
            "Skipping ingress creation."
        )
        return None
    
    # Determine path based on pathPrefix
    path = self.config.ingress.pathPrefix or "/"
    
    # For NGINX with subpath, use regex pattern for proper path matching
    if self.config.ingress.pathPrefix and self.config.ingress.className == "nginx":
        # Pattern: /grafana(/|$)(.*)
        # Captures: /grafana/ -> $2="", /grafana/dashboard -> $2="dashboard"
        path = f"{self.config.ingress.pathPrefix}(/|$)(.*)"
    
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
        if "nginx.ingress.kubernetes.io/rewrite-target" not in annotations:
            annotations["nginx.ingress.kubernetes.io/rewrite-target"] = "/$2"
        if "nginx.ingress.kubernetes.io/configuration-snippet" not in annotations:
            annotations["nginx.ingress.kubernetes.io/configuration-snippet"] = \
                f'rewrite ^({self.config.ingress.pathPrefix})$ $1/ redirect;'
        
        logger.info(
            f"Added NGINX path rewriting annotations for subpath: "
            f"{self.config.ingress.pathPrefix}"
        )
    
    # Add annotations if any
    if annotations:
        ingress["metadata"]["annotations"] = annotations
    
    # Add TLS configuration
    if self.config.ingress.tls and self.config.ingress.tls.enabled:
        if not self.config.ingress.tls.secretName:
            logger.warning(
                f"Grafana ingress TLS enabled for {self.name} but no secretName specified. "
                "Ingress will be created without TLS."
            )
        else:
            ingress["spec"]["tls"] = [
                {
                    "hosts": [self.config.ingress.host],
                    "secretName": self.config.ingress.tls.secretName
                }
            ]
    
    logger.info(
        f"Built ingress for {self.name}: host={self.config.ingress.host}, "
        f"path={path}, class={self.config.ingress.className}"
    )
    
    return ingress
```

##### 4.1.3 Update _build_configmap() Method

Modify to include Grafana subpath configuration when pathPrefix is set:

```python
def _build_configmap(self) -> Dict:
    """Build ConfigMap with Grafana configuration"""
    # Get existing configmap logic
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
    
    # Build grafana.ini content
    grafana_ini = self._build_grafana_ini()
    
    # Add subpath configuration if pathPrefix is set
    if self.config.ingress and self.config.ingress.pathPrefix:
        protocol = "https" if (self.config.ingress.tls and self.config.ingress.tls.enabled) else "http"
        root_url = f"{protocol}://{self.config.ingress.host}{self.config.ingress.pathPrefix}"
        
        grafana_ini += f"\n[server]\n"
        grafana_ini += f"root_url = {root_url}\n"
        grafana_ini += f"serve_from_sub_path = true\n"
        
        logger.info(
            f"Configured Grafana for subpath deployment: root_url={root_url}"
        )
    
    configmap["data"]["grafana.ini"] = grafana_ini
    
    return configmap
```

**Action Items**:
- [ ] Locate grafana_builder.py file
- [ ] Update build() method
- [ ] Add _build_ingress() method
- [ ] Modify _build_configmap() for subpath support
- [ ] Test with various configurations

#### 4.2 Create Unit Tests
**File**: `operator/tests/test_grafana_ingress.py`

```python
import pytest
from oculus_operator.builders.grafana_builder import GrafanaBuilder
from oculus_operator.models import GrafanaConfig, IngressConfig, IngressTLSConfig


def test_grafana_ingress_disabled():
    """Test that ingress is not created when disabled"""
    config = GrafanaConfig(
        ingress=IngressConfig(enabled=False)
    )
    builder = GrafanaBuilder(
        name="oculus-grafana",
        namespace="oculus",
        config=config,
        storage_config=None
    )
    
    resources = builder.build()
    ingress_resources = [r for r in resources if r.get("kind") == "Ingress"]
    assert len(ingress_resources) == 0


def test_grafana_ingress_enabled_root_path():
    """Test ingress creation with root path"""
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
        storage_config=None
    )
    
    resources = builder.build()
    ingress_resources = [r for r in resources if r.get("kind") == "Ingress"]
    assert len(ingress_resources) == 1
    
    ingress = ingress_resources[0]
    assert ingress["spec"]["rules"][0]["http"]["paths"][0]["path"] == "/"


def test_grafana_ingress_with_subpath():
    """Test ingress with path prefix (subpath deployment)"""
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
        storage_config=None
    )
    
    resources = builder.build()
    ingress = [r for r in resources if r.get("kind") == "Ingress"][0]
    
    # Should have regex pattern for NGINX
    path = ingress["spec"]["rules"][0]["http"]["paths"][0]["path"]
    assert path == "/grafana(/|$)(.*)"
    
    # Should have rewrite annotations
    annotations = ingress["metadata"]["annotations"]
    assert "nginx.ingress.kubernetes.io/rewrite-target" in annotations
    assert annotations["nginx.ingress.kubernetes.io/rewrite-target"] == "/$2"


def test_grafana_configmap_with_subpath():
    """Test that ConfigMap includes subpath configuration"""
    config = GrafanaConfig(
        ingress=IngressConfig(
            enabled=True,
            host="example.com",
            pathPrefix="/grafana",
            tls=IngressTLSConfig(enabled=True)
        )
    )
    builder = GrafanaBuilder(
        name="oculus-grafana",
        namespace="oculus",
        config=config,
        storage_config=None
    )
    
    resources = builder.build()
    configmap = [r for r in resources if r.get("kind") == "ConfigMap"][0]
    
    grafana_ini = configmap["data"]["grafana.ini"]
    assert "root_url = https://example.com/grafana" in grafana_ini
    assert "serve_from_sub_path = true" in grafana_ini
```

**Action Items**:
- [ ] Create test file
- [ ] Implement all test cases
- [ ] Run tests: `pytest operator/tests/test_grafana_ingress.py -v`
- [ ] Verify all tests pass

### Deliverables
- Updated grafana_builder.py with ingress support
- Grafana subpath configuration support
- Comprehensive unit tests
- All tests passing
- Commit: "feat(grafana): Add Ingress resource generation with subpath support"

---

## Phase 5: Integration and Testing

### Duration: 2-3 days

### Tasks

#### 5.1 Integration Testing
**File**: `operator/tests/test_ingress_integration.py`

Create end-to-end integration tests:

```python
def test_full_platform_with_ingresses():
    """Test complete platform deployment with both ingresses"""
    spec = {
        "namespace": "oculus",
        "gateway": {
            "enabled": True,
            "ingress": {
                "enabled": True,
                "host": "gateway.example.com",
                "className": "nginx",
                "tls": {
                    "enabled": True,
                    "secretName": "gateway-tls"
                }
            }
        },
        "grafana": {
            "enabled": True,
            "ingress": {
                "enabled": True,
                "host": "grafana.example.com",
                "className": "nginx",
                "pathPrefix": "/grafana",
                "tls": {
                    "enabled": True,
                    "secretName": "grafana-tls"
                }
            }
        }
    }
    
    platform = OculusPlatform(**spec)
    # Build all resources
    # Verify ingresses are created correctly
    # Test...
```

**Action Items**:
- [ ] Create integration test file
- [ ] Test full platform deployment
- [ ] Test enabling/disabling ingresses
- [ ] Test configuration updates
- [ ] Run full test suite

#### 5.2 Manual Testing with Real Cluster

**Prerequisites**:
- Test Kubernetes cluster
- NGINX ingress controller installed
- Test TLS certificates created

**Test Scenarios**:

1. **Gateway Ingress - Root Path**
```yaml
apiVersion: oculus.io/v1
kind: OculusPlatform
metadata:
  name: test-platform
spec:
  gateway:
    ingress:
      enabled: true
      host: gateway.test.local
      className: nginx
```

2. **Grafana Ingress - Root Path**
```yaml
spec:
  grafana:
    ingress:
      enabled: true
      host: grafana.test.local
      className: nginx
```

3. **Grafana Ingress - Subpath**
```yaml
spec:
  grafana:
    ingress:
      enabled: true
      host: test.local
      pathPrefix: /grafana
      className: nginx
```

4. **With TLS**
```bash
# Create test TLS secret
kubectl create secret tls gateway-tls \
  --cert=path/to/cert.pem \
  --key=path/to/key.pem \
  -n oculus
```

5. **With Annotations**
```yaml
spec:
  gateway:
    ingress:
      annotations:
        nginx.ingress.kubernetes.io/proxy-body-size: "100m"
        cert-manager.io/cluster-issuer: "selfsigned"
```

**Action Items**:
- [ ] Deploy NGINX ingress controller
- [ ] Create test TLS secrets
- [ ] Deploy OculusPlatform with gateway ingress
- [ ] Verify ingress is created
- [ ] Test accessing gateway through ingress
- [ ] Deploy with Grafana ingress (root path)
- [ ] Deploy with Grafana ingress (subpath)
- [ ] Verify Grafana UI loads correctly
- [ ] Test TLS configuration
- [ ] Test custom annotations
- [ ] Document any issues

#### 5.3 Update Existing Tests

Many existing tests may need updates:

**Action Items**:
- [ ] Run full test suite: `pytest operator/tests/`
- [ ] Fix any broken tests
- [ ] Update fixtures if needed
- [ ] Update test documentation

### Deliverables
- Integration tests
- Manual test results documentation
- All tests passing
- Commit: "test(ingress): Add comprehensive integration tests"

---

## Phase 6: Documentation

### Duration: 1-2 days

### Tasks

#### 6.1 Update Operator README
**File**: `operator/README.md`

Add section on Ingress configuration:

```markdown
### Ingress Configuration

The Oculus operator supports Kubernetes Ingress resources for external access to Gateway and Grafana components.

#### Gateway Ingress

Enable external access to the Oculus Gateway:

\`\`\`yaml
spec:
  gateway:
    ingress:
      enabled: true
      host: gateway.oculus.example.com
      className: nginx
      tls:
        enabled: true
        secretName: gateway-tls
\`\`\`

#### Grafana Ingress

Enable web access to Grafana:

\`\`\`yaml
spec:
  grafana:
    ingress:
      enabled: true
      host: grafana.oculus.example.com
      className: nginx
\`\`\`

For more details, see [Ingress Configuration Guide](docs/INGRESS_CONFIGURATION.md).
```

#### 6.2 Create Ingress Configuration Guide
**File**: `operator/docs/INGRESS_CONFIGURATION.md`

Create comprehensive guide covering:
- Overview
- Prerequisites
- Configuration options
- Examples for different ingress controllers
- TLS setup
- Subpath deployment
- Troubleshooting

#### 6.3 Update CRD Documentation
**File**: `helm/oculus-operator/README.md`

Update Helm chart documentation with ingress examples.

#### 6.4 Create Migration Guide
**File**: `operator/docs/INGRESS_MIGRATION.md`

Guide for users with existing manual ingress resources.

**Action Items**:
- [ ] Update operator README
- [ ] Create comprehensive ingress guide
- [ ] Add troubleshooting section
- [ ] Update Helm chart docs
- [ ] Create migration guide
- [ ] Review all documentation

### Deliverables
- Updated README
- Comprehensive ingress configuration guide
- Migration guide
- Updated Helm chart documentation
- Commit: "docs(ingress): Add comprehensive ingress documentation"

---

## Phase 7: Release

### Duration: 1 day

### Tasks

#### 7.1 Final Testing
- [ ] Run full test suite one more time
- [ ] Perform manual end-to-end test
- [ ] Test with both NGINX and Traefik
- [ ] Verify documentation accuracy

#### 7.2 Update Changelog
**File**: `operator/CHANGELOG.md`

```markdown
## [Version X.Y.0] - YYYY-MM-DD

### Added
- Kubernetes Ingress support for Gateway component
- Kubernetes Ingress support for Grafana component
- Path prefix support for subpath deployments
- Custom annotation and label injection for Ingress resources
- Automatic Grafana configuration for subpath deployments
- Support for multiple ingress controllers (NGINX, Traefik)

### Changed
- Enhanced GatewayBuilder with ingress generation
- Enhanced GrafanaBuilder with ingress generation
- Updated CRD with ingress configuration sections

### Documentation
- Added comprehensive Ingress Configuration Guide
- Added migration guide for existing deployments
- Updated examples with ingress configurations
```

#### 7.3 Create Release Notes
Document:
- New features
- Configuration examples
- Breaking changes (if any)
- Upgrade instructions

#### 7.4 Tag Release
```bash
git tag -a v1.x.0 -m "Add Ingress support for Gateway and Grafana"
git push origin v1.x.0
```

### Deliverables
- Updated CHANGELOG
- Release notes
- Tagged release
- Published documentation

---

## Success Criteria Checklist

- [ ] CRD updated with gateway and grafana ingress configurations
- [ ] Pydantic models created and validated
- [ ] GatewayBuilder generates ingress resources
- [ ] GrafanaBuilder generates ingress resources
- [ ] Grafana subpath deployment works correctly
- [ ] TLS configuration works
- [ ] Custom annotations and labels work
- [ ] Path prefix support works
- [ ] All unit tests pass
- [ ] Integration tests pass
- [ ] Manual testing successful
- [ ] Works with NGINX ingress controller
- [ ] Works with Traefik ingress controller
- [ ] Documentation complete
- [ ] Examples provided
- [ ] Migration guide created
- [ ] Code reviewed
- [ ] Release tagged

## Timeline

**Total Estimated Duration**: 15-18 days

- Phase 1: CRD Updates (1-2 days)
- Phase 2: Models Update (1-2 days)
- Phase 3: Gateway Ingress (2-3 days)
- Phase 4: Grafana Ingress (2-3 days)
- Phase 5: Integration Testing (2-3 days)
- Phase 6: Documentation (1-2 days)
- Phase 7: Release (1 day)
- Buffer: 3-4 days

## Risk Mitigation

### Potential Risks

1. **Ingress Controller Differences**
   - Different controllers have different annotation requirements
   - Mitigation: Test with multiple controllers, provide examples

2. **Path Rewriting Complexity**
   - Different approaches for different controllers
   - Mitigation: Handle NGINX explicitly, document others

3. **Grafana Subpath Issues**
   - Grafana configuration can be tricky with subpaths
   - Mitigation: Extensive testing, clear documentation

4. **TLS Certificate Management**
   - Users may have different cert management approaches
   - Mitigation: Support manual and cert-manager approaches

5. **Breaking Changes**
   - Changes might affect existing deployments
   - Mitigation: Ensure backward compatibility, provide migration guide

## Support Plan

After release:
- Monitor GitHub issues for ingress-related problems
- Provide support in community channels
- Create additional examples based on user feedback
- Update documentation based on common questions
- Consider additional ingress controllers if requested

