# Agent Prompts for Manifest Generation Implementation

This document contains detailed prompts for AI agents to implement the dynamic manifest generation system. Each prompt is self-contained and can be used independently.

## Prompt 1: Phase 1 - Pydantic Models for Kubernetes Resources

**Context**: We need to create Pydantic models that represent Kubernetes resources. These models will be used to generate Kubernetes manifests dynamically.

**Task**: Create Pydantic models for Kubernetes resources in the operator.

**Requirements**:
1. Create the following directory structure:
   ```
   operator/src/oculus_operator/k8s_models/
   ├── __init__.py
   ├── base.py
   ├── deployment.py
   ├── statefulset.py
   ├── service.py
   ├── configmap.py
   └── rbac.py
   ```

2. In `base.py`, create base models:
   - `ContainerSpec`: Represents a container specification
     - Fields: name, image, args, env (List[EnvVarSpec]), resources (ResourceConfig), ports (List[PortSpec]), volume_mounts (List[VolumeMountSpec]), probes (ProbeConfig)
   - `EnvVarSpec`: Environment variable specification
     - Fields: name, value (optional), value_from (optional, for secretKeyRef)
   - `PortSpec`: Container port specification
     - Fields: name, container_port, protocol (default: "TCP")
   - `VolumeMountSpec`: Volume mount specification
     - Fields: name, mount_path, read_only (optional)
   - `ProbeConfig`: Health probe configuration
     - Fields: liveness (ProbeSpec), readiness (ProbeSpec)
   - `ProbeSpec`: Individual probe specification
     - Fields: http_get (HTTPGetAction), initial_delay_seconds, period_seconds, timeout_seconds
   - `HTTPGetAction`: HTTP GET action for probes
     - Fields: path, port (name or number), scheme (default: "HTTP")
   - `VolumeSpec`: Volume specification
     - Fields: name, config_map (optional), secret (optional), empty_dir (optional)
   - `SecurityContext`: Pod security context
     - Fields: fs_group (optional), run_as_user (optional), run_as_group (optional)
   - `ResourceConfig`: Already exists in models.py, import it

3. In `deployment.py`, create:
   - `DeploymentSpec`: Deployment specification
     - Fields: name, namespace, replicas, selector (Dict[str, str]), template (PodTemplateSpec), labels (Dict[str, str])
   - `PodTemplateSpec`: Pod template specification
     - Fields: containers (List[ContainerSpec]), service_account (optional), security_context (optional), volumes (List[VolumeSpec]), labels (Dict[str, str])

4. In `statefulset.py`, create:
   - `StatefulSetSpec`: StatefulSet specification
     - Fields: name, namespace, replicas, service_name, selector (Dict[str, str]), template (PodTemplateSpec), labels (Dict[str, str]), volume_claim_templates (optional, List[VolumeClaimTemplate])
   - `VolumeClaimTemplate`: Persistent volume claim template
     - Fields: name, storage_class (optional), access_modes (List[str]), resources (StorageResourceRequirements)
   - `StorageResourceRequirements`: Storage resource requirements
     - Fields: requests (Dict[str, str], e.g., {"storage": "10Gi"})

5. In `service.py`, create:
   - `ServiceSpec`: Service specification
     - Fields: name, namespace, selector (Dict[str, str]), ports (List[ServicePort]), type (default: "ClusterIP"), labels (Dict[str, str])
   - `ServicePort`: Service port specification
     - Fields: name, port, target_port (int or str), protocol (default: "TCP")

6. In `configmap.py`, create:
   - `ConfigMapSpec`: ConfigMap specification
     - Fields: name, namespace, data (Dict[str, str]), labels (Dict[str, str])

7. In `rbac.py`, create:
   - `ServiceAccountSpec`: ServiceAccount specification
     - Fields: name, namespace, labels (Dict[str, str])
   - `RoleSpec`: Role specification
     - Fields: name, namespace, rules (List[PolicyRule]), labels (Dict[str, str])
   - `PolicyRule`: Policy rule
     - Fields: api_groups (List[str]), resources (List[str]), verbs (List[str])
   - `RoleBindingSpec`: RoleBinding specification
     - Fields: name, namespace, role_ref (RoleRef), subjects (List[Subject]), labels (Dict[str, str])
   - `RoleRef`: Role reference
     - Fields: api_group, kind, name
   - `Subject`: Subject (user, service account, etc.)
     - Fields: kind, name, namespace (optional)

