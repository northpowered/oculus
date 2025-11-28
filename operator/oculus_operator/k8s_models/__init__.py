"""
Pydantic models for Kubernetes resources.

This module provides Pydantic models that represent Kubernetes resources,
enabling type-safe manifest generation and validation.
"""

from oculus_operator.k8s_models.base import (
    ContainerSpec,
    EnvVarSpec,
    EnvVarValueFrom,
    PortSpec,
    VolumeMountSpec,
    ProbeConfig,
    ProbeSpec,
    HTTPGetAction,
    VolumeSpec,
    SecurityContext,
    SecretKeyRef,
    ConfigMapKeySelector,
    EmptyDirVolumeSource,
    ConfigMapVolumeSource,
    SecretVolumeSource,
)
from oculus_operator.k8s_models.deployment import DeploymentSpec, PodTemplateSpec
from oculus_operator.k8s_models.statefulset import (
    StatefulSetSpec,
    VolumeClaimTemplate,
    StorageResourceRequirements,
)
from oculus_operator.k8s_models.service import ServiceSpec, ServicePort
from oculus_operator.k8s_models.configmap import ConfigMapSpec
from oculus_operator.k8s_models.rbac import (
    ServiceAccountSpec,
    RoleSpec,
    PolicyRule,
    RoleBindingSpec,
    RoleRef,
    Subject,
)
from oculus_operator.k8s_models.ingress import (
    IngressSpec,
    IngressRule,
    IngressPath,
    IngressServiceBackend,
    IngressTLS,
)

__all__ = [
    # Base models
    "ContainerSpec",
    "EnvVarSpec",
    "EnvVarValueFrom",
    "PortSpec",
    "VolumeMountSpec",
    "ProbeConfig",
    "ProbeSpec",
    "HTTPGetAction",
    "VolumeSpec",
    "SecurityContext",
    "SecretKeyRef",
    "ConfigMapKeySelector",
    "EmptyDirVolumeSource",
    "ConfigMapVolumeSource",
    "SecretVolumeSource",
    # Deployment models
    "DeploymentSpec",
    "PodTemplateSpec",
    # StatefulSet models
    "StatefulSetSpec",
    "VolumeClaimTemplate",
    "StorageResourceRequirements",
    # Service models
    "ServiceSpec",
    "ServicePort",
    # ConfigMap models
    "ConfigMapSpec",
    # RBAC models
    "ServiceAccountSpec",
    "RoleSpec",
    "PolicyRule",
    "RoleBindingSpec",
    "RoleRef",
    "Subject",
    # Ingress models
    "IngressSpec",
    "IngressRule",
    "IngressPath",
    "IngressServiceBackend",
    "IngressTLS",
]

