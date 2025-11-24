# Agent Prompt: Update Pydantic Models for Gateway Support

## Objective

Update the Pydantic models in the Oculus operator to support gateway configuration, enabling validation and serialization of gateway settings from the CRD.

## Context

The Oculus operator uses Pydantic models to validate and parse CRD specifications. After updating the CRD to include gateway configuration, you need to create corresponding Pydantic models that will:
1. Validate gateway configuration from CRD
2. Provide type hints for IDE support
3. Serialize/deserialize between Python and Kubernetes formats
4. Handle camelCase ↔ snake_case conversion

## Current State

- Models file: `operator/src/oculus_operator/models.py`
- Existing component models: `ComponentConfig`, `OculusSpec`
- Pattern established for nested configurations with `BaseModel`
- Uses Pydantic v2 with `ConfigDict` and field aliases

## Task

Create Pydantic models for gateway configuration and integrate them into the existing model structure.

## Requirements

### 1. Create Gateway-Related Model Classes

Add the following classes to `operator/src/oculus_operator/models.py`:

#### GatewayTLSConfig
- Field: `enabled` (bool, default: True)
- Field: `secret_name` (Optional[str], alias: "secretName")

#### GatewayIngressConfig
- Field: `enabled` (bool, default: True)
- Field: `class_name` (str, default: "nginx", alias: "className")
- Field: `host` (Optional[str])
- Field: `tls` (Optional[GatewayTLSConfig])
- Field: `annotations` (Optional[Dict[str, str]])

#### GatewayMTLSConfig
- Field: `enabled` (bool, default: False)
- Field: `ca_secret_name` (Optional[str], alias: "caSecretName")
- Field: `server_cert_secret_name` (Optional[str], alias: "serverCertSecretName")
- Field: `client_auth` (str, default: "RequireAndVerifyClientCert", alias: "clientAuth")
- Validator: `validate_client_auth` to check enum values

#### GatewayRateLimitConfig
- Field: `enabled` (bool, default: False)
- Field: `average` (Optional[int])
- Field: `burst` (Optional[int])
- Field: `period` (str, default: "1s")

#### GatewayCORSConfig
- Field: `enabled` (bool, default: False)
- Field: `allow_origins` (Optional[List[str]], alias: "allowOrigins")
- Field: `allow_methods` (List[str], default: ["GET", "POST", "PUT", "DELETE", "OPTIONS"], alias: "allowMethods")
- Field: `allow_headers` (Optional[List[str]], alias: "allowHeaders")

#### GatewayTimeoutConfig
- Field: `read` (str, default: "60s")
- Field: `write` (str, default: "60s")
- Field: `idle` (str, default: "180s")

#### GatewayRoutingConfig
- Field: `enable_compression` (bool, default: True, alias: "enableCompression")
- Field: `enable_access_log` (bool, default: True, alias: "enableAccessLog")
- Field: `enable_metrics` (bool, default: True, alias: "enableMetrics")
- Field: `rate_limit` (Optional[GatewayRateLimitConfig], alias: "rateLimit")
- Field: `cors` (Optional[GatewayCORSConfig])
- Field: `timeout` (Optional[GatewayTimeoutConfig])

#### GatewayServiceConfig
- Field: `type` (str, default: "LoadBalancer")
- Field: `annotations` (Optional[Dict[str, str]])
- Field: `load_balancer_ip` (Optional[str], alias: "loadBalancerIP")
- Field: `external_traffic_policy` (str, default: "Cluster", alias: "externalTrafficPolicy")

#### GatewayHealthCheckConfig
- Field: `enabled` (bool, default: True)
- Field: `path` (str, default: "/ready")
- Field: `interval` (str, default: "10s")
- Field: `timeout` (str, default: "3s")

#### GatewayConfig
- Extends: `ComponentConfig`
- Field: `ingress` (Optional[GatewayIngressConfig])
- Field: `mtls` (Optional[GatewayMTLSConfig])
- Field: `routing` (Optional[GatewayRoutingConfig], default_factory)
- Field: `service` (Optional[GatewayServiceConfig], default_factory)
- Field: `health_check` (Optional[GatewayHealthCheckConfig], default_factory, alias: "healthCheck")

### 2. Update OculusSpec Class

Add the gateway field to `OculusSpec`:

```python
gateway: Optional[GatewayConfig] = Field(
    default_factory=lambda: GatewayConfig(
        replicas=3,
        version="3.0",
        enabled=True
    ),
    description="Gateway configuration"
)
```

### 3. Follow Existing Patterns

#### Model Configuration
```python
class MyConfig(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
```

#### Field Definitions
```python
field_name: Type = Field(
    default_value,
    alias="camelCaseName",  # If different from field name
    description="Field description"
)
```

#### Validators
```python
@field_validator('field_name')
@classmethod
def validate_field(cls, v: Type) -> Type:
    # Validation logic
    return v
```

### 4. Import Required Types

Ensure these imports are at the top of the file:
```python
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, field_validator, ConfigDict
```

## Implementation Steps

### Step 1: Locate Insertion Point

1. Open `operator/src/oculus_operator/models.py`
2. Find the existing model classes (after imports)
3. Insert new models before `OculusSpec` class
4. Suggested order:
   - GatewayTLSConfig
   - GatewayIngressConfig
   - GatewayMTLSConfig
   - GatewayRateLimitConfig
   - GatewayCORSConfig
   - GatewayTimeoutConfig
   - GatewayRoutingConfig
   - GatewayServiceConfig
   - GatewayHealthCheckConfig
   - GatewayConfig

