# Prompt 04: Renderer Updates

## Objective

Update Loki and Mimir renderers to pass the replica count from the CRD spec to the configuration generators.

## Files to Modify

1. `operator/oculus_operator/renderers/base.py`
2. `operator/oculus_operator/renderers/loki_renderer.py`
3. `operator/oculus_operator/renderers/mimir_renderer.py`

## Changes Required

### Base Renderer (base.py)

Add a new helper method to extract replica count from spec:

```python
def get_component_replicas(self, component: str) -> int:
    """Get replica count for a component.
    
    Args:
        component: Component name (e.g., 'loki', 'mimir', 'tempo')
        
    Returns:
        Number of replicas configured for the component
    """
    component_map = {
        'loki': self.spec.loki,
        'mimir': self.spec.mimir,
        'tempo': self.spec.tempo,
        'grafana': self.spec.grafana,
        'gateway': self.spec.gateway,
    }
    
    config = component_map.get(component)
    if config and hasattr(config, 'replicas'):
        return config.replicas
    return 3  # Default replica count
```

### Loki Renderer (loki_renderer.py)

Update all 5 render methods to pass `replicas` parameter:

**Before:**
```python
def _render_distributor(self) -> str:
    config = LokiDistributorFullConfig.from_oculus_spec(
        namespace=self.namespace,
        auth_enabled=self.get_auth_enabled(),
        s3_endpoint=self.get_s3_endpoint(),
        bucket_name=self.get_bucket_name("loki", "loki-data"),
        s3_region=self.get_s3_region(),
        s3_force_path_style=self.get_s3_force_path_style(),
    )
    return config.to_yaml()
```

**After:**
```python
def _render_distributor(self) -> str:
    config = LokiDistributorFullConfig.from_oculus_spec(
        namespace=self.namespace,
        auth_enabled=self.get_auth_enabled(),
        s3_endpoint=self.get_s3_endpoint(),
        bucket_name=self.get_bucket_name("loki", "loki-data"),
        s3_region=self.get_s3_region(),
        replicas=self.get_component_replicas("loki"),  # NEW
        s3_force_path_style=self.get_s3_force_path_style(),
    )
    return config.to_yaml()
```

Apply to all 5 methods:
- `_render_distributor()`
- `_render_ingester()`
- `_render_querier()`
- `_render_query_frontend()`
- `_render_compactor()`

### Mimir Renderer (mimir_renderer.py)

Update 3 render methods to pass `replicas` parameter:

**Before:**
```python
def _render_distributor(self) -> str:
    config = MimirDistributorFullConfig.from_oculus_spec(
        namespace=self.namespace,
        multitenancy_enabled=self.get_multitenancy_enabled(),
        s3_endpoint=self.get_s3_endpoint(),
        bucket_name=self.get_bucket_name("mimir", "mimir-data"),
        s3_region=self.get_s3_region(),
    )
    return config.to_yaml()
```

**After:**
```python
def _render_distributor(self) -> str:
    config = MimirDistributorFullConfig.from_oculus_spec(
        namespace=self.namespace,
        multitenancy_enabled=self.get_multitenancy_enabled(),
        s3_endpoint=self.get_s3_endpoint(),
        bucket_name=self.get_bucket_name("mimir", "mimir-data"),
        s3_region=self.get_s3_region(),
        replicas=self.get_component_replicas("mimir"),  # NEW
    )
    return config.to_yaml()
```

Apply to 3 methods:
- `_render_distributor()`
- `_render_ingester()`
- `_render_querier()`

**Note**: Query-frontend, query-scheduler, store-gateway, and compactor do NOT need replication_factor, so they don't need the replicas parameter.

## Validation

After changes:
1. Base renderer has `get_component_replicas()` method
2. All Loki render methods pass `replicas` parameter
3. Three Mimir render methods pass `replicas` parameter
4. Other Mimir components remain unchanged

## Testing

Test config generation with different replica counts:

```bash
# Generate configs with replicas=1
python -m oculus_operator.cli generate-config \
  --component loki --namespace test --replicas 1

# Generate configs with replicas=3
python -m oculus_operator.cli generate-config \
  --component loki --namespace test --replicas 3

# Generate configs with replicas=5
python -m oculus_operator.cli generate-config \
  --component loki --namespace test --replicas 5
```

Verify YAML output contains correct `replication_factor` value.

