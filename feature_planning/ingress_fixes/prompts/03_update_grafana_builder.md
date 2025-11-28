# Prompt 03: Update GrafanaBuilder to Use IngressGenerator

## Objective

Update `GrafanaBuilder` to use the new `IngressGenerator` and `IngressSpec` instead of returning a raw dictionary for ingress resources.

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

Use `IngressGenerator` to return a proper `client.V1Ingress` object:

```python
def _build_ingress(self, namespace: str, spec: OculusSpec) -> Optional[client.V1Ingress]:
    ingress_spec = IngressSpec(...)
    return self.ingress_gen.generate(ingress_spec)  # Returns V1Ingress
```

## Implementation Steps

### Step 1: Update Imports

```python
# Add these imports at the top of grafana_builder.py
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
class GrafanaBuilder(BaseComponentBuilder):
    def __init__(self):
        """Initialize Grafana builder."""
        super().__init__("grafana")
        self.configmap_gen = ConfigMapGenerator()
        self.deployment_gen = DeploymentGenerator()
        self.service_gen = ServiceGenerator()
        self.sa_gen = ServiceAccountGenerator()
        self.role_gen = RoleGenerator()
        self.rb_gen = RoleBindingGenerator()
        self.ingress_gen = IngressGenerator()  # ADD THIS
        self.renderer: Optional[GrafanaRenderer] = None
```

### Step 3: Refactor _build_ingress Method

```python
def _build_ingress(
    self, namespace: str, spec: OculusSpec
) -> Optional[client.V1Ingress]:
    """
    Build Kubernetes Ingress resource for Grafana.

    Handles both root path and subpath deployments. For subpath deployments:
    - Adds appropriate path rewriting annotations (NGINX-specific)
    - Uses regex pattern for proper path matching

    Args:
        namespace: Kubernetes namespace
        spec: OculusSpec with platform configuration

    Returns:
        V1Ingress resource or None if host is not specified
    """
    # Validate configuration
    if not spec.grafana.ingress.host:
        logger.warning(
            f"Grafana ingress enabled for '{self.component_name}' but no host specified. "
            "Skipping ingress creation. Please set 'grafana.ingress.host' in OculusPlatform spec."
        )
        return None

    # Determine path based on pathPrefix
    path = spec.grafana.ingress.path_prefix if spec.grafana.ingress.path_prefix else "/"

    # For NGINX with subpath, use regex pattern for proper path matching
    path_type = spec.grafana.ingress.path_type
    if spec.grafana.ingress.path_prefix and spec.grafana.ingress.class_name == "nginx":
        path = f"{spec.grafana.ingress.path_prefix}(/|$)(.*)"
        path_type = "ImplementationSpecific"
        logger.debug(f"Using NGINX regex path pattern: {path}")

    # Prepare annotations
    annotations = dict(spec.grafana.ingress.annotations) if spec.grafana.ingress.annotations else {}

    # Add default path rewrite annotations for NGINX subpath deployment
    if spec.grafana.ingress.path_prefix and spec.grafana.ingress.class_name == "nginx":
        if "nginx.ingress.kubernetes.io/rewrite-target" not in annotations:
            annotations["nginx.ingress.kubernetes.io/rewrite-target"] = "/$2"
        if "nginx.ingress.kubernetes.io/configuration-snippet" not in annotations:
            annotations["nginx.ingress.kubernetes.io/configuration-snippet"] = (
                f"rewrite ^({spec.grafana.ingress.path_prefix})$ $1/ redirect;"
            )
        logger.info(
            f"Added NGINX path rewriting annotations for subpath: {spec.grafana.ingress.path_prefix}"
        )

    # Build labels
    labels = {
        **self.get_base_labels(),
        "app.kubernetes.io/component": "grafana-ingress",
    }
    if spec.grafana.ingress.labels:
        labels.update(spec.grafana.ingress.labels)

    # Build TLS configuration
    tls = None
    if spec.grafana.ingress.tls and spec.grafana.ingress.tls.enabled:
        if not spec.grafana.ingress.tls.secret_name:
            logger.warning(
                f"Grafana ingress TLS enabled for '{self.component_name}' but no secretName specified. "
                "Ingress will be created without TLS configuration."
            )
        else:
            tls = [
                IngressTLS(
                    hosts=[spec.grafana.ingress.host],
                    secret_name=spec.grafana.ingress.tls.secret_name,
                )
            ]

    # Create IngressSpec
    ingress_spec = IngressSpec(
        name=f"{self.component_name}-ingress",
        namespace=namespace,
        labels=labels,
        annotations=annotations if annotations else None,
        ingress_class_name=spec.grafana.ingress.class_name,
        rules=[
            IngressRule(
                host=spec.grafana.ingress.host,
                paths=[
                    IngressPath(
                        path=path,
                        path_type=path_type,
                        backend=IngressServiceBackend(
                            name=self.component_name,
                            port_number=3000,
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
        f"Built Ingress resource for '{self.component_name}': "
        f"host={spec.grafana.ingress.host}, path={path}, "
        f"class={spec.grafana.ingress.class_name}, "
        f"subpath={bool(spec.grafana.ingress.path_prefix)}, "
        f"tls={bool(tls)}"
    )

    return ingress
```