8. All models should:
   - Use Pydantic v2 syntax
   - Have proper type hints
   - Include Field descriptions
   - Support optional fields where appropriate
   - Use `model_config = ConfigDict(populate_by_name=True)` for camelCase support

9. Import existing models from `models.py` where applicable (ResourceConfig, etc.)

**Files to reference**:
- `operator/src/oculus_operator/models.py` - For ResourceConfig and other existing models
- `k8s/mimir/distributor-deployment.yaml` - Example Deployment structure
- `k8s/mimir/distributor-service.yaml` - Example Service structure
- `k8s/mimir/distributor-configmap.yaml` - Example ConfigMap structure
- `k8s/mimir/rbac.yaml` - Example RBAC structure

**Deliverables**:
- Complete Pydantic models in the specified files
- Proper imports and exports in `__init__.py`
- Type hints and validation
- Documentation strings for all classes and fields

---

## Prompt 2: Phase 2 - Manifest Generators

**Context**: We have Pydantic models for Kubernetes resources. Now we need generators that convert these Pydantic models into Kubernetes client API objects.

**Task**: Create generators that build Kubernetes resources from Pydantic models.

**Requirements**:
1. Create the following directory structure:
   ```
   operator/src/oculus_operator/generators/
   ├── __init__.py
   ├── base.py
   ├── deployment_generator.py
   ├── statefulset_generator.py
   ├── service_generator.py
   ├── configmap_generator.py
   └── rbac_generator.py
   ```

2. In `base.py`, create:
   - `BaseGenerator`: Abstract base class for all generators
     - Abstract method: `generate(spec: BaseModel) -> Any` (returns kubernetes.client resource)
     - Helper methods for common operations (labels, metadata, etc.)

3. In `deployment_generator.py`, create:
   - `DeploymentGenerator(BaseGenerator)`: Generates V1Deployment from DeploymentSpec
     - Method: `generate(spec: DeploymentSpec) -> client.V1Deployment`
     - Convert ContainerSpec to V1Container
     - Convert PodTemplateSpec to V1PodTemplateSpec
     - Convert ResourceConfig to V1ResourceRequirements
     - Convert ProbeConfig to V1Probe
     - Convert EnvVarSpec to V1EnvVar
     - Convert VolumeSpec to V1Volume
     - Convert VolumeMountSpec to V1VolumeMount

4. In `statefulset_generator.py`, create:
   - `StatefulSetGenerator(BaseGenerator)`: Generates V1StatefulSet from StatefulSetSpec
     - Method: `generate(spec: StatefulSetSpec) -> client.V1StatefulSet`
     - Similar conversions as DeploymentGenerator
     - Handle volume_claim_templates (V1PersistentVolumeClaim)

5. In `service_generator.py`, create:
   - `ServiceGenerator(BaseGenerator)`: Generates V1Service from ServiceSpec
     - Method: `generate(spec: ServiceSpec) -> client.V1Service`
     - Convert ServicePort to V1ServicePort

6. In `configmap_generator.py`, create:
   - `ConfigMapGenerator(BaseGenerator)`: Generates V1ConfigMap from ConfigMapSpec
     - Method: `generate(spec: ConfigMapSpec) -> client.V1ConfigMap`

7. In `rbac_generator.py`, create:
   - `ServiceAccountGenerator(BaseGenerator)`: Generates V1ServiceAccount
   - `RoleGenerator(BaseGenerator)`: Generates V1Role
   - `RoleBindingGenerator(BaseGenerator)`: Generates V1RoleBinding

8. All generators should:
   - Use `kubernetes.client` API objects
   - Handle optional fields properly
   - Set proper metadata (name, namespace, labels)
   - Include error handling and logging

**Files to reference**:
- `operator/src/oculus_operator/k8s_models/` - Pydantic models
- `operator/src/oculus_operator/models.py` - OculusSpec, ComponentConfig
- Kubernetes Python client documentation

**Deliverables**:
- Complete generator classes
- Proper error handling
- Logging for debugging
- Type hints and documentation

---

## Prompt 3: Phase 3 - Configuration Templates

