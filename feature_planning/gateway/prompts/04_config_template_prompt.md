# Agent Prompt: Create Traefik Configuration Templates

## Objective

Create reusable configuration templates for Traefik static and dynamic configuration that can be used by the GatewayBuilder to generate proper configurations based on the OculusSpec.

## Context

The gateway uses Traefik as a reverse proxy. Traefik has two types of configuration:
1. **Static configuration**: Loaded at startup, defines entrypoints, providers, metrics
2. **Dynamic configuration**: Can be hot-reloaded, defines routing rules, services, middlewares

These configurations should be generated dynamically based on the CRD spec, similar to how Mimir, Loki, and Tempo configurations are generated.

## Current State

- Template directory: `operator/src/oculus_operator/templates/`
- Base template: `operator/src/oculus_operator/templates/base.py`
- Existing templates: `mimir_config.py`, `loki_config.py`, `tempo_config.py`
- Pattern: Template classes with `render()` method

## Task

Create template classes for Traefik configuration generation in `operator/src/oculus_operator/templates/gateway_config.py`.

## Requirements

### 1. Create Template File

File: `operator/src/oculus_operator/templates/gateway_config.py`

### 2. Required Classes

#### TraefikStaticConfigTemplate
- Extends BaseTemplate
- Generates static configuration YAML
- Includes: entryPoints, providers, metrics, logging, TLS options

#### TraefikDynamicConfigTemplate
- Extends BaseTemplate
- Generates dynamic configuration YAML
- Includes: routers, services, middlewares

### 3. Static Configuration Structure

Must generate YAML for:

```yaml
# EntryPoints
entryPoints:
  web:
    address: ":8080"
  websecure:
    address: ":8443"
    http:
      tls:
        options: default  # If mTLS enabled
  metrics:
    address: ":9090"

# Providers
providers:
  file:
    directory: /etc/traefik/dynamic
    watch: true

# Metrics
metrics:
  prometheus:
    entryPoint: metrics
    addEntryPointsLabels: true
    addServicesLabels: true

# Logging
log:
  level: INFO
  format: json

# Access Logs (conditional)
accessLog:
  format: json
  
# TLS (if mTLS enabled)
tls:
  options:
    default:
      clientAuth:
        caFiles:
          - /etc/traefik/certs/ca.crt
        clientAuthType: RequireAndVerifyClientCert
  certificates:
    - certFile: /etc/traefik/certs/tls.crt
      keyFile: /etc/traefik/certs/tls.key
```

### 4. Dynamic Configuration Structure

Must generate YAML for:

```yaml
http:
  # Routers
  routers:
    # Mimir routes
    mimir-write:
      rule: "PathPrefix(`/api/v1/push`)"
      service: mimir-distributor
      entryPoints:
        - websecure
      middlewares:
        - tenant-header
        - compression  # If enabled
        
    mimir-query:
      rule: "PathPrefix(`/prometheus/`)"
      service: mimir-query-frontend
      entryPoints:
        - websecure
      middlewares:
        - tenant-header
        - strip-prefix-prometheus
        - compression  # If enabled
    
    # Loki routes
    loki-write:
      rule: "PathPrefix(`/loki/api/v1/push`)"
      service: loki-distributor
      entryPoints:
        - websecure
      middlewares:
        - tenant-header
        - compression  # If enabled
        
    loki-query:
      rule: "PathPrefix(`/loki/api/v1/query`)"
      service: loki-query-frontend
      entryPoints:
        - websecure
      middlewares:
        - tenant-header
        - compression  # If enabled
    
    # Tempo routes
    tempo-write:
      rule: "PathPrefix(`/api/v2/spans`) || PathPrefix(`/v1/traces`)"
      service: tempo-distributor
      entryPoints:
        - websecure
      middlewares:
        - tenant-header
        - compression  # If enabled
        
    tempo-query:
      rule: "PathPrefix(`/api/traces/`) || PathPrefix(`/api/search/`)"
      service: tempo-query-frontend
      entryPoints:
        - websecure
      middlewares:
        - tenant-header
        - compression  # If enabled

  # Services (Backends)
  services:
    mimir-distributor:
      loadBalancer:
        servers:
          - url: "http://mimir-distributor.{namespace}.svc.cluster.local:8080"
        healthCheck:
          path: /ready
          interval: 10s
          timeout: 3s
          
    mimir-query-frontend:
      loadBalancer:
        servers:
          - url: "http://mimir-query-frontend.{namespace}.svc.cluster.local:8080"
        healthCheck:
          path: /ready
          interval: 10s
          timeout: 3s
          
    loki-distributor:
      loadBalancer:
        servers:
          - url: "http://loki-distributor.{namespace}.svc.cluster.local:8080"
        healthCheck:
          path: /ready
          interval: 10s
          timeout: 3s
          
    loki-query-frontend:
      loadBalancer:
        servers:
          - url: "http://loki-query-frontend.{namespace}.svc.cluster.local:8080"
        healthCheck:
          path: /ready
          interval: 10s
          timeout: 3s
          
    tempo-distributor:
      loadBalancer:
        servers:
          - url: "http://tempo-distributor.{namespace}.svc.cluster.local:8080"
        healthCheck:
          path: /ready
          interval: 10s
          timeout: 3s
          
    tempo-query-frontend:
      loadBalancer:
        servers:
          - url: "http://tempo-query-frontend.{namespace}.svc.cluster.local:8080"
        healthCheck:
          path: /ready
          interval: 10s
          timeout: 3s

  # Middlewares
  middlewares:
    tenant-header:
      headers:
        customRequestHeaders:
          X-Scope-OrgID: "{default_tenant}"
          
    strip-prefix-prometheus:
      stripPrefix:
        prefixes:
          - "/prometheus"
          
    compression:
      compress: {}
      
    # Rate limit (conditional)
    rate-limit:
      rateLimit:
        average: {average}
        burst: {burst}
        period: {period}
```