### Step 4: Update Type Hint in build_all

The return type is already `List[Any]`, but ensure ingress handling is correct:

```python
def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
    """Build all Grafana resources."""
    if not self.is_enabled(spec):
        self.logger.info("Grafana is disabled, skipping resource generation")
        return []

    self.renderer = GrafanaRenderer(namespace, spec)

    resources = []
    resources.extend(self._build_rbac(namespace, spec))
    resources.extend(self._build_configmaps(namespace, spec))
    resources.append(self._build_deployment(namespace, spec))
    resources.append(self._build_service(namespace, spec))

    # Ingress (if enabled) - now returns V1Ingress
    if spec.grafana.ingress and spec.grafana.ingress.enabled:
        ingress = self._build_ingress(namespace, spec)
        if ingress:
            resources.append(ingress)  # V1Ingress object

    self.logger.info(
        f"Built {len(resources)} Grafana resources for namespace {namespace}"
    )
    return resources
```

## Verification

### Unit Test

```python
# tests/test_builders/test_grafana_builder.py

def test_build_ingress_returns_v1ingress():
    """Test that _build_ingress returns V1Ingress, not dict."""
    from kubernetes import client
    from oculus_operator.builders.grafana_builder import GrafanaBuilder
    from oculus_operator.models import OculusSpec
    from unittest.mock import MagicMock
    
    builder = GrafanaBuilder()
    
    # Create mock spec with ingress enabled
    spec = MagicMock(spec=OculusSpec)
    spec.grafana.enabled = True
    spec.grafana.ingress.enabled = True
    spec.grafana.ingress.host = "oculus.localhost"
    spec.grafana.ingress.path_prefix = "/grafana"
    spec.grafana.ingress.class_name = "traefik"
    spec.grafana.ingress.path_type = "Prefix"
    spec.grafana.ingress.annotations = {}
    spec.grafana.ingress.labels = {}
    spec.grafana.ingress.tls = None
    
    ingress = builder._build_ingress("oculus-01", spec)
    
    # Verify it's a V1Ingress, not a dict
    assert isinstance(ingress, client.V1Ingress)
    assert ingress.metadata.name == "grafana-ingress"
    assert ingress.metadata.namespace == "oculus-01"
    assert ingress.spec.ingress_class_name == "traefik"
```

## Success Criteria

- [ ] `IngressGenerator` imported
- [ ] `self.ingress_gen` initialized in `__init__`
- [ ] `_build_ingress()` refactored to use `IngressSpec`
- [ ] Returns `client.V1Ingress` instead of `dict`
- [ ] All existing functionality preserved (TLS, annotations, subpath)
- [ ] Unit tests passing
- [ ] Integration test: Grafana ingress created in cluster

## References

- [GrafanaBuilder current implementation](../../../operator/oculus_operator/builders/grafana_builder.py)
- [IngressGenerator](../../../operator/oculus_operator/generators/ingress_generator.py)
- [IngressSpec model](../../../operator/oculus_operator/k8s_models/ingress.py)

