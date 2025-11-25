# Extending Configuration Models

This guide explains how to add new configuration models and renderers to the oculus-operator.

## Table of Contents

- [Adding a New Component](#adding-a-new-component)
- [Adding Configuration Fields](#adding-configuration-fields)
- [Adding Validators](#adding-validators)
- [Adding New Renderers](#adding-new-renderers)
- [Testing New Configurations](#testing-new-configurations)
- [Best Practices](#best-practices)

## Adding a New Component

Let's walk through adding a complete new component called "Alertmanager".

### Step 1: Create Configuration Models

Create `oculus_operator/configs/alertmanager/__init__.py`:

```python
"""Alertmanager configuration models."""

from oculus_operator.configs.alertmanager.server import (
    AlertmanagerServerConfig,
    AlertmanagerFullConfig,
)

__all__ = [
    "AlertmanagerServerConfig",
    "AlertmanagerFullConfig",
]
```

Create `oculus_operator/configs/alertmanager/server.py`:

```python
"""Alertmanager server configuration models."""

from typing import Optional, List
from pydantic import Field
from oculus_operator.configs.base import BaseConfig, LogLevel


class AlertmanagerServerConfig(BaseConfig):
    """Server configuration for Alertmanager."""
    
    http_listen_port: int = Field(default=9093, ge=1, le=65535)
    log_level: LogLevel = Field(default=LogLevel.INFO)


class AlertmanagerClusterConfig(BaseConfig):
    """Cluster configuration for Alertmanager."""
    
    listen_address: str = Field(default="0.0.0.0:9094")
    peers: List[str] = Field(default_factory=list)


class AlertmanagerStorageConfig(BaseConfig):
    """Storage configuration for Alertmanager."""
    
    path: str = Field(default="/alertmanager/data")
    retention: str = Field(default="120h")


class AlertmanagerFullConfig(BaseConfig):
    """Complete Alertmanager configuration."""
    
    server: AlertmanagerServerConfig = Field(
        default_factory=AlertmanagerServerConfig
    )
    cluster: AlertmanagerClusterConfig = Field(
        default_factory=AlertmanagerClusterConfig
    )
    storage: AlertmanagerStorageConfig = Field(
        default_factory=AlertmanagerStorageConfig
    )
    
    @classmethod
    def from_oculus_spec(
        cls,
        namespace: str,
        replicas: int = 3,
    ) -> "AlertmanagerFullConfig":
        """Create config from OculusSpec parameters."""
        # Generate peer list for cluster
        peers = [
            f"alertmanager-{i}.alertmanager-headless.{namespace}"
            f".svc.cluster.local:9094"
            for i in range(replicas)
        ]
        
        return cls(
            server=AlertmanagerServerConfig(),
            cluster=AlertmanagerClusterConfig(peers=peers),
            storage=AlertmanagerStorageConfig(),
        )
```

### Step 2: Create Renderer

Create `oculus_operator/renderers/alertmanager_renderer.py`:

```python
"""Alertmanager configuration renderer."""

from typing import Literal
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.configs.alertmanager import AlertmanagerFullConfig


AlertmanagerComponent = Literal["server"]


class AlertmanagerRenderer(ConfigRenderer):
    """Renderer for Alertmanager configurations."""
    
    def render(self, component: AlertmanagerComponent) -> str:
        """Render Alertmanager configuration."""
        match component:
            case "server":
                return self._render_server()
            case _:
                raise ValueError(
                    f"Unknown Alertmanager component: {component}"
                )
    
    def _render_server(self) -> str:
        """Render server configuration."""
        # Get replicas from spec
        replicas = 3
        if (self.spec.alertmanager and 
            hasattr(self.spec.alertmanager, "replicas")):
            replicas = self.spec.alertmanager.replicas
        
        config = AlertmanagerFullConfig.from_oculus_spec(
            namespace=self.namespace,
            replicas=replicas,
        )
        
        return config.to_yaml()
```

Update `oculus_operator/renderers/__init__.py`:

```python
from oculus_operator.renderers.alertmanager_renderer import (
    AlertmanagerRenderer
)

__all__ = [
    # ... existing renderers
    "AlertmanagerRenderer",
]
```

### Step 3: Add to CRD Spec

Update `oculus_operator/models.py`:

```python
class OculusSpec(BaseModel):
    # ... existing fields
    alertmanager: Optional[ComponentConfig] = Field(
        default_factory=ComponentConfig
    )
```

### Step 4: Create Tests

Create `tests/test_configs/test_alertmanager_configs.py`:

```python
"""Tests for Alertmanager configuration models."""

import pytest
from oculus_operator.configs.alertmanager import (
    AlertmanagerFullConfig,
    AlertmanagerServerConfig,
)


class TestAlertmanagerServerConfig:
    def test_defaults(self):
        config = AlertmanagerServerConfig()
        assert config.http_listen_port == 9093
        assert config.log_level == "info"


class TestAlertmanagerFullConfig:
    def test_from_oculus_spec(self):
        config = AlertmanagerFullConfig.from_oculus_spec(
            namespace="test",
            replicas=3,
        )
        
        assert len(config.cluster.peers) == 3
        assert "test" in config.cluster.peers[0]
    
    def test_yaml_serialization(self):
        config = AlertmanagerFullConfig.from_oculus_spec(
            namespace="test",
            replicas=3,
        )
        
        yaml_output = config.to_yaml()
        assert "http_listen_port: 9093" in yaml_output
```

Create `tests/test_renderers/test_alertmanager_renderer.py`:

```python
"""Tests for Alertmanager renderer."""

import pytest
import yaml
from oculus_operator.renderers.alertmanager_renderer import (
    AlertmanagerRenderer
)
from oculus_operator.models import OculusSpec


class TestAlertmanagerRenderer:
    @pytest.fixture
    def spec(self) -> OculusSpec:
        return OculusSpec.model_validate({
            "storage": {"s3": {"endpoint": "http://minio:9000"}},
            "alertmanager": {"enabled": True, "replicas": 3}
        })
    
    def test_render_server(self, spec):
        renderer = AlertmanagerRenderer("test", spec)
        yaml_output = renderer.render("server")
        
        config = yaml.safe_load(yaml_output)
        assert "server" in config
        assert config["server"]["http_listen_port"] == 9093
```

## Adding Configuration Fields

### To Existing Models

To add a field to an existing model:

```python
# In oculus_operator/configs/mimir/limits.py

class MimirLimitsConfig(BaseConfig):
    # Existing fields
    ingestion_rate: int = Field(default=10000, ge=1)
    
    # NEW FIELD: Add with default value
    max_exemplars: int = Field(default=100000, ge=0)
    
    # NEW FIELD with validation
    query_timeout: str = Field(default="5m")
    
    @field_validator("query_timeout")
    @classmethod
    def validate_query_timeout(cls, v: str) -> str:
        """Validate timeout is a valid duration."""
        from oculus_operator.configs.validators import validate_duration
        return validate_duration(v, "query_timeout")
```

### Backwards Compatibility

When adding new fields, ensure backwards compatibility:

```python
class NewConfig(BaseConfig):
    # New field with sensible default
    new_feature: bool = Field(default=False)
    
    # Optional new field
    optional_setting: Optional[str] = Field(default=None)
    
    # New field with environment variable fallback
    new_endpoint: str = Field(default="${NEW_ENDPOINT:-http://default:8080}")
```

## Adding Validators

### Field Validators

Add validation for a specific field:

```python
from pydantic import field_validator

class MyConfig(BaseConfig):
    port: int = Field(default=8080)
    
    @field_validator("port")
    @classmethod
    def validate_port_range(cls, v: int) -> int:
        """Validate port is in valid range."""
        if v < 1 or v > 65535:
            raise ValueError(f"Port must be 1-65535, got {v}")
        return v
```

### Model Validators

Add validation across multiple fields:

```python
from pydantic import model_validator
from typing_extensions import Self

class MyConfig(BaseConfig):
    min_value: int = Field(default=1)
    max_value: int = Field(default=10)
    
    @model_validator(mode="after")
    def validate_min_max(self) -> Self:
        """Validate min < max."""
        if self.min_value >= self.max_value:
            raise ValueError("min must be < max")
        return self
```

### Reusable Validators

Add to `oculus_operator/configs/validators.py`:

```python
def validate_url(v: str, field_name: str) -> str:
    """Validate URL format."""
    if not v.startswith(("http://", "https://")):
        raise ValueError(
            f"{field_name} must start with http:// or https://"
        )
    return v

def validate_email(v: str, field_name: str) -> str:
    """Validate email format."""
    if "@" not in v or "." not in v.split("@")[1]:
        raise ValueError(f"{field_name} must be valid email")
    return v
```

Usage:

```python
from oculus_operator.configs.validators import validate_url

class MyConfig(BaseConfig):
    endpoint: str
    
    @field_validator("endpoint")
    @classmethod
    def validate_endpoint(cls, v: str) -> str:
        return validate_url(v, "endpoint")
```

## Adding New Renderers

### Simple Renderer

For simple single-config components:

```python
from typing import Literal
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.configs.mycomponent import MyComponentConfig


MyComponent = Literal["server"]


class MyComponentRenderer(ConfigRenderer):
    """Renderer for MyComponent configurations."""
    
    def render(self, component: MyComponent) -> str:
        """Render configuration."""
        match component:
            case "server":
                return self._render_server()
            case _:
                raise ValueError(f"Unknown component: {component}")
    
    def _render_server(self) -> str:
        """Render server configuration."""
        config = MyComponentConfig.from_oculus_spec(
            namespace=self.namespace,
            # Extract parameters from self.spec
        )
        return config.to_yaml()
```

### Multi-Component Renderer

For components with multiple microservices (like Mimir):

```python
from typing import Literal
from oculus_operator.renderers.base import ConfigRenderer
from oculus_operator.configs.mycomponent import (
    MyDistributorConfig,
    MyIngesterConfig,
    MyQuerierConfig,
)


MyComponent = Literal["distributor", "ingester", "querier"]


class MyComponentRenderer(ConfigRenderer):
    """Renderer for multi-component system."""
    
    def render(self, component: MyComponent) -> str:
        """Render configuration."""
        match component:
            case "distributor":
                return self._render_distributor()
            case "ingester":
                return self._render_ingester()
            case "querier":
                return self._render_querier()
            case _:
                raise ValueError(f"Unknown component: {component}")
    
    def _render_distributor(self) -> str:
        """Render distributor configuration."""
        config = MyDistributorConfig.from_oculus_spec(
            namespace=self.namespace,
            s3_endpoint=self.get_s3_endpoint(),
            bucket_name=self.get_bucket_name("mycomponent", "mydata"),
        )
        return config.to_yaml()
    
    # ... similar methods for other components
```

### Custom Helper Methods

Add helper methods for common patterns:

```python
class MyRenderer(ConfigRenderer):
    def get_custom_setting(self) -> str:
        """Extract custom setting from spec."""
        if (self.spec.mycomponent and 
            hasattr(self.spec.mycomponent, "custom_setting")):
            return self.spec.mycomponent.custom_setting
        return "default-value"
    
    def build_peer_list(self, replicas: int) -> List[str]:
        """Build list of peer addresses."""
        return [
            f"mycomponent-{i}.mycomponent-headless.{self.namespace}"
            f".svc.cluster.local:7946"
            for i in range(replicas)
        ]
```

## Testing New Configurations

### Unit Tests for Models

```python
import pytest
from pydantic import ValidationError
from oculus_operator.configs.mycomponent import MyConfig


class TestMyConfig:
    def test_defaults(self):
        """Test default values."""
        config = MyConfig()
        assert config.port == 8080
        assert config.enabled is True
    
    def test_validation(self):
        """Test field validation."""
        with pytest.raises(ValidationError):
            MyConfig(port=99999)  # Out of range
    
    def test_from_oculus_spec(self):
        """Test factory method."""
        config = MyConfig.from_oculus_spec(
            namespace="test",
            replicas=3,
        )
        assert len(config.peers) == 3
    
    def test_yaml_output(self):
        """Test YAML serialization."""
        config = MyConfig()
        yaml_output = config.to_yaml()
        assert "port: 8080" in yaml_output
```

### Integration Tests for Renderers

```python
import yaml
from oculus_operator.renderers import MyComponentRenderer
from oculus_operator.models import OculusSpec


def test_renderer_integration():
    """Test complete rendering workflow."""
    spec = OculusSpec.model_validate({
        "storage": {"s3": {"endpoint": "http://minio:9000"}},
        "mycomponent": {"enabled": True, "replicas": 3}
    })
    
    renderer = MyComponentRenderer("test", spec)
    yaml_output = renderer.render("server")
    
    # Parse and validate output
    config = yaml.safe_load(yaml_output)
    assert "server" in config
    assert config["server"]["port"] == 8080
```

## Best Practices

### 1. Use Descriptive Field Names

```python
# Good
class GoodConfig(BaseConfig):
    http_listen_port: int = 8080
    enable_compression: bool = True
    max_connections: int = 1000

# Avoid
class BadConfig(BaseConfig):
    port: int = 8080  # Which port?
    enabled: bool = True  # What is enabled?
    max: int = 1000  # Max what?
```

### 2. Provide Sensible Defaults

```python
class MyConfig(BaseConfig):
    # Production-ready defaults
    replicas: int = Field(default=3, ge=1, le=10)
    timeout: str = Field(default="30s")
    log_level: LogLevel = Field(default=LogLevel.INFO)
```

### 3. Document Fields

```python
class MyConfig(BaseConfig):
    """Configuration for MyComponent.
    
    Attributes:
        port: HTTP listen port (1-65535)
        timeout: Request timeout (e.g., "30s", "5m")
        max_connections: Maximum concurrent connections
    """
    
    port: int = Field(
        default=8080,
        ge=1,
        le=65535,
        description="HTTP listen port"
    )
    timeout: str = Field(
        default="30s",
        description="Request timeout duration"
    )
    max_connections: int = Field(
        default=1000,
        ge=1,
        description="Maximum concurrent connections"
    )
```

### 4. Validate Early

```python
class MyConfig(BaseConfig):
    min_value: int
    max_value: int
    
    @model_validator(mode="after")
    def validate_range(self) -> Self:
        """Validate min/max relationship immediately."""
        if self.min_value >= self.max_value:
            raise ValueError(
                f"min_value ({self.min_value}) must be < "
                f"max_value ({self.max_value})"
            )
        return self
```

### 5. Test Thoroughly

```python
# Test matrix: defaults, custom values, validation, serialization
class TestMyConfig:
    def test_defaults(self): ...
    def test_custom_values(self): ...
    def test_validation_min_max(self): ...
    def test_validation_port_range(self): ...
    def test_yaml_serialization(self): ...
    def test_from_oculus_spec(self): ...
```

### 6. Maintain Backwards Compatibility

```python
class MyConfig(BaseConfig):
    # New optional field with default
    new_feature: bool = Field(default=False)
    
    # Deprecated field (keep for backwards compatibility)
    old_field: Optional[str] = Field(
        default=None,
        deprecated=True
    )
    
    @model_validator(mode="after")
    def handle_deprecated(self) -> Self:
        """Warn about deprecated fields."""
        if self.old_field is not None:
            import warnings
            warnings.warn(
                "old_field is deprecated, use new_feature instead"
            )
        return self
```

## See Also

- [Pydantic Migration Guide](PYDANTIC_MIGRATION.md)
- [Config Models Reference](CONFIG_MODELS.md)
- [Renderer Usage Guide](RENDERERS.md)
- Pydantic documentation: https://docs.pydantic.dev/

