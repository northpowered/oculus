# Prompt 02: Pydantic Models Update for Ingress

## Objective

Create Pydantic models for Ingress configuration and update existing Gateway and Grafana models to include ingress support.

## Context

The CRD now includes ingress configuration for both Gateway and Grafana. We need to create corresponding Pydantic models that will be used by the operator to parse and validate OculusPlatform resources.

## Files to Modify

1. `operator/oculus_operator/models.py`
2. `operator/tests/test_ingress_models.py` (new file)

## Requirements

### 1. Add New Model Classes

**File**: `operator/oculus_operator/models.py`

#### Add Required Imports

Ensure these imports are present:
```python
from typing import Dict, Optional, Literal
from pydantic import BaseModel, Field, validator
```

#### Create IngressTLSConfig Class

Add this new class:

```python
class IngressTLSConfig(BaseModel):
    """TLS configuration for Kubernetes Ingress"""
    enabled: bool = Field(default=True, description="Enable TLS for Ingress")
    secretName: Optional[str] = Field(
        default=None,
        description="Name of Kubernetes secret containing TLS certificate and key"
    )
    
    class Config:
        extra = "forbid"
```

#### Create IngressConfig Class

Add this new class with validators:

```python
class IngressConfig(BaseModel):
    """Kubernetes Ingress configuration for external access"""
    enabled: bool = Field(default=True, description="Enable Ingress resource creation")
    className: str = Field(
        default="nginx",
        description="Ingress class name (e.g., 'nginx', 'traefik', 'haproxy')"
    )
    host: Optional[str] = Field(
        default=None,
        description="Hostname for Ingress rule (e.g., 'oculus.example.com')"
    )
    pathPrefix: str = Field(
        default="",
        description="Optional path prefix for Ingress (e.g., '/api', '/grafana')"
    )
    pathType: Literal["Prefix", "Exact", "ImplementationSpecific"] = Field(
        default="Prefix",
        description="Path matching type for Kubernetes Ingress"
    )
    tls: Optional[IngressTLSConfig] = Field(
        default=None,
        description="TLS configuration"
    )
    annotations: Dict[str, str] = Field(
        default_factory=dict,
        description="Additional annotations for Ingress resource"
    )
    labels: Dict[str, str] = Field(
        default_factory=dict,
        description="Additional labels for Ingress resource"
    )
    
    class Config:
        extra = "forbid"
    
    @validator('pathPrefix')
    def validate_path_prefix(cls, v):
        """Validate path prefix format"""
        if v:
            if not v.startswith('/'):
                raise ValueError('pathPrefix must start with "/" if provided')
            if v.endswith('/'):
                raise ValueError('pathPrefix must not end with "/"')
        return v
    
    @validator('host')
    def validate_host_when_enabled(cls, v, values):
        """Require host when ingress is enabled"""
        if values.get('enabled', False) and not v:
            raise ValueError('host is required when ingress is enabled')
        return v
```

### 2. Update Existing Models

#### Update GatewayConfig

**Location**: Find the existing `GatewayConfig` class in `models.py`

**Add this field**:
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
    # ... other existing fields
```

#### Update GrafanaConfig

**Location**: Find the existing `GrafanaConfig` class in `models.py`

**Add this field**:
```python
class GrafanaConfig(BaseModel):
    enabled: bool = True
    replicas: int = 2
    version: str = "10.2.0"
    resources: Optional[ResourceConfig] = None
    hpa: Optional[HPAConfig] = None
    ingress: Optional[IngressConfig] = None  # ADD THIS LINE
    # ... other existing fields
```

### 3. Create Unit Tests

**File**: `operator/tests/test_ingress_models.py` (new file)

Create comprehensive tests:

```python
"""Tests for Ingress configuration models"""
import pytest
from pydantic import ValidationError
from oculus_operator.models import IngressConfig, IngressTLSConfig


class TestIngressTLSConfig:
    """Tests for IngressTLSConfig model"""
    
    def test_default_values(self):
        """Test default values"""
        tls = IngressTLSConfig()
        assert tls.enabled is True
        assert tls.secretName is None
    
    def test_with_secret_name(self):
        """Test with secret name"""
        tls = IngressTLSConfig(enabled=True, secretName="my-tls-secret")
        assert tls.enabled is True
        assert tls.secretName == "my-tls-secret"
    
    def test_disabled(self):
        """Test disabled TLS"""
        tls = IngressTLSConfig(enabled=False)
        assert tls.enabled is False