### 5. Template Class Structure

```python
class TraefikStaticConfigTemplate(BaseTemplate):
    """Template for Traefik static configuration."""
    
    def render(self, namespace: str, spec: OculusSpec) -> str:
        """
        Render static configuration.
        
        Args:
            namespace: Kubernetes namespace
            spec: OculusSpec
            
        Returns:
            YAML string of static configuration
        """
        # Build configuration dict
        config = self._build_config(namespace, spec)
        
        # Convert to YAML
        return yaml.dump(config, default_flow_style=False, sort_keys=False)
    
    def _build_config(self, namespace: str, spec: OculusSpec) -> dict:
        """Build configuration dictionary."""
        # Implementation
        pass
    
    def _build_entrypoints(self, spec: OculusSpec) -> dict:
        """Build entrypoints configuration."""
        pass
    
    def _build_providers(self) -> dict:
        """Build providers configuration."""
        pass
    
    def _build_metrics(self) -> dict:
        """Build metrics configuration."""
        pass
    
    def _build_logging(self, spec: OculusSpec) -> dict:
        """Build logging configuration."""
        pass
    
    def _build_tls(self, spec: OculusSpec) -> Optional[dict]:
        """Build TLS configuration if mTLS enabled."""
        pass


class TraefikDynamicConfigTemplate(BaseTemplate):
    """Template for Traefik dynamic configuration."""
    
    def render(self, namespace: str, spec: OculusSpec) -> str:
        """
        Render dynamic configuration.
        
        Args:
            namespace: Kubernetes namespace
            spec: OculusSpec
            
        Returns:
            YAML string of dynamic configuration
        """
        # Build configuration dict
        config = self._build_config(namespace, spec)
        
        # Convert to YAML
        return yaml.dump(config, default_flow_style=False, sort_keys=False)
    
    def _build_config(self, namespace: str, spec: OculusSpec) -> dict:
        """Build configuration dictionary."""
        # Implementation
        pass
    
    def _build_routers(self, spec: OculusSpec) -> dict:
        """Build HTTP routers."""
        pass
    
    def _build_services(self, namespace: str, spec: OculusSpec) -> dict:
        """Build backend services."""
        pass
    
    def _build_middlewares(self, spec: OculusSpec) -> dict:
        """Build middlewares."""
        pass
    
    def _should_enable_component(self, spec: OculusSpec, component: str) -> bool:
        """Check if component is enabled."""
        pass
```

## Implementation Steps

### Step 1: Create File and Imports

```python
"""
Traefik configuration templates for Gateway.
"""

import yaml
import logging
from typing import Dict, Any, Optional, List
from oculus_operator.models import OculusSpec
from oculus_operator.templates.base import BaseTemplate

logger = logging.getLogger(__name__)
```

### Step 2: Implement TraefikStaticConfigTemplate

1. Create class extending BaseTemplate
2. Implement render() method
3. Implement _build_config() to assemble all sections
4. Implement helper methods for each section:
   - _build_entrypoints()
   - _build_providers()
   - _build_metrics()
   - _build_logging()
   - _build_tls() (conditional on mTLS)

### Step 3: Implement TraefikDynamicConfigTemplate

1. Create class extending BaseTemplate
2. Implement render() method
3. Implement _build_config() to assemble HTTP configuration
4. Implement helper methods:
   - _build_routers() - create router for each endpoint
   - _build_services() - create service definition for each backend
   - _build_middlewares() - create middleware definitions
   - _should_enable_component() - check if component enabled

### Step 4: Handle Conditional Configuration

Add logic for:
- Access logs (if `spec.gateway.routing.enable_access_log`)
- Compression (if `spec.gateway.routing.enable_compression`)
- Rate limiting (if `spec.gateway.routing.rate_limit.enabled`)
- CORS (if `spec.gateway.routing.cors.enabled`)
- mTLS (if `spec.gateway.mtls.enabled`)

### Step 5: Component-Aware Routing

Only generate routes for enabled components:
- Check `spec.mimir.enabled` before adding Mimir routes
- Check `spec.loki.enabled` before adding Loki routes
- Check `spec.tempo.enabled` before adding Tempo routes

### Step 6: Use Namespace in URLs

