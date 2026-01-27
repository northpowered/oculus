"""Tests for Alloy RBAC enhancements including nodes, ingresses, and non-resource URLs."""

import pytest
from kubernetes import client

from oculus_operator.k8s_models.rbac import PolicyRule, RoleSpec
from oculus_operator.generators.rbac_generator import RoleGenerator
from oculus_operator.builders.alloy_builder import AlloyBuilder
from oculus_operator.models import OculusSpec


class TestPolicyRuleModel:
    """Test PolicyRule model with non_resource_urls support."""

    def test_policy_rule_with_resources(self):
        """Test PolicyRule with standard resource rules."""
        rule = PolicyRule(
            api_groups=[""],
            resources=["pods", "services"],
            verbs=["get", "list", "watch"],
        )
        assert rule.api_groups == [""]
        assert rule.resources == ["pods", "services"]
        assert rule.verbs == ["get", "list", "watch"]
        assert rule.non_resource_urls is None

    def test_policy_rule_with_non_resource_urls(self):
        """Test PolicyRule with non-resource URLs."""
        rule = PolicyRule(
            api_groups=[],
            resources=[],
            non_resource_urls=["/metrics", "/healthz"],
            verbs=["get"],
        )
        assert rule.api_groups == []
        assert rule.resources == []
        assert rule.non_resource_urls == ["/metrics", "/healthz"]
        assert rule.verbs == ["get"]

    def test_policy_rule_requires_either_resources_or_non_resource_urls(self):
        """Test that PolicyRule requires either resources or non_resource_urls."""
        with pytest.raises(ValueError, match="Either 'resources' or 'non_resource_urls' must be provided"):
            PolicyRule(
                api_groups=[""],
                resources=[],
                verbs=["get"],
            )

    def test_policy_rule_cannot_have_both_resources_and_non_resource_urls(self):
        """Test that PolicyRule cannot have both resources and non_resource_urls."""
        with pytest.raises(ValueError, match="Cannot specify both 'resources' and 'non_resource_urls'"):
            PolicyRule(
                api_groups=[""],
                resources=["pods"],
                non_resource_urls=["/metrics"],
                verbs=["get"],
            )

    def test_policy_rule_resources_require_api_groups(self):
        """Test that resource rules require api_groups."""
        with pytest.raises(ValueError, match="'api_groups' is required when 'resources' is specified"):
            PolicyRule(
                resources=["pods"],
                verbs=["get"],
            )

    def test_policy_rule_non_resource_urls_should_not_have_api_groups(self):
        """Test that non-resource rules should not have non-empty api_groups."""
        with pytest.raises(ValueError, match="'api_groups' should not be specified for non-resource rules"):
            PolicyRule(
                api_groups=["core"],  # Non-empty api_groups
                non_resource_urls=["/metrics"],
                verbs=["get"],
            )

    def test_policy_rule_with_resource_names(self):
        """Test PolicyRule with specific resource names."""
        rule = PolicyRule(
            api_groups=[""],
            resources=["configmaps"],
            verbs=["get"],
            resource_names=["my-config"],
        )
        assert rule.resource_names == ["my-config"]

    def test_policy_rule_alias_api_groups(self):
        """Test PolicyRule with apiGroups alias."""
        rule = PolicyRule(
            apiGroups=["networking.k8s.io"],
            resources=["ingresses"],
            verbs=["get", "list"],
        )
        assert rule.api_groups == ["networking.k8s.io"]

    def test_policy_rule_alias_non_resource_urls(self):
        """Test PolicyRule with nonResourceURLs alias."""
        rule = PolicyRule(
            api_groups=[],
            resources=[],
            nonResourceURLs=["/metrics"],
            verbs=["get"],
        )
        assert rule.non_resource_urls == ["/metrics"]


