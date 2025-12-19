# Prompt 02: Update Component Builders with Role Constants

## Objective

Update all component builders to define their `ROLE` constant and accept `cluster_name` parameter.

## Context

Now that the base builder supports Oculus labels, each component builder needs to:
1. Define its role via the `ROLE` class constant
2. Accept and store the `cluster_name` parameter

## Files to Modify

- `operator/oculus_operator/builders/mimir_builder.py`
- `operator/oculus_operator/builders/loki_builder.py`
- `operator/oculus_operator/builders/tempo_builder.py`
- `operator/oculus_operator/builders/grafana_builder.py`
- `operator/oculus_operator/builders/gateway_builder.py`
- `operator/oculus_operator/builders/consul_builder.py`
- `operator/oculus_operator/builders/minio_builder.py`
- `operator/oculus_operator/builders/alloy_builder.py`

## Role Assignments

| Builder           | ROLE            |
|-------------------|-----------------|
| MimirBuilder      | "metrics"       |
| LokiBuilder       | "logs"          |
| TempoBuilder      | "traces"        |
| GrafanaBuilder    | "visualization" |
| GatewayBuilder    | "gateway"       |
| ConsulBuilder     | "service-mesh"  |
| MinIOBuilder      | "storage"       |
| AlloyBuilder      | "agent"         |

## Changes per Builder

For each builder:

1. Add `ROLE` class constant after class definition:
   ```python
   class MimirBuilder(BaseComponentBuilder):
       """Builder for Mimir component resources."""
       
       # Role for this component
       ROLE = "metrics"
   ```

2. Update `build_all` method signature:
   ```python
   def build_all(self, namespace: str, spec: OculusSpec, cluster_name: Optional[str] = None) -> List[Any]:
   ```

3. Set cluster_name at the start of `build_all`:
   ```python
   # Set cluster name for label generation
   if cluster_name:
       self.cluster_name = cluster_name
   ```

4. Ensure `Optional` is imported from `typing` if not already

## Special Case: AlloyBuilder

The AlloyBuilder has its own `_get_labels()` method. Update it to also call `self.get_oculus_labels()`:

```python
def _get_labels(self) -> Dict[str, str]:
    labels = {
        "app.kubernetes.io/name": "self-monitoring",
        "app.kubernetes.io/component": "alloy",
        "app.kubernetes.io/part-of": "oculus",
        "app.kubernetes.io/managed-by": "oculus-operator",
    }
    # Add Oculus-specific labels
    labels.update(self.get_oculus_labels())
    return labels
```

## Testing

1. Build resources for each component
2. Verify all pods have correct `oculus.io/role` and `oculus.io/component` labels
3. For multi-microservice components (Mimir, Loki, Tempo), verify `oculus.io/microservice` label is present