### Step 2: Create Gateway Model Classes

For each model:
1. Define class extending `BaseModel`
2. Add docstring
3. Add `model_config = ConfigDict(populate_by_name=True)`
4. Define fields with appropriate types and defaults
5. Add validators if needed
6. Include `to_crd_dict()` method only for top-level models

### Step 3: Add Validator for Client Auth

```python
@field_validator('client_auth')
@classmethod
def validate_client_auth(cls, v: str) -> str:
    """Validate client auth mode."""
    valid_modes = [
        "NoClientCert",
        "RequestClientCert",
        "RequireAnyClientCert",
        "VerifyClientCertIfGiven",
        "RequireAndVerifyClientCert"
    ]
    if v not in valid_modes:
        raise ValueError(f"Invalid client auth mode. Must be one of {valid_modes}")
    return v
```

### Step 4: Update OculusSpec

1. Locate the `OculusSpec` class
2. Find the component configuration fields (mimir, loki, tempo, grafana)
3. Add gateway field after grafana
4. Use default_factory for proper initialization

### Step 5: Update Component Config Helper in BaseComponentBuilder

1. Open `operator/src/oculus_operator/builders/base.py`
2. Locate the `_get_component_config` method
3. Add gateway case:

```python
def _get_component_config(self, spec: OculusSpec):
    """Get component config from spec."""
    # ... existing conditions ...
    elif self.component_name == 'gateway':
        return spec.gateway
    return None
```

### Step 6: Test Model Validation

Create a test script or use Python REPL:

```python
from oculus_operator.models import OculusSpec, GatewayConfig

# Test 1: Default gateway config
spec = OculusSpec(
    storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
)
print(spec.gateway)  # Should show default gateway config

# Test 2: Custom gateway config
spec = OculusSpec(
    storage={'s3': {'endpoint': 'http://minio:9000', 'bucketName': 'test'}},
    gateway={
        'enabled': True,
        'replicas': 5,
        'mtls': {
            'enabled': True,
            'caSecretName': 'my-ca',
            'serverCertSecretName': 'my-cert',
            'clientAuth': 'RequireAndVerifyClientCert'
        }
    }
)
print(spec.gateway.mtls.enabled)  # Should be True
print(spec.gateway.mtls.ca_secret_name)  # Should be 'my-ca'

# Test 3: Serialization to CRD format (camelCase)
crd_dict = spec.to_crd_dict()
print(crd_dict['gateway']['mtls']['caSecretName'])  # Should use camelCase

# Test 4: Invalid client auth mode (should raise error)
try:
    GatewayMTLSConfig(
        enabled=True,
        caSecretName='test',
        serverCertSecretName='test',
        clientAuth='InvalidMode'
    )
except ValueError as e:
    print(f"Validation error caught: {e}")  # Should catch error
```

## Validation Checklist

- [ ] All gateway model classes created
- [ ] All fields have correct types
- [ ] All aliases properly defined (snake_case ↔ camelCase)
- [ ] ConfigDict set for all models
- [ ] Validator added for client_auth
- [ ] GatewayConfig extends ComponentConfig
- [ ] Gateway field added to OculusSpec
- [ ] Default values match CRD defaults
- [ ] _get_component_config updated in base.py
- [ ] Models can be imported without errors
- [ ] Test script validates correctly
- [ ] Serialization produces camelCase keys
- [ ] Deserialization accepts both snake_case and camelCase

## Testing Commands

```bash
# Test Python imports
cd operator/src
python3 -c "from oculus_operator.models import GatewayConfig, OculusSpec; print('Import successful')"

# Run unit tests (if available)
cd operator
pytest tests/test_models.py -v -k gateway

# Test with real CRD data
python3 << 'EOF'
from oculus_operator.models import OculusSpec
import yaml

spec_dict = {
    'namespace': 'oculus',
    'storage': {
        's3': {
            'endpoint': 'http://minio:9000',
            'bucketName': 'oculus-data'
        }
    },
    'gateway': {
        'enabled': True,
        'replicas': 3,
        'ingress': {
            'enabled': True,
            'className': 'nginx',
            'host': 'oculus.example.com'
        }
    }
}

spec = OculusSpec(**spec_dict)
print(yaml.dump(spec.to_crd_dict()))
EOF
```

## Common Issues and Solutions

### Issue: Import errors for new models
**Solution**: Check class names match exactly, ensure proper indentation

### Issue: Alias not working
**Solution**: Verify `model_config = ConfigDict(populate_by_name=True)` is present

### Issue: Default factory not working
**Solution**: Use `default_factory=ClassName` not `default=ClassName()`

### Issue: Validator not triggered
**Solution**: Ensure decorator is `@field_validator('field_name')` not `@validator`

### Issue: Circular import
**Solution**: Ensure models are defined in dependency order (dependencies first)

## Expected Output

After completion:
1. All gateway models can be imported
2. OculusSpec includes gateway field
3. Validation works for gateway config
4. Serialization produces correct camelCase
5. Invalid configurations raise ValidationError

## Next Steps

After completing this task:
1. Run tests to validate models
2. Update any existing tests that check OculusSpec
3. Proceed to next prompt: `03_builder_prompt.md`

## References

- Complete model definitions: `feature_planning/gateway/CRD_SPEC.md`
- Existing models: `operator/src/oculus_operator/models.py`
- Pydantic documentation: https://docs.pydantic.dev/latest/
- Example component builder: `operator/src/oculus_operator/builders/mimir_builder.py`

