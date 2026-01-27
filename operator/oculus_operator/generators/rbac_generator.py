"""
Generator for Kubernetes RBAC resources.
"""

import logging
from kubernetes import client

from oculus_operator.generators.base import BaseGenerator
from oculus_operator.k8s_models.rbac import (
    ServiceAccountSpec,
    RoleSpec,
    PolicyRule,
    RoleBindingSpec,
    RoleRef,
    Subject,
)

logger = logging.getLogger(__name__)


class ServiceAccountGenerator(BaseGenerator):
    """Generates V1ServiceAccount from ServiceAccountSpec."""

    def generate(self, spec: ServiceAccountSpec) -> client.V1ServiceAccount:
        """
        Generate V1ServiceAccount from ServiceAccountSpec.

        Args:
            spec: ServiceAccountSpec Pydantic model

        Returns:
            V1ServiceAccount Kubernetes client object
        """
        try:
            # Create metadata
            metadata = self.create_metadata(
                name=spec.name,
                namespace=spec.namespace,
                labels=spec.labels,
                annotations=spec.annotations,
            )

            # Create service account
            service_account = client.V1ServiceAccount(
                api_version="v1",
                kind="ServiceAccount",
                metadata=metadata,
            )

            self.logger.debug(
                f"Generated ServiceAccount {spec.name} for namespace {spec.namespace}"
            )
            return service_account

        except Exception as e:
            self.logger.error(
                f"Error generating ServiceAccount {spec.name}: {e}", exc_info=True
            )
            raise


class RoleGenerator(BaseGenerator):
    """Generates V1Role from RoleSpec."""

    def generate(self, spec: RoleSpec) -> client.V1Role:
        """
        Generate V1Role from RoleSpec.

        Args:
            spec: RoleSpec Pydantic model

        Returns:
            V1Role Kubernetes client object
        """
        try:
            # Create metadata
            metadata = self.create_metadata(
                name=spec.name,
                namespace=spec.namespace,
                labels=spec.labels,
                annotations=spec.annotations,
            )

            # Create policy rules
            rules = [self._create_policy_rule(rule) for rule in spec.rules]

            # Create role
            role = client.V1Role(
                api_version="rbac.authorization.k8s.io/v1",
                kind="Role",
                metadata=metadata,
                rules=rules,
            )

            self.logger.debug(f"Generated Role {spec.name} for namespace {spec.namespace}")
            return role

        except Exception as e:
            self.logger.error(f"Error generating Role {spec.name}: {e}", exc_info=True)
            raise

    def _create_policy_rule(self, rule: PolicyRule) -> client.V1PolicyRule:
        """Create V1PolicyRule from PolicyRule.
        
        Handles both resource-based rules (api_groups + resources) and
        non-resource rules (non_resource_urls).
        
        Args:
            rule: PolicyRule with either resources or non_resource_urls
            
        Returns:
            V1PolicyRule Kubernetes client object
        """
        return client.V1PolicyRule(
            api_groups=rule.api_groups if rule.api_groups else None,
            resources=rule.resources if rule.resources else None,
            verbs=rule.verbs,
            resource_names=rule.resource_names,
            non_resource_ur_ls=rule.non_resource_urls if rule.non_resource_urls else None,
        )


class RoleBindingGenerator(BaseGenerator):
    """Generates V1RoleBinding from RoleBindingSpec."""

    def generate(self, spec: RoleBindingSpec) -> client.V1RoleBinding:
        """
        Generate V1RoleBinding from RoleBindingSpec.

        Args:
            spec: RoleBindingSpec Pydantic model

        Returns:
            V1RoleBinding Kubernetes client object
        """
        try:
            # Create metadata
            metadata = self.create_metadata(
                name=spec.name,
                namespace=spec.namespace,
                labels=spec.labels,
                annotations=spec.annotations,
            )

            # Create role reference
            role_ref = self._create_role_ref(spec.role_ref)

            # Create subjects
            subjects = [self._create_subject(subject) for subject in spec.subjects]

            # Create role binding
            role_binding = client.V1RoleBinding(
                api_version="rbac.authorization.k8s.io/v1",
                kind="RoleBinding",
                metadata=metadata,
                role_ref=role_ref,
                subjects=subjects,
            )

            self.logger.debug(
                f"Generated RoleBinding {spec.name} for namespace {spec.namespace}"
            )
            return role_binding

        except Exception as e:
            self.logger.error(
                f"Error generating RoleBinding {spec.name}: {e}", exc_info=True
            )
            raise

    def _create_role_ref(self, role_ref: RoleRef) -> client.V1RoleRef:
        """Create V1RoleRef from RoleRef."""
        return client.V1RoleRef(
            api_group=role_ref.api_group,
            kind=role_ref.kind,
            name=role_ref.name,
        )

    def _create_subject(self, subject: Subject) -> client.RbacV1Subject:
        """Create RbacV1Subject from Subject."""
        return client.RbacV1Subject(
            kind=subject.kind,
            name=subject.name,
            namespace=subject.namespace,
        )

