# Prompt 04: Update GatewayBuilder to Use IngressGenerator

## Objective

Update `GatewayBuilder` to use the new `IngressGenerator` and `IngressSpec` instead of returning a raw dictionary for ingress resources.

## Current Issue

The current implementation returns a Python dictionary:

```python
def _build_ingress(self, namespace: str, spec: OculusSpec) -> Optional[Dict]:
    ingress = {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "Ingress",
        # ...
    }
    return ingress  # Returns dict - ResourceApplier can't handle this!
```

## Target Implementation

Use `IngressGenerator` to return a proper `client.V1Ingress` object.

## Implementation Steps

### Step 1: Update Imports

```python
# Add these imports at the top of gateway_builder.py
from kubernetes import client  # For type hint
from oculus_operator.generators import IngressGenerator  # New import
from oculus_operator.k8s_models.ingress import (
    IngressSpec,
    IngressRule,
    IngressPath,
    IngressServiceBackend,
    IngressTLS,
)
```

### Step 2: Initialize IngressGenerator

```python
class GatewayBuilder(BaseComponentBuilder):
    def __init__(self):
        """Initialize Gateway builder."""
        super().__init__("gateway")
        self.configmap_gen = ConfigMapGenerator()
        self.deployment_gen = DeploymentGenerator()
        self.service_gen = ServiceGenerator()
        self.sa_gen = ServiceAccountGenerator()
        self.role_gen = RoleGenerator()
        self.rb_gen = RoleBindingGenerator()
        self.ingress_gen = IngressGenerator()  # ADD THIS
```

### Step 3: Refactor _build_ingress Method

```python
def _build_ingress(
    self, namespace: str, spec: OculusSpec
) -> Optional[client.V1Ingress]:
    """
    Build Kubernetes Ingress resource for Gateway.

    Creates an Ingress resource to provide external access to the Gateway.
    Supports custom annotations, labels, TLS configuration, and path prefixes.

    Args:
        namespace: Kubernetes namespace
        spec: OculusSpec with platform configuration

    Returns:
        V1Ingress resource or None if host is not specified
    """
    # Validate configuration
    if not spec.gateway.ingress.host:
        logger.warning(
            f"Gateway ingress enabled for 'oculus-{self.component_name}' but no host specified. "
            "Skipping ingress creation. Please set 'gateway.ingress.host' in OculusPlatform spec."
        )
        return None

    # Determine the path for the ingress
    path = spec.gateway.ingress.path_prefix if spec.gateway.ingress.path_prefix else "/"

    # Build labels
    labels = {
        **self.get_base_labels(),
        "app.kubernetes.io/component": "gateway-ingress",
    }
    if spec.gateway.ingress.labels:
        labels.update(spec.gateway.ingress.labels)

    # Prepare annotations
    annotations = dict(spec.gateway.ingress.annotations) if spec.gateway.ingress.annotations else None

    # Build TLS configuration
    tls = None
    if spec.gateway.ingress.tls and spec.gateway.ingress.tls.enabled:
        if not spec.gateway.ingress.tls.secret_name:
            logger.warning(
                f"Gateway ingress TLS enabled for 'oculus-{self.component_name}' but no secretName specified. "
                "Ingress will be created without TLS configuration."
            )
        else:
            tls = [
                IngressTLS(
                    hosts=[spec.gateway.ingress.host],
                    secret_name=spec.gateway.ingress.tls.secret_name,
                )
            ]

    # Create IngressSpec
    ingress_spec = IngressSpec(
        name=f"oculus-{self.component_name}-ingress",
        namespace=namespace,
        labels=labels,
        annotations=annotations,
        ingress_class_name=spec.gateway.ingress.class_name,
        rules=[
            IngressRule(
                host=spec.gateway.ingress.host,
                paths=[
                    IngressPath(
                        path=path,
                        path_type=spec.gateway.ingress.path_type,
                        backend=IngressServiceBackend(
                            name=f"oculus-{self.component_name}",
                            port_number=80,
                        ),
                    ),
                ],
            ),
        ],
        tls=tls,
    )

    # Generate V1Ingress using generator
    ingress = self.ingress_gen.generate(ingress_spec)

    logger.info(
        f"Built Ingress resource for 'oculus-{self.component_name}': "
        f"host={spec.gateway.ingress.host}, path={path}, "
        f"class={spec.gateway.ingress.class_name}, "
        f"tls={bool(tls)}"
    )

    return ingress
```

