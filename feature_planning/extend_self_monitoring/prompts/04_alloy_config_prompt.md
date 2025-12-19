# Prompt 04: Enhance Alloy River Configuration

## Objective

Update the Alloy River configuration generator to use the new `oculus.io/*` labels for auto-discovery and enrichment.

## Context

The Grafana Alloy agent discovers Oculus pods using Kubernetes service discovery. Now that all pods have `oculus.io/*` labels, we need to:
1. Add relabeling rules to extract these labels as metric/log labels
2. Include cluster name in log processing
3. Set job names based on component labels

## Files to Modify

- `operator/oculus_operator/configs/alloy/river_config.py`
- `operator/oculus_operator/renderers/alloy_renderer.py`

## Requirements

### river_config.py

1. Add `cluster_name: Optional[str] = None` parameter to `__init__`

2. Update `_render_header()` to include cluster name if set

3. Update `_render_relabel()` to extract Oculus labels:
   ```river
   // Add oculus_cluster label from oculus.io/cluster
   rule {
     source_labels = ["__meta_kubernetes_pod_label_oculus_io_cluster"]
     target_label  = "oculus_cluster"
   }

   // Add oculus_role label from oculus.io/role
   rule {
     source_labels = ["__meta_kubernetes_pod_label_oculus_io_role"]
     target_label  = "oculus_role"
   }

   // Add oculus_component label from oculus.io/component
   rule {
     source_labels = ["__meta_kubernetes_pod_label_oculus_io_component"]
     target_label  = "oculus_component"
   }

   // Add oculus_microservice label from oculus.io/microservice
   rule {
     source_labels = ["__meta_kubernetes_pod_label_oculus_io_microservice"]
     target_label  = "oculus_microservice"
     regex         = "(.+)"
   }
   ```

4. Update `_render_logs_source()` to include cluster in static labels:
   ```river
   stage.static_labels {
     values = {
       cluster         = "{cluster_name_or_env}",
       oculus_cluster  = "{cluster_name_or_env}",
     }
   }
   ```

5. Update job name relabeling to use `oculus_component`:
   ```river
   rule {
     source_labels = ["__meta_kubernetes_pod_label_oculus_io_component"]
     target_label  = "job"
     regex         = "(.+)"
     replacement   = "oculus-$1"
   }
   ```

### alloy_renderer.py

1. Update `__init__` to accept `cluster_name`:
   ```python
   def __init__(self, namespace: str, spec: OculusSpec, cluster_name: Optional[str] = None):
       super().__init__(namespace, spec)
       self.cluster_name = cluster_name
   ```

2. Pass `cluster_name` when creating `AlloyRiverConfig`:
   ```python
   config = AlloyRiverConfig(
       namespace=self.namespace,
       # ... other params ...
       cluster_name=self.cluster_name,
   )
   ```

## Label Conversion

Kubernetes label names are converted in Prometheus relabeling:
- `oculus.io/cluster` → `__meta_kubernetes_pod_label_oculus_io_cluster`
- The dots and slashes are replaced with underscores

## Testing

1. Generate Alloy config and verify relabeling rules
2. Deploy and check that scraped metrics have `oculus_cluster`, `oculus_role`, `oculus_component` labels
3. Check logs include `oculus_cluster` in labels

