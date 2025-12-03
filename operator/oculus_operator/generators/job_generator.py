"""
Generator for Kubernetes Jobs.
"""

import logging
from kubernetes import client

from oculus_operator.generators.base import BaseGenerator
from oculus_operator.k8s_models.job import JobSpec
from oculus_operator.k8s_models.deployment import PodTemplateSpec
from oculus_operator.k8s_models.base import (
    ContainerSpec,
    EnvVarSpec,
    PortSpec,
    VolumeMountSpec,
    ProbeSpec,
    VolumeSpec,
    SecurityContext,
    PodSecurityContext,
    ResourceConfig,
)

logger = logging.getLogger(__name__)


class JobGenerator(BaseGenerator):
    """Generates V1Job from JobSpec."""

    def generate(self, spec: JobSpec) -> client.V1Job:
        """
        Generate V1Job from JobSpec.

        Args:
            spec: JobSpec Pydantic model

        Returns:
            V1Job Kubernetes client object
        """
        try:
            # Create metadata
            metadata = self.create_metadata(
                name=spec.name,
                namespace=spec.namespace,
                labels=spec.labels,
                annotations=spec.annotations,
            )

            # Create pod template
            pod_template = self._create_pod_template_spec(spec.template)

            # Create job spec
            job_spec = client.V1JobSpec(
                template=pod_template,
                backoff_limit=spec.backoff_limit,
                ttl_seconds_after_finished=spec.ttl_seconds_after_finished,
                active_deadline_seconds=spec.active_deadline_seconds,
            )

            job = client.V1Job(
                api_version="batch/v1",
                kind="Job",
                metadata=metadata,
                spec=job_spec,
            )

            logger.debug(f"Generated Job: {spec.name}")
            return job

        except Exception as e:
            logger.error(f"Failed to generate Job: {e}")
            raise

    def _create_pod_template_spec(
        self, template: PodTemplateSpec
    ) -> client.V1PodTemplateSpec:
        """Create V1PodTemplateSpec from PodTemplateSpec."""
        containers = [self._create_container(c) for c in template.containers]

        # Handle init containers
        init_containers = None
        if template.init_containers:
            init_containers = [
                self._create_container(c) for c in template.init_containers
            ]

        # Handle volumes
        volumes = None
        if template.volumes:
            volumes = [self._create_volume(v) for v in template.volumes]

        # Create pod spec
        pod_spec = client.V1PodSpec(
            containers=containers,
            init_containers=init_containers,
            service_account_name=template.service_account_name,
            security_context=self._create_security_context(template.security_context)
            if template.security_context
            else None,
            volumes=volumes,
            restart_policy="OnFailure",  # Jobs typically use OnFailure
        )

        # Create metadata for pod template
        pod_metadata = client.V1ObjectMeta(
            labels=template.labels,
            annotations=template.annotations,
        )

        return client.V1PodTemplateSpec(metadata=pod_metadata, spec=pod_spec)

    def _create_container(self, container: ContainerSpec) -> client.V1Container:
        """Create V1Container from ContainerSpec."""
        env_vars = None
        if container.env:
            env_vars = [
                client.V1EnvVar(
                    name=env.name,
                    value=env.value,
                    value_from=self._create_env_var_source(env.value_from)
                    if env.value_from
                    else None,
                )
                for env in container.env
            ]

        ports = None
        if container.ports:
            ports = [
                client.V1ContainerPort(
                    name=port.name,
                    container_port=port.container_port,
                    protocol=port.protocol or "TCP",
                )
                for port in container.ports
            ]

        volume_mounts = None
        if container.volume_mounts:
            volume_mounts = [
                client.V1VolumeMount(
                    name=vm.name,
                    mount_path=vm.mount_path,
                    sub_path=vm.sub_path,
                    read_only=vm.read_only,
                )
                for vm in container.volume_mounts
            ]

        resources = None
        if container.resources:
            resources = self._create_resources(container.resources)

        return client.V1Container(
            name=container.name,
            image=container.image,
            command=container.command,
            args=container.args,
            env=env_vars,
            ports=ports,
            volume_mounts=volume_mounts,
            resources=resources,
            image_pull_policy=container.image_pull_policy or "IfNotPresent",
            # Note: ContainerSpec doesn't have security_context
            # Security context is set at the pod level via PodTemplateSpec.security_context
        )

    def _create_env_var_source(self, value_from) -> client.V1EnvVarSource:
        """Create V1EnvVarSource from EnvVarSource spec."""
        if value_from.secret_key_ref:
            return client.V1EnvVarSource(
                secret_key_ref=client.V1SecretKeySelector(
                    name=value_from.secret_key_ref.name, key=value_from.secret_key_ref.key
                )
            )
        if value_from.config_map_key_ref:
            return client.V1EnvVarSource(
                config_map_key_ref=client.V1ConfigMapKeySelector(
                    name=value_from.config_map_key_ref.name,
                    key=value_from.config_map_key_ref.key,
                )
            )
        return None

    def _create_resources(
        self, resources: ResourceConfig
    ) -> client.V1ResourceRequirements:
        """Create V1ResourceRequirements from ResourceConfig."""
        requests = {}
        limits = {}

        if resources.requests:
            if resources.requests.cpu:
                requests["cpu"] = resources.requests.cpu
            if resources.requests.memory:
                requests["memory"] = resources.requests.memory

        if resources.limits:
            if resources.limits.cpu:
                limits["cpu"] = resources.limits.cpu
            if resources.limits.memory:
                limits["memory"] = resources.limits.memory

        return client.V1ResourceRequirements(requests=requests, limits=limits)

    def _create_security_context(
        self, security_context: PodSecurityContext
    ) -> client.V1PodSecurityContext:
        """Create V1PodSecurityContext from PodSecurityContext."""
        return client.V1PodSecurityContext(
            run_as_user=security_context.run_as_user,
            run_as_group=security_context.run_as_group,
            fs_group=security_context.fs_group,
            run_as_non_root=security_context.run_as_non_root,
        )

    def _create_volume(self, volume: VolumeSpec) -> client.V1Volume:
        """Create V1Volume from VolumeSpec."""
        if volume.config_map:
            return client.V1Volume(
                name=volume.name,
                config_map=client.V1ConfigMapVolumeSource(
                    name=volume.config_map.name, default_mode=volume.config_map.default_mode
                ),
            )
        if volume.secret:
            return client.V1Volume(
                name=volume.name,
                secret=client.V1SecretVolumeSource(
                    secret_name=volume.secret.secret_name,
                    default_mode=volume.secret.default_mode,
                ),
            )
        if volume.empty_dir:
            return client.V1Volume(
                name=volume.name,
                empty_dir=client.V1EmptyDirVolumeSource(
                    medium=volume.empty_dir.medium, size_limit=volume.empty_dir.size_limit
                ),
            )
        if volume.persistent_volume_claim:
            return client.V1Volume(
                name=volume.name,
                persistent_volume_claim=client.V1PersistentVolumeClaimVolumeSource(
                    claim_name=volume.persistent_volume_claim.claim_name
                ),
            )

        raise ValueError(f"Unknown volume type for volume: {volume.name}")