**Context**: We need to extract configuration templates from static ConfigMaps and make them dynamic with parameter substitution.

**Task**: Create configuration template system for component configs.

**Requirements**:
1. Create the following directory structure:
   ```
   operator/src/oculus_operator/templates/
   ├── __init__.py
   ├── base.py
   ├── mimir_config.py
   ├── loki_config.py
   ├── tempo_config.py
   ├── grafana_config.py
   └── consul_config.py
   ```

2. In `base.py`, create:
   - `ConfigTemplate`: Abstract base class
     - Abstract method: `render(namespace: str, spec: OculusSpec) -> str`
     - Helper methods for common substitutions

3. In `mimir_config.py`, create templates for each Mimir microservice:
   - `MimirDistributorConfig`: Distributor configuration
   - `MimirIngesterConfig`: Ingester configuration
   - `MimirQuerierConfig`: Querier configuration
   - `MimirQueryFrontendConfig`: Query frontend configuration
   - `MimirStoreGatewayConfig`: Store gateway configuration
   - `MimirCompactorConfig`: Compactor configuration

   Each template should:
   - Accept namespace and spec
   - Replace `${NAMESPACE}` with actual namespace
   - Use Consul host: `consul.{namespace}.svc.cluster.local:8500`
   - Include multitenancy settings from spec
   - Include S3 configuration from spec (with component-specific overrides)
   - Return YAML string

4. In `loki_config.py`, create similar templates for Loki microservices:
   - `LokiDistributorConfig`
   - `LokiIngesterConfig`
   - `LokiQuerierConfig`
   - `LokiQueryFrontendConfig`
   - `LokiCompactorConfig`

5. In `tempo_config.py`, create templates for Tempo microservices:
   - `TempoDistributorConfig`
   - `TempoIngesterConfig`
   - `TempoQuerierConfig`
   - `TempoCompactorConfig`

6. In `grafana_config.py`, create:
   - `GrafanaConfig`: Main Grafana configuration
   - `GrafanaDatasourcesConfig`: Datasources configuration

7. In `consul_config.py`, create:
   - `ConsulConfig`: Consul configuration JSON

8. All templates should:
   - Use f-strings or template substitution
   - Handle optional fields from spec
   - Include proper YAML formatting
   - Support environment variable placeholders (e.g., `${S3_ENDPOINT}`)

**Files to reference**:
- `k8s/mimir/distributor-configmap.yaml` - Example Mimir config
- `k8s/loki/distributor-configmap.yaml` - Example Loki config
- `k8s/tempo/distributor-configmap.yaml` - Example Tempo config
- `k8s/grafana/configmap.yaml` - Example Grafana config
- `k8s/consul/configmap.yaml` - Example Consul config
- `operator/src/oculus_operator/models.py` - OculusSpec structure

**Deliverables**:
- Complete template classes
- Proper namespace substitution
- Support for all configuration options
- Well-formatted YAML output

---

## Prompt 4: Phase 4 - Component Builders

**Context**: We have generators and templates. Now we need builders that orchestrate generating all resources for each component.

**Task**: Create component builders that generate all resources for a component.

**Requirements**:
1. Create the following directory structure:
   ```
   operator/src/oculus_operator/builders/
   ├── __init__.py
   ├── base.py
   ├── mimir_builder.py
   ├── loki_builder.py
   ├── tempo_builder.py
   ├── grafana_builder.py
   ├── consul_builder.py
   └── minio_builder.py
   ```

2. In `base.py`, create:
   - `BaseComponentBuilder`: Abstract base class
     - Abstract method: `build_all(namespace: str, spec: OculusSpec) -> List[Any]`
     - Helper methods for common operations

3. In `mimir_builder.py`, create:
   - `MimirBuilder(BaseComponentBuilder)`: Builds all Mimir resources
     - Method: `build_all(namespace: str, spec: OculusSpec) -> List[Any]`
     - Builds:
       - ServiceAccount, Role, RoleBinding (via RBACGenerator)
       - Distributor: ConfigMap, Deployment, Service
       - Ingester: ConfigMap, StatefulSet, Service
       - Querier: ConfigMap, Deployment, Service
       - Query Frontend: ConfigMap, Deployment, Service
       - Store Gateway: ConfigMap, StatefulSet, Service
       - Compactor: ConfigMap, StatefulSet, Service
     - Uses:
       - ConfigMapGenerator for ConfigMaps
       - DeploymentGenerator for Deployments
       - StatefulSetGenerator for StatefulSets
       - ServiceGenerator for Services
       - RBAC generators for RBAC resources
       - MimirConfig templates for configuration