class TestRoleGenerator:
    """Test RoleGenerator with non-resource URL support."""

    def test_generate_role_with_resources(self):
        """Test generating Role with resource rules."""
        generator = RoleGenerator()
        spec = RoleSpec(
            name="test-role",
            namespace="test-ns",
            labels={"app": "test"},
            rules=[
                PolicyRule(
                    api_groups=[""],
                    resources=["pods"],
                    verbs=["get", "list"],
                )
            ],
        )

        role = generator.generate(spec)

        assert isinstance(role, client.V1Role)
        assert role.metadata.name == "test-role"
        assert role.metadata.namespace == "test-ns"
        assert len(role.rules) == 1
        assert role.rules[0].api_groups == [""]
        assert role.rules[0].resources == ["pods"]
        assert role.rules[0].verbs == ["get", "list"]
        assert role.rules[0].non_resource_ur_ls is None

    def test_generate_role_with_non_resource_urls(self):
        """Test generating Role with non-resource URL rules."""
        generator = RoleGenerator()
        spec = RoleSpec(
            name="test-role",
            namespace="test-ns",
            labels={"app": "test"},
            rules=[
                PolicyRule(
                    api_groups=[],
                    resources=[],
                    non_resource_urls=["/metrics"],
                    verbs=["get"],
                )
            ],
        )

        role = generator.generate(spec)

        assert isinstance(role, client.V1Role)
        assert len(role.rules) == 1
        assert role.rules[0].api_groups is None or role.rules[0].api_groups == []
        assert role.rules[0].resources is None or role.rules[0].resources == []
        assert role.rules[0].non_resource_ur_ls == ["/metrics"]
        assert role.rules[0].verbs == ["get"]

    def test_generate_role_with_mixed_rules(self):
        """Test generating Role with both resource and non-resource rules."""
        generator = RoleGenerator()
        spec = RoleSpec(
            name="test-role",
            namespace="test-ns",
            labels={"app": "test"},
            rules=[
                PolicyRule(
                    api_groups=[""],
                    resources=["pods"],
                    verbs=["get", "list"],
                ),
                PolicyRule(
                    api_groups=[],
                    resources=[],
                    non_resource_urls=["/metrics"],
                    verbs=["get"],
                ),
            ],
        )

        role = generator.generate(spec)

        assert isinstance(role, client.V1Role)
        assert len(role.rules) == 2
        # First rule: resource rule
        assert role.rules[0].resources == ["pods"]
        assert role.rules[0].non_resource_ur_ls is None
        # Second rule: non-resource rule
        assert role.rules[1].non_resource_ur_ls == ["/metrics"]


