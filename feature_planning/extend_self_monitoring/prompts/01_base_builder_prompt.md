# Prompt 01: Update Base Builder with Label Infrastructure

## Objective

Update the base component builder to support Oculus-specific labels for auto-discovery by the self-monitoring agent.

## Context

The self-monitoring agent (Grafana Alloy) needs to automatically discover all Oculus components in the namespace. Currently, discovery is limited to pods with `app.kubernetes.io/part-of: oculus`. We need to add more granular labels for filtering by cluster, role, and component.

## Files to Modify

- `operator/oculus_operator/builders/base.py`

## Requirements

1. Add a `COMPONENT_ROLES` dictionary mapping component names to their roles:
   - mimir → metrics
   - loki → logs  
   - tempo → traces
   - grafana → visualization
   - gateway → gateway
   - consul → service-mesh
   - minio → storage
   - self-monitoring → agent

2. Add `ROLE` class attribute that can be overridden by subclasses

3. Add `cluster_name` property with getter/setter to store the cluster name

4. Add `role` property that returns the component's role

5. Update `build_all` abstract method signature:
   ```python
   @abstractmethod
   def build_all(self, namespace: str, spec: OculusSpec, cluster_name: Optional[str] = None) -> List[Any]:
   ```

6. Create `get_oculus_labels()` method that returns:
   ```python
   {
       'oculus.io/component': self.component_name,
       'oculus.io/role': self.role,
       'oculus.io/cluster': self._cluster_name,  # if set
       'oculus.io/microservice': microservice,   # if provided
   }
   ```

7. Update `get_base_labels()` to merge standard k8s labels with Oculus labels

8. Update `get_selector_labels()` to use minimal stable labels (just `app` and optional `microservice`)

## Expected Outcome

After this change, any component builder that inherits from `BaseComponentBuilder` will automatically include `oculus.io/*` labels on all generated resources when `get_base_labels()` is called.

## Testing

1. Create a test spec and build resources
2. Verify labels include both `app.kubernetes.io/*` and `oculus.io/*` prefixes
3. Verify `oculus.io/cluster` is only present when cluster_name is set