4. In `loki_builder.py`, create:
   - `LokiBuilder(BaseComponentBuilder)`: Similar structure to MimirBuilder
   - Builds all Loki microservices

5. In `tempo_builder.py`, create:
   - `TempoBuilder(BaseComponentBuilder)`: Similar structure
   - Builds all Tempo microservices

6. In `grafana_builder.py`, create:
   - `GrafanaBuilder(BaseComponentBuilder)`: Builds Grafana resources
   - Builds: ServiceAccount, Role, RoleBinding, ConfigMap, Deployment, Service, Ingress (optional)

7. In `consul_builder.py`, create:
   - `ConsulBuilder(BaseComponentBuilder)`: Builds Consul resources
   - Builds: ServiceAccount, Role, RoleBinding, ConfigMap, StatefulSet, Service

8. In `minio_builder.py`, create:
   - `MinIOBuilder(BaseComponentBuilder)`: Builds MinIO resources
   - Builds: ServiceAccount, Role, RoleBinding, ConfigMap, StatefulSet, Service, Job (create-buckets)

9. Each builder should:
   - Check if component is enabled in spec
   - Use ImageManager to get correct image versions
   - Use ResourceConfig from component config
   - Apply namespace to all resources
   - Set proper labels and selectors
   - Handle component-specific configurations

10. Create `component_builder.py` (orchestrator):
    - `ComponentBuilder`: Orchestrates all component builders
    - Method: `build_all(namespace: str, spec: OculusSpec) -> List[Any]`
    - Calls each component builder based on spec

**Files to reference**:
- `operator/src/oculus_operator/generators/` - All generators
- `operator/src/oculus_operator/templates/` - All templates
- `operator/src/oculus_operator/image_manager.py` - ImageManager
- `operator/src/oculus_operator/models.py` - OculusSpec, ComponentConfig
- `k8s/mimir/` - All Mimir manifests for reference
- `k8s/loki/` - All Loki manifests for reference

**Deliverables**:
- Complete builder classes for all components
- Proper orchestration
- Resource ordering (dependencies)
- Error handling and logging

---

## Prompt 5: Phase 5 - Resource Applier

**Context**: We can generate resources, but we need to apply them to the Kubernetes cluster.

**Task**: Create resource applier that applies generated resources to the cluster.

**Requirements**:
1. Create file:
   ```
   operator/src/oculus_operator/resource_applier.py
   ```

2. Create `ResourceApplier` class:
   - Initialize with Kubernetes API clients (CoreV1Api, AppsV1Api, RbacAuthorizationV1Api, NetworkingV1Api)
   - Method: `apply(resource: Any) -> bool`
     - Detect resource type (V1Deployment, V1StatefulSet, V1Service, V1ConfigMap, etc.)
     - Use appropriate API client
     - Try to read existing resource
     - If exists: patch/update
     - If not exists: create
     - Handle errors gracefully
     - Return success/failure

   - Method: `apply_all(resources: List[Any]) -> Dict[str, bool]`
     - Apply multiple resources
     - Return status for each resource

   - Method: `delete(resource: Any) -> bool`
     - Delete a resource if it exists

   - Method: `delete_all(resources: List[Any]) -> Dict[str, bool]`
     - Delete multiple resources

3. Resource type detection:
   - Use `type()` or `isinstance()` to detect resource type
   - Map to appropriate API method

4. Error handling:
   - Log errors
   - Handle 404 (not found) gracefully
   - Handle 409 (conflict) gracefully
   - Return meaningful error messages

**Files to reference**:
- `operator/src/oculus_operator/oculus_handler.py` - Existing API client usage
- Kubernetes Python client documentation

**Deliverables**:
- Complete ResourceApplier class
- Proper error handling
- Logging
- Type hints and documentation

---

## Prompt 6: Phase 6 - Integration with Operator

**Context**: We have all the pieces. Now integrate manifest generation into the operator.

**Task**: Integrate dynamic manifest generation into the operator handlers.