class TestIngressConfig:
    """Tests for IngressConfig model"""
    
    def test_default_values(self):
        """Test default values"""
        # Should raise error because host is required when enabled
        with pytest.raises(ValidationError):
            IngressConfig()
    
    def test_valid_config(self):
        """Test valid configuration"""
        config = IngressConfig(
            enabled=True,
            host="gateway.example.com",
            className="nginx",
            pathPrefix="/api"
        )
        assert config.enabled is True
        assert config.host == "gateway.example.com"
        assert config.className == "nginx"
        assert config.pathPrefix == "/api"
        assert config.pathType == "Prefix"
        assert config.annotations == {}
        assert config.labels == {}
    
    def test_disabled_without_host(self):
        """Test that disabled ingress doesn't require host"""
        config = IngressConfig(enabled=False)
        assert config.enabled is False
        assert config.host is None
    
    def test_path_prefix_validation_no_leading_slash(self):
        """Test path prefix must start with /"""
        with pytest.raises(ValidationError, match="must start with"):
            IngressConfig(
                enabled=True,
                host="test.com",
                pathPrefix="api"
            )
    
    def test_path_prefix_validation_trailing_slash(self):
        """Test path prefix must not end with /"""
        with pytest.raises(ValidationError, match="must not end with"):
            IngressConfig(
                enabled=True,
                host="test.com",
                pathPrefix="/api/"
            )
    
    def test_valid_path_prefix(self):
        """Test valid path prefixes"""
        config = IngressConfig(
            enabled=True,
            host="test.com",
            pathPrefix="/api"
        )
        assert config.pathPrefix == "/api"
        
        config = IngressConfig(
            enabled=True,
            host="test.com",
            pathPrefix="/api/v1"
        )
        assert config.pathPrefix == "/api/v1"
    
    def test_empty_path_prefix(self):
        """Test empty path prefix is valid"""
        config = IngressConfig(
            enabled=True,
            host="test.com",
            pathPrefix=""
        )
        assert config.pathPrefix == ""
    
    def test_with_tls(self):
        """Test with TLS configuration"""
        config = IngressConfig(
            enabled=True,
            host="test.com",
            tls=IngressTLSConfig(enabled=True, secretName="my-tls")
        )
        assert config.tls is not None
        assert config.tls.enabled is True
        assert config.tls.secretName == "my-tls"
    
    def test_with_annotations(self):
        """Test with custom annotations"""
        annotations = {
            "nginx.ingress.kubernetes.io/proxy-body-size": "100m",
            "cert-manager.io/cluster-issuer": "letsencrypt-prod"
        }
        config = IngressConfig(
            enabled=True,
            host="test.com",
            annotations=annotations
        )
        assert config.annotations == annotations
    
    def test_with_labels(self):
        """Test with custom labels"""
        labels = {
            "app.kubernetes.io/component": "ingress",
            "monitoring": "enabled"
        }
        config = IngressConfig(
            enabled=True,
            host="test.com",
            labels=labels
        )
        assert config.labels == labels
    
    def test_path_type_values(self):
        """Test pathType accepts valid values"""
        for path_type in ["Prefix", "Exact", "ImplementationSpecific"]:
            config = IngressConfig(
                enabled=True,
                host="test.com",
                pathType=path_type
            )
            assert config.pathType == path_type
    
    def test_invalid_path_type(self):
        """Test invalid pathType is rejected"""
        with pytest.raises(ValidationError):
            IngressConfig(
                enabled=True,
                host="test.com",
                pathType="Invalid"
            )
    
    def test_host_required_when_enabled(self):
        """Test host is required when enabled"""
        with pytest.raises(ValidationError, match="host is required"):
            IngressConfig(enabled=True, host=None)
    
    def test_full_configuration(self):
        """Test complete configuration"""
        config = IngressConfig(
            enabled=True,
            className="traefik",
            host="oculus.example.com",
            pathPrefix="/gateway",
            pathType="Prefix",
            tls=IngressTLSConfig(enabled=True, secretName="oculus-tls"),
            annotations={
                "traefik.ingress.kubernetes.io/router.entrypoints": "websecure"
            },
            labels={
                "app": "oculus"
            }
        )
        assert config.enabled is True
        assert config.className == "traefik"
        assert config.host == "oculus.example.com"
        assert config.pathPrefix == "/gateway"
        assert config.pathType == "Prefix"
        assert config.tls.secretName == "oculus-tls"
        assert len(config.annotations) == 1
        assert len(config.labels) == 1
```

## Validation Steps

1. **Check imports**:
```bash
python -c "from oculus_operator.models import IngressConfig, IngressTLSConfig; print('Import successful')"
```

2. **Run new tests**:
```bash
cd operator
pytest tests/test_ingress_models.py -v
```

3. **Run existing tests** to ensure no regressions:
```bash
pytest tests/test_models.py -v
```

4. **Test model instantiation**:
```python
from oculus_operator.models import GatewayConfig, GrafanaConfig, IngressConfig

# Test Gateway with ingress
gateway = GatewayConfig(
    ingress=IngressConfig(
        enabled=True,
        host="gateway.example.com"
    )
)

# Test Grafana with ingress
grafana = GrafanaConfig(
    ingress=IngressConfig(
        enabled=True,
        host="grafana.example.com",
        pathPrefix="/grafana"
    )
)

print("Models validated successfully")
```

## Expected Outcome

- Two new classes added to models.py: `IngressTLSConfig` and `IngressConfig`
- `GatewayConfig` updated with `ingress` field
- `GrafanaConfig` updated with `ingress` field
- Comprehensive unit tests created
- All tests pass (new and existing)
- No regression in existing functionality
- Models properly validate ingress configuration

## Common Issues and Solutions

1. **Import Errors**: Ensure `Literal` is imported from `typing` (Python 3.8+)
2. **Validator Order**: Place `@validator('host')` after `@validator('pathPrefix')` to ensure `values` dict is populated
3. **Extra Fields**: `extra = "forbid"` prevents unknown fields - ensure CRD and models match exactly

## References

- [Pydantic Documentation](https://docs.pydantic.dev/)
- [Pydantic Validators](https://docs.pydantic.dev/latest/usage/validators/)
- [Python Type Hints](https://docs.python.org/3/library/typing.html)

## Next Steps

After completing this task:
1. Ensure all tests pass
2. Commit changes: `git commit -m "feat(models): Add Ingress configuration models"`
3. Proceed to Prompt 03: Gateway Ingress Builder

