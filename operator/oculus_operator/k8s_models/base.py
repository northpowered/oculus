"""
Base Pydantic models for Kubernetes resources.
"""

from typing import Optional, List, Union, Dict
from pydantic import BaseModel, Field, ConfigDict

from oculus_operator.models import ResourceConfig


class SecretKeyRef(BaseModel):
    """Secret key reference for environment variables."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., description="Name of the secret")
    key: str = Field(..., description="Key in the secret")
    optional: bool = Field(default=False, description="Whether the key is optional")


class ConfigMapKeySelector(BaseModel):
    """ConfigMap key selector for environment variables."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., description="Name of the ConfigMap")
    key: str = Field(..., description="Key in the ConfigMap")
    optional: bool = Field(default=False, description="Whether the key is optional")


class FieldRef(BaseModel):
    """Field reference for downward API."""
    model_config = ConfigDict(populate_by_name=True)
    
    field_path: str = Field(..., alias="fieldPath", description="Path of the field to select")
    api_version: Optional[str] = Field(None, alias="apiVersion", description="API version")


class EnvVarValueFrom(BaseModel):
    """Environment variable value source."""
    model_config = ConfigDict(populate_by_name=True)
    
    secret_key_ref: Optional[SecretKeyRef] = Field(
        None,
        alias="secretKeyRef",
        description="Secret key reference"
    )
    config_map_key_ref: Optional[ConfigMapKeySelector] = Field(
        None,
        alias="configMapKeyRef",
        description="ConfigMap key reference"
    )
    field_ref: Optional[FieldRef] = Field(
        None,
        alias="fieldRef",
        description="Field reference (downward API)"
    )


class EnvVarSpec(BaseModel):
    """Environment variable specification."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., description="Environment variable name")
    value: Optional[str] = Field(None, description="Environment variable value")
    value_from: Optional[EnvVarValueFrom] = Field(
        None,
        alias="valueFrom",
        description="Source for the environment variable (secretKeyRef or configMapKeyRef)"
    )


class PortSpec(BaseModel):
    """Container port specification."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: Optional[str] = Field(None, description="Port name")
    container_port: int = Field(..., alias="containerPort", description="Container port number")
    protocol: str = Field(default="TCP", description="Port protocol (TCP, UDP, SCTP)")


class VolumeMountSpec(BaseModel):
    """Volume mount specification."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., description="Volume name")
    mount_path: str = Field(..., alias="mountPath", description="Mount path in container")
    read_only: bool = Field(default=False, alias="readOnly", description="Whether mount is read-only")
    sub_path: Optional[str] = Field(None, alias="subPath", description="Sub-path within the volume")


class HTTPGetAction(BaseModel):
    """HTTP GET action for probes."""
    model_config = ConfigDict(populate_by_name=True)
    
    path: str = Field(..., description="Path to probe")
    port: Union[int, str] = Field(..., description="Port to probe (name or number)")
    scheme: str = Field(default="HTTP", description="Scheme (HTTP or HTTPS)")
    host: Optional[str] = Field(None, description="Hostname to probe")


class ProbeSpec(BaseModel):
    """Individual probe specification."""
    model_config = ConfigDict(populate_by_name=True)
    
    http_get: Optional[HTTPGetAction] = Field(None, alias="httpGet", description="HTTP GET action")
    initial_delay_seconds: int = Field(
        default=0,
        alias="initialDelaySeconds",
        description="Initial delay before first probe"
    )
    period_seconds: int = Field(
        default=10,
        alias="periodSeconds",
        description="Period between probes"
    )
    timeout_seconds: int = Field(
        default=1,
        alias="timeoutSeconds",
        description="Probe timeout"
    )
    success_threshold: int = Field(
        default=1,
        alias="successThreshold",
        description="Number of consecutive successes required"
    )
    failure_threshold: int = Field(
        default=3,
        alias="failureThreshold",
        description="Number of consecutive failures required"
    )


class ProbeConfig(BaseModel):
    """Health probe configuration."""
    model_config = ConfigDict(populate_by_name=True)
    
    liveness: Optional[ProbeSpec] = Field(None, description="Liveness probe")
    readiness: Optional[ProbeSpec] = Field(None, description="Readiness probe")
    startup: Optional[ProbeSpec] = Field(None, description="Startup probe")


class EmptyDirVolumeSource(BaseModel):
    """EmptyDir volume source."""
    model_config = ConfigDict(populate_by_name=True)
    
    medium: Optional[str] = Field(None, description="Storage medium (empty string or Memory)")
    size_limit: Optional[str] = Field(None, alias="sizeLimit", description="Size limit (e.g., '1Gi')")


class ConfigMapVolumeSource(BaseModel):
    """ConfigMap volume source."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., description="ConfigMap name")
    items: Optional[List[Dict[str, str]]] = Field(
        None,
        description="Items to project from ConfigMap (key, path)"
    )
    default_mode: Optional[int] = Field(
        None,
        alias="defaultMode",
        description="Default file mode"
    )