**Requirements**:
1. Modify `operator/src/oculus_operator/oculus_handler.py`:
   - Add method: `deploy_all_resources(namespace: str, spec: OculusSpec) -> bool`
     - Use ComponentBuilder to build all resources
     - Use ResourceApplier to apply all resources
     - Handle errors and logging

   - Modify `__init__`:
     - Initialize ComponentBuilder
     - Initialize ResourceApplier

2. Modify `operator/src/oculus_operator/handlers.py`:
   - In `oculus_platform_handler`:
     - After deploying namespace and secrets
     - Call `deploy_all_resources` instead of (or in addition to) current methods
     - Keep existing methods as fallback or remove them

3. Add feature flag support (optional):
   - Add field to OculusSpec: `use_dynamic_generation: bool = True`
   - If enabled: use dynamic generation
   - If disabled: use existing static manifest approach

4. Ensure backward compatibility:
   - Existing deployments should continue to work
   - Gradual migration path

**Files to modify**:
- `operator/src/oculus_operator/oculus_handler.py`
- `operator/src/oculus_operator/handlers.py`
- `operator/src/oculus_operator/models.py` (for feature flag, if added)

**Files to reference**:
- `operator/src/oculus_operator/builders/` - ComponentBuilder
- `operator/src/oculus_operator/resource_applier.py` - ResourceApplier

**Deliverables**:
- Integrated manifest generation
- Proper error handling
- Logging
- Backward compatibility

---

## Prompt 7: Testing and Validation

**Context**: We need to ensure generated manifests match static manifests and work correctly.

**Task**: Create tests and validation tools.

**Requirements**:
1. Create test file:
   ```
   operator/tests/test_manifest_generation.py
   ```

2. Create tests:
   - Test each generator independently
   - Test each builder independently
   - Test full component generation
   - Test resource application (mock Kubernetes API)
   - Test configuration templates

3. Create comparison tool:
   ```
   operator/scripts/compare_manifests.py
   ```
   - Generate manifests from models
   - Load static manifests from `k8s/`
   - Compare structure (not exact match, but functional equivalence)
   - Report differences

4. Create validation script:
   ```
   operator/scripts/validate_generation.py
   ```
   - Generate all manifests for a test spec
   - Validate YAML syntax
   - Validate Kubernetes resource structure
   - Check for required fields

**Deliverables**:
- Complete test suite
- Comparison tool
- Validation script
- Test documentation

---

## Prompt 8: Documentation Update

**Context**: Update documentation to reflect dynamic manifest generation.

**Task**: Update operator documentation.

**Requirements**:
1. Update `operator/README.md`:
   - Add section on manifest generation
   - Explain how it works
   - Migration guide

2. Create `operator/MANIFEST_GENERATION.md`:
   - Detailed explanation of manifest generation
   - Architecture overview
   - How to extend (add new components)
   - Troubleshooting guide

3. Update `operator/OPERATOR_FLOWS.md`:
   - Update flow diagrams
   - Add manifest generation steps

**Deliverables**:
- Updated documentation
- Migration guide
- Architecture documentation

---

## Implementation Order

1. **Phase 1** (Prompt 1): Pydantic Models - Foundation
2. **Phase 2** (Prompt 2): Generators - Convert models to K8s resources
3. **Phase 3** (Prompt 3): Templates - Configuration generation
4. **Phase 4** (Prompt 4): Builders - Component orchestration
5. **Phase 5** (Prompt 5): Applier - Apply to cluster
6. **Phase 6** (Prompt 6): Integration - Wire everything together
7. **Phase 7** (Prompt 7): Testing - Ensure correctness
8. **Phase 8** (Prompt 8): Documentation - Document the system

## Notes for Agents

- Each prompt is self-contained but builds on previous phases
- Reference existing code in `operator/src/oculus_operator/`
- Reference static manifests in `k8s/` for structure
- Use Pydantic v2 syntax
- Follow existing code style and patterns
- Add proper logging and error handling
- Include type hints and docstrings
- Test as you go

## Success Criteria

- All static manifests can be generated from models
- Generated manifests are functionally equivalent to static manifests
- Operator successfully deploys using generated manifests
- All existing features work (resources, HPA, versions, namespaces)
- Code is maintainable and well-tested
- Documentation is complete