Backend service URLs should use namespace:
```python
f"http://mimir-distributor.{namespace}.svc.cluster.local:8080"
```

### Step 7: Health Check Configuration

Use health check settings from spec:
```python
health_check = {
    'path': spec.gateway.health_check.path,
    'interval': spec.gateway.health_check.interval,
    'timeout': spec.gateway.health_check.timeout,
}
```

### Step 8: Test Templates

```python
# Test script
from oculus_operator.models import OculusSpec
from oculus_operator.templates.gateway_config import (
    TraefikStaticConfigTemplate,
    TraefikDynamicConfigTemplate
)

spec = OculusSpec(
    namespace='oculus',
    storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
    gateway={
        'enabled': True,
        'mtls': {'enabled': True},
        'routing': {'enableCompression': True, 'enableAccessLog': True}
    }
)

# Test static config
static_template = TraefikStaticConfigTemplate()
static_yaml = static_template.render('oculus', spec)
print("=== Static Config ===")
print(static_yaml)

# Test dynamic config
dynamic_template = TraefikDynamicConfigTemplate()
dynamic_yaml = dynamic_template.render('oculus', spec)
print("\n=== Dynamic Config ===")
print(dynamic_yaml)

# Validate YAML is parseable
import yaml
static_dict = yaml.safe_load(static_yaml)
dynamic_dict = yaml.safe_load(dynamic_yaml)
print("\n✓ Both configs are valid YAML")
```

## Validation Checklist

- [ ] Both template classes created
- [ ] Both extend BaseTemplate
- [ ] render() methods return valid YAML strings
- [ ] Static config includes all required sections
- [ ] Dynamic config includes routers, services, middlewares
- [ ] Conditional sections only included when enabled
- [ ] Namespace used in backend URLs
- [ ] Health check configuration applied
- [ ] mTLS configuration applied when enabled
- [ ] Compression applied when enabled
- [ ] Rate limiting applied when enabled
- [ ] YAML is properly formatted
- [ ] No syntax errors
- [ ] Can be imported
- [ ] Test script runs successfully

## Testing Commands

```bash
# Test imports
cd operator/src
python3 -c "from oculus_operator.templates.gateway_config import TraefikStaticConfigTemplate, TraefikDynamicConfigTemplate; print('Import OK')"

# Test YAML generation
cd operator/src
python3 << 'EOF'
from oculus_operator.models import OculusSpec
from oculus_operator.templates.gateway_config import TraefikDynamicConfigTemplate
import yaml

spec = OculusSpec(
    namespace='test',
    storage={'s3': {'endpoint': 'http://test:9000', 'bucketName': 'test'}},
)

template = TraefikDynamicConfigTemplate()
config_yaml = template.render('test', spec)

# Parse to verify valid YAML
config = yaml.safe_load(config_yaml)

# Check structure
assert 'http' in config
assert 'routers' in config['http']
assert 'services' in config['http']
assert 'middlewares' in config['http']

print("✓ Dynamic config structure is correct")
print(f"✓ Generated {len(config['http']['routers'])} routers")
print(f"✓ Generated {len(config['http']['services'])} services")
print(f"✓ Generated {len(config['http']['middlewares'])} middlewares")
EOF
```

## Common Issues and Solutions

### Issue: YAML formatting issues
**Solution**: Use `yaml.dump(data, default_flow_style=False, sort_keys=False)`

### Issue: Invalid YAML structure
**Solution**: Test with `yaml.safe_load()` to validate

### Issue: Missing tenant header
**Solution**: Verify middleware is added to all routers

### Issue: Backend URLs incorrect
**Solution**: Ensure namespace is interpolated in service URLs

### Issue: Health checks not working
**Solution**: Verify path matches what backends expose (/ready)

## Expected Output

Static config example:
```yaml
entryPoints:
  web:
    address: ":8080"
  websecure:
    address: ":8443"
    http:
      tls: {}
  metrics:
    address: ":9090"
providers:
  file:
    directory: /etc/traefik/dynamic
    watch: true
metrics:
  prometheus:
    entryPoint: metrics
# ... etc
```

Dynamic config example:
```yaml
http:
  routers:
    mimir-write:
      rule: "PathPrefix(`/api/v1/push`)"
      service: mimir-distributor
      entryPoints:
        - websecure
      middlewares:
        - tenant-header
  services:
    mimir-distributor:
      loadBalancer:
        servers:
          - url: "http://mimir-distributor.test.svc.cluster.local:8080"
# ... etc
```

## Next Steps

After completing this task:
1. Update GatewayBuilder to use templates
2. Test configuration generation
3. Validate Traefik accepts the configuration
4. Proceed to next prompt: `05_integration_prompt.md`

## References

- Existing templates: `operator/src/oculus_operator/templates/mimir_config.py`
- Base template: `operator/src/oculus_operator/templates/base.py`
- Traefik config docs: https://doc.traefik.io/traefik/reference/static-configuration/file/
- Traefik dynamic config: https://doc.traefik.io/traefik/reference/dynamic-configuration/file/

