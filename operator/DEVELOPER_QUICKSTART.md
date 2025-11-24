# Oculus Operator - Developer Quick Start Guide

This is a quick reference guide for developers working on the Oculus operator.

## Project Structure

```
operator/
├── src/
│   └── oculus_operator/
│       ├── __init__.py
│       ├── main.py              # Entry point, Kopf setup
│       ├── handlers.py          # Event handlers (create, update, delete, timer, validate)
│       ├── models.py             # Pydantic models (Spec, Status)
│       ├── oculus_handler.py     # OculusPlatform management logic
│       ├── tenant_handler.py    # Tenant management logic
│       ├── serialization.py     # camelCase ↔ snake_case conversion
│       ├── metrics.py           # Prometheus metrics
│       └── metrics_server.py    # Metrics HTTP server
├── k8s/
│   ├── crd.yaml                 # CustomResourceDefinitions
│   ├── rbac.yaml                # RBAC permissions
│   ├── deployment.yaml          # Operator deployment
│   ├── webhook.yaml             # Webhook configuration
│   └── cert-manager.yaml       # Certificate management
├── examples/
│   ├── oculus-platform.yaml     # Example OculusPlatform
│   └── tenant.yaml              # Example Tenant
├── requirements.txt             # Python dependencies
├── Dockerfile                   # Operator container image
└── README.md                    # User documentation
```

## Key Concepts

### 1. Event Handlers

Kopf decorators that respond to Kubernetes events:

```python
@kopf.on.create('oculus.io', 'v1', 'oculusplatforms')  # Resource created
@kopf.on.update('oculus.io', 'v1', 'oculusplatforms')  # Resource updated
@kopf.on.delete('oculus.io', 'v1', 'oculusplatforms')  # Resource deleted
@kopf.on.validate('oculus.io', 'v1', 'oculusplatforms') # Webhook validation
@kopf.timer('oculus.io', 'v1', 'oculusplatforms', interval=30)  # Periodic check
```

### 2. Serialization

Kubernetes uses camelCase, Python uses snake_case:

```python
from .serialization import from_crd_dict, to_crd_dict

# Convert from Kubernetes (camelCase) to Python (snake_case)
oculus_spec = from_crd_dict(OculusSpec, spec)

# Convert from Python (snake_case) to Kubernetes (camelCase)
status_dict = to_crd_dict(status)
```

### 3. Pydantic Models

All specs and statuses are Pydantic models with validation:

```python
class OculusSpec(BaseModel):
    namespace: str = Field(default="oculus")
    storage: StorageConfig = Field(...)
    # ... more fields
```

### 4. Managers

Business logic is in manager classes:

- `OculusDeploymentManager`: Manages platform deployment
- `TenantManager`: Manages tenant resources

## Common Tasks

### Adding a New Field to OculusPlatform

1. **Update Model** (`models.py`):
```python
class OculusSpec(BaseModel):
    # ... existing fields ...
    new_field: str = Field(default="default", description="New field")
```

2. **Update CRD** (`k8s/crd.yaml`):
```yaml
spec:
  properties:
    # ... existing properties ...
    newField:
      type: string
      default: default
```

3. **Use in Handler** (`handlers.py` or `oculus_handler.py`):
```python
oculus_spec = from_crd_dict(OculusSpec, spec)
value = oculus_spec.new_field
```

### Adding Validation

```python
@kopf.on.validate('oculus.io', 'v1', 'oculusplatforms')
def validate_oculus_platform(spec: Dict[str, Any], ...):
    oculus_spec = from_crd_dict(OculusSpec, spec)
    
    # Add custom validation
    if oculus_spec.new_field == "invalid":
        raise kopf.AdmissionError("newField cannot be 'invalid'", code=400)
```

### Checking Component Status

```python
def get_component_status(self, namespace: str, component: str) -> str:
    try:
        if component == "grafana":
            deployment = self.apps_v1.read_namespaced_deployment(
                name=component, namespace=namespace
            )
            ready = deployment.status.ready_replicas
            expected = deployment.spec.replicas
            if ready == expected:
                return "Ready"
            elif ready > 0:
                return "PartiallyReady"
            else:
                return "NotReady"
        else:
            # Similar for StatefulSets
            ...
    except ApiException as e:
        if e.status == 404:
            return "NotDeployed"
        return "Unknown"
```

### Creating Kubernetes Resources

```python
from kubernetes import client

# Create a Secret
secret = client.V1Secret(
    metadata=client.V1ObjectMeta(
        name="my-secret",
        namespace="oculus"
    ),
    type="Opaque",
    string_data={
        "key": "value"
    }
)
self.core_v1.create_namespaced_secret(
    namespace="oculus",
    body=secret
)
```

### Recording Metrics

```python
from .metrics import (
    record_resource_operation,
    record_error,
    update_oculus_platform_status
)

# Record operation
record_resource_operation("oculusplatform", "create", "success", duration)

# Record error
record_error("handler_exception", "oculusplatform")

# Update status metric
update_oculus_platform_status(name, namespace, "Ready")
```

## Development Workflow

### 1. Local Development

```bash
# Install dependencies
cd operator
uv sync

# Run operator locally
uv run python -m oculus_operator.main

# In another terminal, apply test resources
kubectl apply -f examples/crd/oculus-platform.yaml
```

### 2. Testing Changes

```bash
# Check logs
# Operator logs appear in the terminal where you ran it

# Check resource status
kubectl get oculusplatform -o yaml
kubectl get tenants -o yaml

# Check events
kubectl describe oculusplatform <name>
```

### 3. Building and Deploying

```bash
# Build Docker image
docker build -t oculus-operator:latest operator/

# Deploy to cluster
kubectl apply -k operator/k8s/

# Check operator logs
kubectl logs -n oculus-operator deployment/oculus-operator -f
```

## Debugging

### Enable Debug Logging

```python
# In main.py
logging.basicConfig(
    level=logging.DEBUG,  # Change from INFO
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

### Common Issues

1. **Validation Errors**: Check Pydantic model validation
2. **RBAC Errors**: Check `k8s/rbac.yaml` permissions
3. **Webhook Errors**: Check certificates and webhook service
4. **Status Not Updating**: Check timer is running (every 30s)

### Useful Commands

```bash
# Check operator pod
kubectl get pods -n oculus-operator

# View logs
kubectl logs -n oculus-operator deployment/oculus-operator -f

# Check CRDs
kubectl get crd | grep oculus

# Check webhook
kubectl get validatingwebhookconfiguration | grep oculus

# Check metrics
kubectl port-forward -n oculus-operator deployment/oculus-operator 9090:9090
curl http://localhost:9090/metrics
```

## Code Style

- Use type hints for all function parameters and return values
- Use Pydantic models for all data structures
- Use `logger` for all logging (not `print`)
- Use `kopf.PermanentError` for unrecoverable errors
- Always update status after operations
- Always record metrics for operations

## Testing Checklist

Before submitting changes:

- [ ] Code runs locally without errors
- [ ] Pydantic validation works correctly
- [ ] Webhook validation works (if changed)
- [ ] Status updates correctly
- [ ] Metrics are recorded
- [ ] Logs are informative
- [ ] CRD schema is updated (if needed)
- [ ] Examples work with changes

## Resources

- [Kopf Documentation](https://kopf.readthedocs.io/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [Kubernetes Python Client](https://github.com/kubernetes-client/python)