class TestAlloyBuilderRBAC:
    """Test Alloy builder generates correct RBAC with enhanced permissions."""

    def test_alloy_rbac_includes_all_expected_rules(self):
        """Test that Alloy RBAC includes all expected rules (5 rules - no non-resource URLs in namespace Role)."""
        builder = AlloyBuilder()
        spec = OculusSpec(namespace="test-ns")

        # Build RBAC resources
        rbac_resources = builder._build_rbac("test-ns", spec)

        # Should have ServiceAccount, Role, RoleBinding
        assert len(rbac_resources) == 3

        # Find the Role
        role = None
        for resource in rbac_resources:
            if isinstance(resource, client.V1Role):
                role = resource
                break

        assert role is not None
        assert role.metadata.name == "oculus-self-monitoring"
        assert role.metadata.namespace == "test-ns"

        # Verify we have 5 rules (pods/log, services/endpoints, configmaps, nodes, ingresses)
        # Note: Non-resource URLs cannot be used in namespace-scoped Roles
        assert len(role.rules) == 5

    def test_alloy_rbac_includes_pods_rule(self):
        """Test that Alloy RBAC includes pods and pods/log rule."""
        builder = AlloyBuilder()
        spec = OculusSpec(namespace="test-ns")
        rbac_resources = builder._build_rbac("test-ns", spec)

        role = next(r for r in rbac_resources if isinstance(r, client.V1Role))
        pods_rule = next(r for r in role.rules if "pods" in (r.resources or []))

        assert pods_rule is not None
        assert "pods" in pods_rule.resources
        assert "pods/log" in pods_rule.resources
        assert pods_rule.api_groups == [""]
        assert set(pods_rule.verbs) == {"get", "list", "watch"}

    def test_alloy_rbac_includes_services_rule(self):
        """Test that Alloy RBAC includes services and endpoints rule."""
        builder = AlloyBuilder()
        spec = OculusSpec(namespace="test-ns")
        rbac_resources = builder._build_rbac("test-ns", spec)

        role = next(r for r in rbac_resources if isinstance(r, client.V1Role))
        services_rule = next(r for r in role.rules if "services" in (r.resources or []))

        assert services_rule is not None
        assert "services" in services_rule.resources
        assert "endpoints" in services_rule.resources
        assert services_rule.api_groups == [""]

    def test_alloy_rbac_includes_configmaps_rule(self):
        """Test that Alloy RBAC includes configmaps rule."""
        builder = AlloyBuilder()
        spec = OculusSpec(namespace="test-ns")
        rbac_resources = builder._build_rbac("test-ns", spec)

        role = next(r for r in rbac_resources if isinstance(r, client.V1Role))
        configmaps_rule = next(r for r in role.rules if "configmaps" in (r.resources or []))

        assert configmaps_rule is not None
        assert configmaps_rule.resources == ["configmaps"]
        assert configmaps_rule.api_groups == [""]

    def test_alloy_rbac_includes_nodes_rule(self):
        """Test that Alloy RBAC includes nodes and nodes/proxy rule."""
        builder = AlloyBuilder()
        spec = OculusSpec(namespace="test-ns")
        rbac_resources = builder._build_rbac("test-ns", spec)

        role = next(r for r in rbac_resources if isinstance(r, client.V1Role))
        nodes_rule = next((r for r in role.rules if "nodes" in (r.resources or [])), None)

        assert nodes_rule is not None
        assert "nodes" in nodes_rule.resources
        assert "nodes/proxy" in nodes_rule.resources
        assert nodes_rule.api_groups == [""]
        assert set(nodes_rule.verbs) == {"get", "list", "watch"}

    def test_alloy_rbac_includes_ingresses_rule(self):
        """Test that Alloy RBAC includes ingresses rule."""
        builder = AlloyBuilder()
        spec = OculusSpec(namespace="test-ns")
        rbac_resources = builder._build_rbac("test-ns", spec)

        role = next(r for r in rbac_resources if isinstance(r, client.V1Role))
        ingresses_rule = next((r for r in role.rules if "ingresses" in (r.resources or [])), None)

        assert ingresses_rule is not None
        assert ingresses_rule.resources == ["ingresses"]
        assert ingresses_rule.api_groups == ["networking.k8s.io"]
        assert set(ingresses_rule.verbs) == {"get", "list", "watch"}

    def test_alloy_rbac_does_not_include_non_resource_urls(self):
        """Test that Alloy RBAC does NOT include non-resource URLs (not allowed in namespace-scoped Roles)."""
        builder = AlloyBuilder()
        spec = OculusSpec(namespace="test-ns")
        rbac_resources = builder._build_rbac("test-ns", spec)

        role = next(r for r in rbac_resources if isinstance(r, client.V1Role))
        # Verify no rules have non_resource_ur_ls
        non_resource_rules = [r for r in role.rules if r.non_resource_ur_ls]
        
        assert len(non_resource_rules) == 0, "Non-resource URLs cannot be used in namespace-scoped Roles"

    def test_alloy_rbac_service_account_created(self):
        """Test that ServiceAccount is created."""
        builder = AlloyBuilder()
        spec = OculusSpec(namespace="test-ns")
        rbac_resources = builder._build_rbac("test-ns", spec)

        sa = next((r for r in rbac_resources if isinstance(r, client.V1ServiceAccount)), None)

        assert sa is not None
        assert sa.metadata.name == "oculus-self-monitoring"
        assert sa.metadata.namespace == "test-ns"

    def test_alloy_rbac_role_binding_created(self):
        """Test that RoleBinding is created correctly."""
        builder = AlloyBuilder()
        spec = OculusSpec(namespace="test-ns")
        rbac_resources = builder._build_rbac("test-ns", spec)

        rb = next((r for r in rbac_resources if isinstance(r, client.V1RoleBinding)), None)

        assert rb is not None
        assert rb.metadata.name == "oculus-self-monitoring"
        assert rb.metadata.namespace == "test-ns"
        assert rb.role_ref.kind == "Role"
        assert rb.role_ref.name == "oculus-self-monitoring"
        assert len(rb.subjects) == 1
        assert rb.subjects[0].kind == "ServiceAccount"
        assert rb.subjects[0].name == "oculus-self-monitoring"
        assert rb.subjects[0].namespace == "test-ns"

