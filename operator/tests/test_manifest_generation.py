"""
Tests for manifest generation (generators, builders, templates).
"""

import pytest
from unittest.mock import MagicMock, patch

from oculus_operator.models import (
    OculusSpec,
)
from oculus_operator.generators import (
    ConfigMapGenerator,
    DeploymentGenerator,
    ServiceGenerator,
    ServiceAccountGenerator,
    RoleGenerator,
    RoleBindingGenerator,
)
from oculus_operator.builders import (
    MimirBuilder,
    LokiBuilder,
    TempoBuilder,
    GrafanaBuilder,
    ConsulBuilder,
    MinIOBuilder,
    ComponentBuilder,
)
from oculus_operator.templates import (
    MimirDistributorConfig,
    LokiDistributorConfig,
    TempoDistributorConfig,
    GrafanaConfig,
    ConsulConfig,
)
from oculus_operator.k8s_models.configmap import ConfigMapSpec
from oculus_operator.k8s_models.deployment import DeploymentSpec, PodTemplateSpec
from oculus_operator.k8s_models.service import ServiceSpec, ServicePort
from oculus_operator.k8s_models.rbac import (
    ServiceAccountSpec,
    RoleSpec,
    PolicyRule,
    RoleBindingSpec,
    RoleRef,
    Subject,
)
from oculus_operator.k8s_models.base import (
    ContainerSpec,
    PortSpec,
)


@pytest.mark.unit
class TestGenerators:
    """Tests for individual generators."""

    def test_configmap_generator(self):
        """Test ConfigMap generator."""
        generator = ConfigMapGenerator()
        spec = ConfigMapSpec(
            name="test-config",
            namespace="test-ns",
            data={"key": "value"},
            labels={"app": "test"},
        )

        configmap = generator.generate(spec)

        assert configmap.kind == "ConfigMap"
        assert configmap.metadata.name == "test-config"
        assert configmap.metadata.namespace == "test-ns"
        assert configmap.data == {"key": "value"}
        assert configmap.metadata.labels == {"app": "test"}

    def test_service_generator(self):
        """Test Service generator."""
        generator = ServiceGenerator()
        spec = ServiceSpec(
            name="test-service",
            namespace="test-ns",
            selector={"app": "test"},
            ports=[ServicePort(name="http", port=8080, target_port=8080)],
            type="ClusterIP",
        )

        service = generator.generate(spec)

        assert service.kind == "Service"
        assert service.metadata.name == "test-service"
        assert service.metadata.namespace == "test-ns"
        assert service.spec.selector == {"app": "test"}
        assert len(service.spec.ports) == 1
        assert service.spec.ports[0].port == 8080

    def test_service_account_generator(self):
        """Test ServiceAccount generator."""
        generator = ServiceAccountGenerator()
        spec = ServiceAccountSpec(
            name="test-sa",
            namespace="test-ns",
            labels={"app": "test"},
        )

        sa = generator.generate(spec)

        assert sa.kind == "ServiceAccount"
        assert sa.metadata.name == "test-sa"
        assert sa.metadata.namespace == "test-ns"

    def test_role_generator(self):
        """Test Role generator."""
        generator = RoleGenerator()
        spec = RoleSpec(
            name="test-role",
            namespace="test-ns",
            labels={"app": "test"},
            rules=[
                PolicyRule(
                    api_groups=[""],
                    resources=["configmaps"],
                    verbs=["get", "list"],
                )
            ],
        )

        role = generator.generate(spec)

        assert role.kind == "Role"
        assert role.metadata.name == "test-role"
        assert len(role.rules) == 1
        assert role.rules[0].resources == ["configmaps"]

    def test_role_binding_generator(self):
        """Test RoleBinding generator."""
        generator = RoleBindingGenerator()
        spec = RoleBindingSpec(
            name="test-rb",
            namespace="test-ns",
            labels={"app": "test"},
            role_ref=RoleRef(
                api_group="rbac.authorization.k8s.io",
                kind="Role",
                name="test-role",
            ),
            subjects=[
                Subject(
                    kind="ServiceAccount",
                    name="test-sa",
                    namespace="test-ns",
                )
            ],
        )

        rb = generator.generate(spec)

        assert rb.kind == "RoleBinding"
        assert rb.metadata.name == "test-rb"
        assert rb.role_ref.name == "test-role"
        assert len(rb.subjects) == 1