### Step 4: Ensure build_all Handles V1Ingress

```python
def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
    """Build all Gateway resources."""
    if not self.is_enabled(spec):
        self.logger.info("Gateway is disabled, skipping resource generation")
        return []

    resources = []

    # RBAC
    resources.extend(self._build_rbac(namespace, spec))

    # ConfigMaps
    resources.append(self._build_static_config_map(namespace, spec))
    resources.append(self._build_dynamic_config_map(namespace, spec))

    # Deployment
    resources.append(self._build_deployment(namespace, spec))

    # Services
    resources.append(self._build_service(namespace, spec))
    resources.append(self._build_metrics_service(namespace, spec))

    # Ingress (if enabled) - now returns V1Ingress
    if spec.gateway.ingress and spec.gateway.ingress.enabled:
        ingress = self._build_ingress(namespace, spec)
        if ingress:
            resources.append(ingress)  # V1Ingress object

    self.logger.info(
        f"Built {len(resources)} Gateway resources for namespace {namespace}"
    )
    return resources
```

## Verification

### Unit Test

```python
# tests/test_builders/test_gateway_builder.py

def test_build_ingress_returns_v1ingress():
    """Test that _build_ingress returns V1Ingress, not dict."""
    from kubernetes import client
    from oculus_operator.builders.gateway_builder import GatewayBuilder
    from oculus_operator.models import OculusSpec
    from unittest.mock import MagicMock
    
    builder = GatewayBuilder()
    
    # Create mock spec with ingress enabled
    spec = MagicMock(spec=OculusSpec)
    spec.gateway.enabled = True
    spec.gateway.ingress.enabled = True
    spec.gateway.ingress.host = "oculus.localhost"
    spec.gateway.ingress.path_prefix = "/api"
    spec.gateway.ingress.class_name = "traefik"
    spec.gateway.ingress.path_type = "Prefix"
    spec.gateway.ingress.annotations = {"key": "value"}
    spec.gateway.ingress.labels = {"env": "test"}
    spec.gateway.ingress.tls = None
    
    ingress = builder._build_ingress("oculus-01", spec)
    
    # Verify it's a V1Ingress, not a dict
    assert isinstance(ingress, client.V1Ingress)
    assert ingress.metadata.name == "oculus-gateway-ingress"
    assert ingress.metadata.namespace == "oculus-01"
    assert ingress.spec.ingress_class_name == "traefik"
    assert ingress.metadata.annotations["key"] == "value"
```

## Full Updated File

For reference, the complete updated `_build_ingress` method signature changes:

```python
# Before
def _build_ingress(self, namespace: str, spec: OculusSpec) -> Optional[Dict]:

# After
def _build_ingress(self, namespace: str, spec: OculusSpec) -> Optional[client.V1Ingress]:
```

## Success Criteria

- [ ] `IngressGenerator` imported
- [ ] `self.ingress_gen` initialized in `__init__`
- [ ] `_build_ingress()` refactored to use `IngressSpec`
- [ ] Returns `client.V1Ingress` instead of `dict`
- [ ] All existing functionality preserved (TLS, annotations, labels)
- [ ] Unit tests passing
- [ ] Integration test: Gateway ingress created in cluster

## References

- [GatewayBuilder current implementation](../../../operator/oculus_operator/builders/gateway_builder.py)
- [IngressGenerator](../../../operator/oculus_operator/generators/ingress_generator.py)
- [IngressSpec model](../../../operator/oculus_operator/k8s_models/ingress.py)