class SecretVolumeSource(BaseModel):
    """Secret volume source."""
    model_config = ConfigDict(populate_by_name=True)
    
    secret_name: str = Field(..., alias="secretName", description="Secret name")
    items: Optional[List[Dict[str, str]]] = Field(
        None,
        description="Items to project from Secret (key, path)"
    )
    default_mode: Optional[int] = Field(
        None,
        alias="defaultMode",
        description="Default file mode"
    )


class VolumeSpec(BaseModel):
    """Volume specification."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., description="Volume name")
    config_map: Optional[ConfigMapVolumeSource] = Field(
        None,
        alias="configMap",
        description="ConfigMap volume source"
    )
    secret: Optional[SecretVolumeSource] = Field(
        None,
        description="Secret volume source"
    )
    empty_dir: Optional[EmptyDirVolumeSource] = Field(
        None,
        alias="emptyDir",
        description="EmptyDir volume source"
    )


class PodSecurityContext(BaseModel):
    """Pod-level security context."""
    model_config = ConfigDict(populate_by_name=True)
    
    fs_group: Optional[int] = Field(None, alias="fsGroup", description="File system group ID")
    run_as_user: Optional[int] = Field(None, alias="runAsUser", description="User ID to run as")
    run_as_group: Optional[int] = Field(None, alias="runAsGroup", description="Group ID to run as")
    run_as_non_root: Optional[bool] = Field(
        None,
        alias="runAsNonRoot",
        description="Run as non-root user"
    )
    supplemental_groups: Optional[List[int]] = Field(
        None,
        alias="supplementalGroups",
        description="Supplemental group IDs"
    )


class SecurityContext(BaseModel):
    """Container-level security context."""
    model_config = ConfigDict(populate_by_name=True)
    
    run_as_user: Optional[int] = Field(None, alias="runAsUser", description="User ID to run as")
    run_as_group: Optional[int] = Field(None, alias="runAsGroup", description="Group ID to run as")
    run_as_non_root: Optional[bool] = Field(
        None,
        alias="runAsNonRoot",
        description="Run as non-root user"
    )
    allow_privilege_escalation: Optional[bool] = Field(
        None,
        alias="allowPrivilegeEscalation",
        description="Allow privilege escalation"
    )
    read_only_root_filesystem: Optional[bool] = Field(
        None,
        alias="readOnlyRootFilesystem",
        description="Read-only root filesystem"
    )
    privileged: Optional[bool] = Field(None, description="Run container in privileged mode")
    capabilities: Optional[Dict[str, List[str]]] = Field(
        None,
        description="Capabilities to add/drop"
    )


class ContainerSpec(BaseModel):
    """Container specification."""
    model_config = ConfigDict(populate_by_name=True)
    
    name: str = Field(..., description="Container name")
    image: str = Field(..., description="Container image")
    args: Optional[List[str]] = Field(None, description="Container arguments")
    command: Optional[List[str]] = Field(None, description="Container command")
    env: Optional[List[EnvVarSpec]] = Field(None, description="Environment variables")
    resources: Optional[ResourceConfig] = Field(None, description="Resource configuration")
    ports: Optional[List[PortSpec]] = Field(None, description="Container ports")
    volume_mounts: Optional[List[VolumeMountSpec]] = Field(
        None,
        alias="volumeMounts",
        description="Volume mounts"
    )
    probes: Optional[ProbeConfig] = Field(None, description="Health probes (legacy)")
    liveness_probe: Optional[ProbeSpec] = Field(
        None,
        alias="livenessProbe",
        description="Liveness probe"
    )
    readiness_probe: Optional[ProbeSpec] = Field(
        None,
        alias="readinessProbe",
        description="Readiness probe"
    )
    startup_probe: Optional[ProbeSpec] = Field(
        None,
        alias="startupProbe",
        description="Startup probe"
    )
    image_pull_policy: Optional[str] = Field(
        None,
        alias="imagePullPolicy",
        description="Image pull policy (Always, IfNotPresent, Never)"
    )
    security_context: Optional[SecurityContext] = Field(
        None,
        alias="securityContext",
        description="Container security context"
    )