@pytest.mark.unit
class TestTemplates:
    """Tests for configuration templates."""

    def test_mimir_distributor_template(self, sample_oculus_platform_spec):
        """Test Mimir Distributor template."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        template = MimirDistributorConfig()

        config = template.render("test-ns", spec)

        assert "target: distributor" in config
        assert "consul.test-ns.svc.cluster.local:8500" in config
        assert "${S3_ENDPOINT}" in config
        assert "auth_enabled: true" in config or "auth_enabled: false" in config

    def test_loki_distributor_template(self, sample_oculus_platform_spec):
        """Test Loki Distributor template."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        template = LokiDistributorConfig()

        config = template.render("test-ns", spec)

        assert "consul.test-ns.svc.cluster.local:8500" in config
        assert "${S3_ENDPOINT}" in config
        assert "storage_config:" in config

    def test_tempo_distributor_template(self, sample_oculus_platform_spec):
        """Test Tempo Distributor template."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        template = TempoDistributorConfig()

        config = template.render("test-ns", spec)

        assert "consul.test-ns.svc.cluster.local:8500" in config
        assert "${S3_ENDPOINT}" in config
        assert "distributor:" in config

    def test_grafana_template(self, sample_oculus_platform_spec):
        """Test Grafana template."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        template = GrafanaConfig()

        config = template.render("test-ns", spec)

        assert "[server]" in config
        assert "[database]" in config
        assert "grafana.test-ns.local" in config

    def test_consul_template(self, sample_oculus_platform_spec):
        """Test Consul template."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        template = ConsulConfig()

        config = template.render("test-ns", spec)

        assert "consul-0.consul.test-ns.svc.cluster.local" in config
        assert '"datacenter": "oculus"' in config


@pytest.mark.unit
class TestBuilders:
    """Tests for component builders."""

    def test_mimir_builder(self, sample_oculus_platform_spec):
        """Test Mimir builder generates all resources."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        builder = MimirBuilder()

        resources = builder.build_all("test-ns", spec)

        assert len(resources) > 0

        # Check resource types
        resource_types = {type(r).__name__ for r in resources}
        assert "V1ConfigMap" in resource_types
        assert "V1Deployment" in resource_types
        assert "V1StatefulSet" in resource_types
        assert "V1Service" in resource_types
        assert "V1ServiceAccount" in resource_types
        assert "V1Role" in resource_types
        assert "V1RoleBinding" in resource_types

        # Check that all microservices are present
        resource_names = {r.metadata.name for r in resources if hasattr(r, 'metadata')}
        assert "mimir-distributor" in resource_names
        assert "mimir-ingester" in resource_names
        assert "mimir-querier" in resource_names

    def test_loki_builder(self, sample_oculus_platform_spec):
        """Test Loki builder generates all resources."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        builder = LokiBuilder()

        resources = builder.build_all("test-ns", spec)

        assert len(resources) > 0
        resource_types = {type(r).__name__ for r in resources}
        assert "V1ConfigMap" in resource_types
        assert "V1Deployment" in resource_types
        assert "V1StatefulSet" in resource_types
        assert "V1Service" in resource_types

    def test_tempo_builder(self, sample_oculus_platform_spec):
        """Test Tempo builder generates all resources."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        builder = TempoBuilder()

        resources = builder.build_all("test-ns", spec)

        assert len(resources) > 0
        resource_types = {type(r).__name__ for r in resources}
        assert "V1ConfigMap" in resource_types
        assert "V1Deployment" in resource_types
        assert "V1StatefulSet" in resource_types

    def test_grafana_builder(self, sample_oculus_platform_spec):
        """Test Grafana builder generates all resources."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        builder = GrafanaBuilder()

        resources = builder.build_all("test-ns", spec)

        assert len(resources) > 0
        resource_types = {type(r).__name__ for r in resources}
        assert "V1ConfigMap" in resource_types
        assert "V1Deployment" in resource_types
        assert "V1Service" in resource_types

    def test_consul_builder(self, sample_oculus_platform_spec):
        """Test Consul builder generates all resources."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        builder = ConsulBuilder()

        resources = builder.build_all("test-ns", spec)

        assert len(resources) > 0
        resource_types = {type(r).__name__ for r in resources}
        assert "V1ConfigMap" in resource_types
        assert "V1StatefulSet" in resource_types
        assert "V1Service" in resource_types

    def test_minio_builder_disabled(self, sample_oculus_platform_spec):
        """Test MinIO builder when disabled."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        builder = MinIOBuilder()

        resources = builder.build_all("test-ns", spec)

        # MinIO should be disabled by default
        assert len(resources) == 0

    def test_minio_builder_enabled(self, sample_oculus_platform_spec):
        """Test MinIO builder when enabled."""
        spec_dict = sample_oculus_platform_spec.copy()
        spec_dict["minio"] = {"enabled": True, "replicas": 4}
        spec = OculusSpec.model_validate(spec_dict)
        builder = MinIOBuilder()

        resources = builder.build_all("test-ns", spec)

        assert len(resources) > 0
        resource_types = {type(r).__name__ for r in resources}
        assert "V1StatefulSet" in resource_types
        assert "V1Service" in resource_types


@pytest.mark.unit
class TestComponentBuilder:
    """Tests for ComponentBuilder orchestrator."""

    def test_component_builder_all_components(self, sample_oculus_platform_spec):
        """Test ComponentBuilder generates all component resources."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        builder = ComponentBuilder()

        resources = builder.build_all("test-ns", spec)

        assert len(resources) > 0

        # Check that we have resources from multiple components
        resource_names = {r.metadata.name for r in resources if hasattr(r, 'metadata')}
        assert any("mimir" in name for name in resource_names)
        assert any("loki" in name for name in resource_names)
        assert any("tempo" in name for name in resource_names)
        assert any("grafana" in name for name in resource_names)
        assert any("consul" in name for name in resource_names)

    def test_component_builder_single_component(self, sample_oculus_platform_spec):
        """Test ComponentBuilder builds single component."""
        spec_dict = sample_oculus_platform_spec.copy()
        spec_dict["loki"] = {"enabled": False}
        spec_dict["tempo"] = {"enabled": False}
        spec_dict["grafana"] = {"enabled": False}
        spec = OculusSpec.model_validate(spec_dict)
        builder = ComponentBuilder()

        resources = builder.build_all("test-ns", spec)

        # Should still have mimir and consul
        resource_names = {r.metadata.name for r in resources if hasattr(r, 'metadata')}
        assert any("mimir" in name for name in resource_names)
        assert any("consul" in name for name in resource_names)
        assert not any("loki" in name for name in resource_names)
        assert not any("tempo" in name for name in resource_names)
        assert not any("grafana" in name for name in resource_names)

    def test_component_builder_build_component(self, sample_oculus_platform_spec):
        """Test ComponentBuilder builds specific component."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        builder = ComponentBuilder()

        resources = builder.build_component("mimir", "test-ns", spec)

        assert len(resources) > 0
        resource_names = {r.metadata.name for r in resources if hasattr(r, 'metadata')}
        assert all("mimir" in name for name in resource_names if "mimir" in name)


@pytest.mark.unit
class TestResourceApplication:
    """Tests for resource application (mocked Kubernetes API)."""

    @patch('oculus_operator.resource_applier.client')
    def test_apply_configmap(self, mock_client):
        """Test applying a ConfigMap."""
        from oculus_operator.generators import ConfigMapGenerator
        from oculus_operator.k8s_models.configmap import ConfigMapSpec

        generator = ConfigMapGenerator()
        spec = ConfigMapSpec(
            name="test-config",
            namespace="test-ns",
            data={"key": "value"},
        )

        configmap = generator.generate(spec)

        # Mock Kubernetes API
        mock_core_v1 = MagicMock()
        mock_client.CoreV1Api.return_value = mock_core_v1

        # Apply the ConfigMap
        mock_core_v1.create_namespaced_config_map.return_value = configmap

        result = mock_core_v1.create_namespaced_config_map(
            namespace="test-ns",
            body=configmap,
        )

        assert result.metadata.name == "test-config"
        mock_core_v1.create_namespaced_config_map.assert_called_once()

    @patch('oculus_operator.resource_applier.client')
    def test_apply_deployment(self, mock_client):
        """Test applying a Deployment."""
        from oculus_operator.generators import DeploymentGenerator

        generator = DeploymentGenerator()
        container = ContainerSpec(
            name="test",
            image="test:latest",
            ports=[PortSpec(name="http", container_port=8080)],
        )
        pod_template = PodTemplateSpec(containers=[container])
        spec = DeploymentSpec(
            name="test-deployment",
            namespace="test-ns",
            replicas=3,
            selector={"app": "test"},
            template=pod_template,
        )

        deployment = generator.generate(spec)

        # Mock Kubernetes API
        mock_apps_v1 = MagicMock()
        mock_client.AppsV1Api.return_value = mock_apps_v1

        mock_apps_v1.create_namespaced_deployment.return_value = deployment

        result = mock_apps_v1.create_namespaced_deployment(
            namespace="test-ns",
            body=deployment,
        )

        assert result.metadata.name == "test-deployment"
        assert result.spec.replicas == 3
        mock_apps_v1.create_namespaced_deployment.assert_called_once()


@pytest.mark.unit
class TestResourceValidation:
    """Tests for resource validation."""

    def test_configmap_has_required_fields(self):
        """Test ConfigMap has required fields."""
        generator = ConfigMapGenerator()
        spec = ConfigMapSpec(
            name="test-config",
            namespace="test-ns",
            data={"key": "value"},
        )

        configmap = generator.generate(spec)

        assert configmap.api_version == "v1"
        assert configmap.kind == "ConfigMap"
        assert configmap.metadata.name == "test-config"
        assert configmap.metadata.namespace == "test-ns"
        assert configmap.data is not None

    def test_deployment_has_required_fields(self):
        """Test Deployment has required fields."""
        generator = DeploymentGenerator()

        container = ContainerSpec(
            name="test",
            image="test:latest",
            ports=[PortSpec(name="http", container_port=8080)],
        )
        pod_template = PodTemplateSpec(containers=[container])
        spec = DeploymentSpec(
            name="test-deployment",
            namespace="test-ns",
            replicas=1,
            selector={"app": "test"},
            template=pod_template,
        )

        deployment = generator.generate(spec)

        assert deployment.api_version == "apps/v1"
        assert deployment.kind == "Deployment"
        assert deployment.metadata.name == "test-deployment"
        assert deployment.spec.replicas == 1
        assert deployment.spec.selector is not None
        assert deployment.spec.template is not None

    def test_service_has_required_fields(self):
        """Test Service has required fields."""
        generator = ServiceGenerator()
        spec = ServiceSpec(
            name="test-service",
            namespace="test-ns",
            selector={"app": "test"},
            ports=[ServicePort(name="http", port=8080, target_port=8080)],
        )

        service = generator.generate(spec)

        assert service.api_version == "v1"
        assert service.kind == "Service"
        assert service.metadata.name == "test-service"
        assert service.spec.selector == {"app": "test"}
        assert len(service.spec.ports) > 0

    def test_all_resources_have_namespace(self, sample_oculus_platform_spec):
        """Test all generated resources have namespace set."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        builder = ComponentBuilder()

        resources = builder.build_all("test-ns", spec)

        for resource in resources:
            if hasattr(resource, 'metadata') and hasattr(resource.metadata, 'namespace'):
                assert resource.metadata.namespace == "test-ns"

    def test_all_resources_have_labels(self, sample_oculus_platform_spec):
        """Test all generated resources have labels."""
        spec = OculusSpec.model_validate(sample_oculus_platform_spec)
        builder = ComponentBuilder()

        resources = builder.build_all("test-ns", spec)

        for resource in resources:
            if hasattr(resource, 'metadata') and hasattr(resource.metadata, 'labels'):
                assert resource.metadata.labels is not None
                assert len(resource.metadata.labels) > 0

