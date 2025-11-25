# Renderer Usage Guide

Renderers generate component-specific configuration from `OculusSpec`. This guide explains how to use all available renderers.

## Table of Contents

- [Overview](#overview)
- [Available Renderers](#available-renderers)
- [Basic Usage](#basic-usage)
- [Component Names](#component-names)
- [Integration with Builders](#integration-with-builders)
- [Examples by Component](#examples-by-component)
- [Customization](#customization)

## Overview

Renderers are classes that:
1. Accept an `OculusSpec` and namespace
2. Extract relevant configuration
3. Generate component-specific YAML/INI/JSON

**Architecture**:
```
OculusSpec → Renderer → Component Config (YAML/INI/JSON)
```

All renderers inherit from `ConfigRenderer` base class which provides:
- Helper methods to extract data from `OculusSpec`
- Common patterns for S3, multitenancy, Consul configuration

## Available Renderers

| Renderer | Components | Output Format | Use Case |
|----------|------------|---------------|----------|
| `MimirRenderer` | 6 components | YAML | Metrics storage and query |
| `LokiRenderer` | 5 components | YAML | Log aggregation |
| `TempoRenderer` | 4 components | YAML | Distributed tracing |
| `GrafanaRenderer` | 2 configs | INI + YAML | Dashboards and visualization |
| `TraefikRenderer` | 2 configs | YAML | API Gateway/reverse proxy |
| `ConsulRenderer` | 1 config | JSON | Service mesh and KV store |

## Basic Usage

```python
from oculus_operator.renderers import MimirRenderer
from oculus_operator.models import OculusSpec

# Parse CRD spec
spec = OculusSpec.model_validate(crd_data["spec"])

# Create renderer
renderer = MimirRenderer(namespace="oculus", spec=spec)

# Render specific component
yaml_config = renderer.render("distributor")
```

## Component Names

### Mimir Components

```python
from oculus_operator.renderers import MimirRenderer

renderer = MimirRenderer("oculus", spec)

# Available components:
renderer.render("distributor")      # Write path
renderer.render("ingester")         # Storage
renderer.render("querier")          # Query path
renderer.render("query-frontend")   # Query caching/splitting
renderer.render("store-gateway")    # Block storage access
renderer.render("compactor")        # Block compaction
```

**Typical Deployment**:
- 3+ distributors (horizontally scalable)
- 3+ ingesters (stateful, uses consistent hashing)
- 2+ queriers (horizontally scalable)
- 1-2 query-frontends (caching layer)
- 2+ store-gateways (block access)
- 1 compactor (singleton, leader election via Consul)

### Loki Components

```python
from oculus_operator.renderers import LokiRenderer

renderer = LokiRenderer("oculus", spec)

# Available components:
renderer.render("distributor")      # Write path
renderer.render("ingester")         # Storage and flushing
renderer.render("querier")          # Query execution
renderer.render("query-frontend")   # Query planning
renderer.render("compactor")        # Index compaction
```

**Typical Deployment**:
- 3+ distributors
- 3+ ingesters (stateful)
- 2+ queriers
- 1-2 query-frontends
- 1 compactor (singleton)

### Tempo Components

```python
from oculus_operator.renderers import TempoRenderer

renderer = TempoRenderer("oculus", spec)

# Available components:
renderer.render("distributor")      # Trace ingestion (OTLP, Jaeger, Zipkin)
renderer.render("ingester")         # Trace buffering
renderer.render("querier")          # Trace queries
renderer.render("compactor")        # Block compaction
```

**Typical Deployment**:
- 2+ distributors (receives traces from multiple protocols)
- 3+ ingesters (stateful)
- 2+ queriers
- 1 compactor (singleton)

### Grafana Components

```python
from oculus_operator.renderers import GrafanaRenderer

renderer = GrafanaRenderer("oculus", spec)

# Available components:
renderer.render("server")           # Returns INI format (grafana.ini)
renderer.render("datasources")      # Returns YAML (datasources provisioning)
```

**Note**: Grafana server config uses INI format, datasources use YAML.

**Datasource Correlations**:
The `datasources` config automatically sets up:
- Traces → Logs (Tempo → Loki)
- Traces → Metrics (Tempo → Mimir)
- Logs → Traces (Loki → Tempo)
- Metrics exemplars → Traces (Mimir → Tempo)

### Traefik (Gateway) Components

```python
from oculus_operator.renderers import TraefikRenderer

renderer = TraefikRenderer("oculus", spec)

# Available components:
renderer.render("static")           # Static config (entrypoints, TLS, metrics)
renderer.render("dynamic")          # Dynamic config (routes, services, middlewares)
```

**Static Config** includes:
- Entrypoints (web :8080, websecure :8443, metrics :9090)
- TLS/mTLS configuration
- Metrics (Prometheus)
- Access logs

**Dynamic Config** includes:
- Routes for Mimir, Loki, Tempo
- Load balancers with health checks
- Middlewares (tenant headers, compression, rate limiting)

### Consul Components

```python
from oculus_operator.renderers import ConsulRenderer

renderer = ConsulRenderer("oculus", spec)

# Available components:
renderer.render("server")           # Returns JSON (consul.json)
```

**Consul Configuration**:
- Datacenter name
- Bootstrap expect (quorum size)
- Retry join (automatic namespace-aware DNS)
- UI, Connect, ACL, Telemetry

## Integration with Builders

Renderers are designed to integrate seamlessly with component builders:

```python
from oculus_operator.builders.base import BaseComponentBuilder
from oculus_operator.renderers import MimirRenderer
from oculus_operator.models import OculusSpec
from typing import Optional

class MimirBuilder(BaseComponentBuilder):
    def __init__(self):
        super().__init__('mimir')
        self.renderer: Optional[MimirRenderer] = None
    
    def build_all(
        self,
        namespace: str,
        spec: OculusSpec
    ) -> List[Any]:
        # Initialize renderer once
        self.renderer = MimirRenderer(namespace, spec)
        
        resources = []
        if spec.mimir.enabled:
            resources.extend(self._build_distributor(namespace, spec))
            resources.extend(self._build_ingester(namespace, spec))
            # ... other components
        return resources
    
    def _build_distributor(
        self,
        namespace: str,
        spec: OculusSpec
    ) -> List[Any]:
        # Use renderer to generate config
        config_yaml = self.renderer.render("distributor")
        
        # Create ConfigMap
        configmap = self._create_configmap(
            name="mimir-distributor-config",
            namespace=namespace,
            data={"mimir.yaml": config_yaml}
        )
        
        # Create Deployment
        deployment = self._create_deployment(
            name="mimir-distributor",
            namespace=namespace,
            replicas=spec.mimir.replicas,
            config_name="mimir-distributor-config"
        )
        
        return [configmap, deployment]
```

## Examples by Component

### Complete Mimir Deployment

```python
from oculus_operator.renderers import MimirRenderer
from oculus_operator.models import OculusSpec

# Parse spec
spec = OculusSpec.model_validate({
    "storage": {
        "s3": {
            "endpoint": "http://minio:9000",
            "bucket": "mimir-data",
            "region": "us-east-1"
        }
    },
    "multitenancy": {
        "enabled": True,
        "defaultTenant": "default"
    },
    "mimir": {
        "enabled": True,
        "replicas": 3
    }
})

# Create renderer
renderer = MimirRenderer("production", spec)

# Generate all component configs
configs = {
    "distributor": renderer.render("distributor"),
    "ingester": renderer.render("ingester"),
    "querier": renderer.render("querier"),
    "query-frontend": renderer.render("query-frontend"),
    "store-gateway": renderer.render("store-gateway"),
    "compactor": renderer.render("compactor"),
}

# Create ConfigMaps for each component
for component, config_yaml in configs.items():
    create_configmap(
        f"mimir-{component}-config",
        {"mimir.yaml": config_yaml}
    )
```

### Gateway with mTLS

```python
from oculus_operator.renderers import TraefikRenderer
from oculus_operator.models import OculusSpec

spec = OculusSpec.model_validate({
    "storage": {"s3": {"endpoint": "http://minio:9000"}},
    "gateway": {
        "enabled": True,
        "mtls": {
            "enabled": True,
            "clientAuth": "RequireAndVerifyClientCert"
        },
        "routing": {
            "enableMetrics": True,
            "enableAccessLog": True,
            "enableCompression": True,
            "rateLimit": {
                "enabled": True,
                "average": 1000,
                "burst": 2000
            }
        }
    }
})

renderer = TraefikRenderer("production", spec)

# Static config (entrypoints, TLS, metrics)
static_config = renderer.render("static")

# Dynamic config (routes, services, middlewares)
dynamic_config = renderer.render("dynamic")

# Deploy configs
create_configmap("traefik-static", {"traefik.yaml": static_config})
create_configmap("traefik-dynamic", {"dynamic.yaml": dynamic_config})
```

### Consul Cluster

```python
from oculus_operator.renderers import ConsulRenderer
from oculus_operator.models import OculusSpec

spec = OculusSpec.model_validate({
    "storage": {"s3": {"endpoint": "http://minio:9000"}},
    "consul": {
        "enabled": True,
        "replicas": 5  # High availability
    }
})

renderer = ConsulRenderer("production", spec)

# Generate Consul server config (JSON)
consul_config = renderer.render("server")

# Deploy as StatefulSet
create_configmap("consul-config", {"consul.json": consul_config})
create_statefulset(
    "consul",
    replicas=5,
    config_name="consul-config"
)
```

### Grafana with Datasources

```python
from oculus_operator.renderers import GrafanaRenderer
from oculus_operator.models import OculusSpec

spec = OculusSpec.model_validate({
    "storage": {"s3": {"endpoint": "http://minio:9000"}},
    "multitenancy": {
        "enabled": True,
        "defaultTenant": "production"
    },
    "grafana": {
        "enabled": True,
        "domain": "grafana.example.com"
    }
})

renderer = GrafanaRenderer("production", spec)

# Server config (INI format)
server_config = renderer.render("server")

# Datasources with correlations (YAML format)
datasources_config = renderer.render("datasources")

# Deploy
create_configmap("grafana-config", {"grafana.ini": server_config})
create_configmap(
    "grafana-datasources",
    {"datasources.yaml": datasources_config}
)
```

## Customization

### Extending Renderers

You can extend renderers to add custom behavior:

```python
from oculus_operator.renderers import MimirRenderer

class CustomMimirRenderer(MimirRenderer):
    """Custom Mimir renderer with additional features."""
    
    def _render_distributor(self) -> str:
        """Override distributor rendering."""
        # Get base config
        config_yaml = super()._render_distributor()
        
        # Add custom modifications
        # (e.g., additional labels, custom limits, etc.)
        
        return config_yaml
    
    def render_custom_component(self) -> str:
        """Add a new component type."""
        from oculus_operator.configs.mimir import CustomConfig
        
        config = CustomConfig.from_oculus_spec(
            namespace=self.namespace,
            # ... custom parameters
        )
        return config.to_yaml()
```

### Custom Helper Methods

Add helper methods to extract custom data:

```python
class CustomRenderer(ConfigRenderer):
    def get_custom_endpoint(self) -> str:
        """Extract custom endpoint from spec."""
        if (self.spec.custom and 
            hasattr(self.spec.custom, "endpoint")):
            return self.spec.custom.endpoint
        return "http://default:8080"
    
    def get_custom_feature_flag(self) -> bool:
        """Extract custom feature flag."""
        if (self.spec.custom and 
            hasattr(self.spec.custom, "feature_enabled")):
            return self.spec.custom.feature_enabled
        return False
```

## Testing Renderers

```python
import pytest
from oculus_operator.renderers import MimirRenderer
from oculus_operator.models import OculusSpec

def test_mimir_distributor_rendering():
    spec = OculusSpec.model_validate({
        "storage": {"s3": {"endpoint": "http://minio:9000"}},
        "multitenancy": {"enabled": True}
    })
    
    renderer = MimirRenderer("test", spec)
    yaml_output = renderer.render("distributor")
    
    # Verify output
    assert "target: distributor" in yaml_output
    assert "multitenancy_enabled: true" in yaml_output
```

## Performance Tips

1. **Reuse Renderers**: Create once, render multiple components
2. **Cache Configs**: If spec doesn't change, cache rendered output
3. **Parallel Rendering**: Render components in parallel for speed

```python
from concurrent.futures import ThreadPoolExecutor

def render_all_components(renderer, components):
    """Render multiple components in parallel."""
    with ThreadPoolExecutor() as executor:
        futures = {
            executor.submit(renderer.render, comp): comp
            for comp in components
        }
        return {
            futures[future]: future.result()
            for future in futures
        }

# Usage
renderer = MimirRenderer("oculus", spec)
components = [
    "distributor",
    "ingester",
    "querier",
    "query-frontend",
    "store-gateway",
    "compactor"
]
configs = render_all_components(renderer, components)
```

## See Also

- [Pydantic Migration Guide](PYDANTIC_MIGRATION.md)
- [Config Models Reference](CONFIG_MODELS.md)
- [Extending Guide](EXTENDING.md)
- Test examples in `tests/test_renderers/`

