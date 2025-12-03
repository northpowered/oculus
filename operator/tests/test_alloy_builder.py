"""Tests for AlloyBuilder."""

import pytest
from kubernetes import client
from oculus_operator.models import OculusSpec, SelfMonitoringConfig
from oculus_operator.builders.alloy_builder import AlloyBuilder


class TestAlloyBuilder:
    """Test cases for AlloyBuilder."""

    def test_build_all_enabled(self):
        """Test building all resources when enabled."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": True},
            self_monitoring=SelfMonitoringConfig(enabled=True)
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        kinds = [r.kind for r in resources]
        assert "ServiceAccount" in kinds
        assert "Role" in kinds
        assert "RoleBinding" in kinds
        assert "ConfigMap" in kinds
        assert "Deployment" in kinds
        assert "Service" in kinds
        assert len(resources) == 6

    def test_build_all_disabled(self):
        """Test no resources when disabled."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            self_monitoring=SelfMonitoringConfig(enabled=False)
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        assert len(resources) == 0

    def test_build_requires_gateway(self):
        """Test no resources when gateway disabled."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": False},
            self_monitoring=SelfMonitoringConfig(enabled=True)
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        assert len(resources) == 0

    def test_rbac_is_namespace_scoped(self):
        """Test RBAC uses Role not ClusterRole."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": True},
            self_monitoring=SelfMonitoringConfig(enabled=True)
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        kinds = [r.kind for r in resources]
        assert "Role" in kinds
        assert "ClusterRole" not in kinds

    def test_custom_resources(self):
        """Test custom resource limits are applied."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": True},
            self_monitoring={
                "enabled": True,
                "resources": {
                    "requests": {"cpu": "200m", "memory": "512Mi"},
                    "limits": {"cpu": "1", "memory": "1Gi"}
                }
            }
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        deployment = next(r for r in resources if r.kind == "Deployment")
        container = deployment.spec.template.spec.containers[0]
        
        assert container.resources.requests["cpu"] == "200m"
        assert container.resources.limits["memory"] == "1Gi"

    def test_custom_version(self):
        """Test custom Alloy version."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": True},
            self_monitoring=SelfMonitoringConfig(
                enabled=True,
                version="1.5.0"
            )
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        deployment = next(r for r in resources if r.kind == "Deployment")
        container = deployment.spec.template.spec.containers[0]
        
        assert container.image == "grafana/alloy:v1.5.0"

    def test_custom_replicas(self):
        """Test custom replica count."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": True},
            self_monitoring=SelfMonitoringConfig(
                enabled=True,
                replicas=3
            )
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        deployment = next(r for r in resources if r.kind == "Deployment")
        assert deployment.spec.replicas == 3

    def test_configmap_contains_config(self):
        """Test ConfigMap contains River configuration."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": True},
            self_monitoring=SelfMonitoringConfig(
                enabled=True,
                tenant="test-tenant"
            )
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        cm = next(r for r in resources if r.kind == "ConfigMap")
        assert "config.river" in cm.data
        assert "test-tenant" in cm.data["config.river"]

    def test_service_account_created(self):
        """Test ServiceAccount is created with correct name."""
        spec = OculusSpec(
            namespace="test-ns",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": True},
            self_monitoring=SelfMonitoringConfig(enabled=True)
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test-ns", spec)
        
        sa = next(r for r in resources if r.kind == "ServiceAccount")
        assert sa.metadata.name == "oculus-self-monitoring"
        assert sa.metadata.namespace == "test-ns"

    def test_role_permissions(self):
        """Test Role has correct permissions."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": True},
            self_monitoring=SelfMonitoringConfig(enabled=True)
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        role = next(r for r in resources if r.kind == "Role")
        rules = role.rules
        
        # Check for pods, services, configmaps permissions
        assert len(rules) == 3
        assert any("pods" in rule.resources for rule in rules)
        assert any("services" in rule.resources for rule in rules)
        assert any("configmaps" in rule.resources for rule in rules)

    def test_deployment_security_context(self):
        """Test Deployment has security hardening."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": True},
            self_monitoring=SelfMonitoringConfig(enabled=True)
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        deployment = next(r for r in resources if r.kind == "Deployment")
        pod_spec = deployment.spec.template.spec
        container = pod_spec.containers[0]
        
        # Pod security context
        assert pod_spec.security_context.run_as_non_root is True
        assert pod_spec.security_context.run_as_user == 65534
        
        # Container security context
        assert container.security_context.read_only_root_filesystem is True
        assert container.security_context.allow_privilege_escalation is False

    def test_deployment_probes(self):
        """Test Deployment has health probes."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": True},
            self_monitoring=SelfMonitoringConfig(enabled=True)
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        deployment = next(r for r in resources if r.kind == "Deployment")
        container = deployment.spec.template.spec.containers[0]
        
        assert container.liveness_probe is not None
        assert container.readiness_probe is not None
        assert container.liveness_probe.http_get.path == "/-/healthy"
        assert container.readiness_probe.http_get.path == "/-/ready"

    def test_service_configuration(self):
        """Test Service has correct configuration."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": True},
            self_monitoring=SelfMonitoringConfig(enabled=True)
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        service = next(r for r in resources if r.kind == "Service")
        
        assert service.spec.type == "ClusterIP"
        assert service.spec.ports[0].port == 12345
        assert service.metadata.annotations["prometheus.io/scrape"] == "true"

    def test_labels_consistency(self):
        """Test all resources have consistent labels."""
        spec = OculusSpec(
            namespace="test",
            storage={"s3": {"endpoint": "http://test:9000"}},
            gateway={"enabled": True},
            self_monitoring=SelfMonitoringConfig(enabled=True)
        )
        builder = AlloyBuilder()
        resources = builder.build_all("test", spec)
        
        for resource in resources:
            labels = resource.metadata.labels
            assert labels["app.kubernetes.io/name"] == "self-monitoring"
            assert labels["app.kubernetes.io/component"] == "alloy"
            assert labels["app.kubernetes.io/part-of"] == "oculus"
