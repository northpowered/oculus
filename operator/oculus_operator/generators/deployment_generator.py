"""
Generator for Kubernetes Deployments.
"""

import logging
from kubernetes import client

from oculus_operator.generators.base import BaseGenerator
from oculus_operator.k8s_models.deployment import DeploymentSpec, PodTemplateSpec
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


class DeploymentGenerator(BaseGenerator):
    """Generates V1Deployment from DeploymentSpec."""

    def generate(self, spec: DeploymentSpec) -> client.V1Deployment:
        """
        Generate V1Deployment from DeploymentSpec.

        Args:
            spec: DeploymentSpec Pydantic model

        Returns:
            V1Deployment Kubernetes client object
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

            # Create selector
            selector = client.V1LabelSelector(match_labels=spec.selector)

            # Create deployment spec
            deployment_spec = client.V1DeploymentSpec(
                replicas=spec.replicas,
                selector=selector,
                template=pod_template,
            )

            # Create deployment
            deployment = client.V1Deployment(
                api_version="apps/v1",
                kind="Deployment",
                metadata=metadata,
                spec=deployment_spec,
            )

            self.logger.debug(f"Generated Deployment {spec.name} for namespace {spec.namespace}")
            return deployment

        except Exception as e:
            self.logger.error(f"Error generating Deployment {spec.name}: {e}", exc_info=True)
            raise

    def _create_pod_template_spec(
        self, template: PodTemplateSpec
    ) -> client.V1PodTemplateSpec:
        """Create V1PodTemplateSpec from PodTemplateSpec."""
        # Create pod metadata
        pod_metadata = client.V1ObjectMeta(
            labels=template.labels,
            annotations=template.annotations,
        )

        # Create containers
        containers = [self._create_container(container) for container in template.containers]

        # Create init containers
        init_containers = None
        if template.init_containers:
            init_containers = [self._create_container(container) for container in template.init_containers]

        # Create volumes
        volumes = None
        if template.volumes:
            volumes = [self._create_volume(volume) for volume in template.volumes]

        # Create security context
        security_context = None
        if template.security_context:
            security_context = self._create_security_context(template.security_context)

        # Create pod spec
        pod_spec = client.V1PodSpec(
            containers=containers,
            init_containers=init_containers,
            volumes=volumes,
            security_context=security_context,
            service_account_name=template.service_account_name,
            node_selector=template.node_selector,
        )

        return client.V1PodTemplateSpec(metadata=pod_metadata, spec=pod_spec)

    def _create_container(self, container: ContainerSpec) -> client.V1Container:
        """Create V1Container from ContainerSpec."""
        # Create environment variables
        env = None
        if container.env:
            env = [self._create_env_var(env_var) for env_var in container.env]

        # Create ports
        ports = None
        if container.ports:
            ports = [self._create_container_port(port) for port in container.ports]

        # Create volume mounts
        volume_mounts = None
        if container.volume_mounts:
            volume_mounts = [
                self._create_volume_mount(vm) for vm in container.volume_mounts
            ]

        # Create resource requirements
        resources = None
        if container.resources:
            resources = self._create_resource_requirements(container.resources)

        # Create probes - support both legacy (probes) and new direct fields
        liveness_probe = None
        readiness_probe = None
        startup_probe = None
        if container.probes:
            if container.probes.liveness:
                liveness_probe = self._create_probe(container.probes.liveness)
            if container.probes.readiness:
                readiness_probe = self._create_probe(container.probes.readiness)
            if container.probes.startup:
                startup_probe = self._create_probe(container.probes.startup)
        # New direct probe fields take precedence
        if container.liveness_probe:
            liveness_probe = self._create_probe(container.liveness_probe)
        if container.readiness_probe:
            readiness_probe = self._create_probe(container.readiness_probe)
        if container.startup_probe:
            startup_probe = self._create_probe(container.startup_probe)

        # Create container security context
        container_security_context = None
        if container.security_context:
            container_security_context = self._create_container_security_context(
                container.security_context
            )

        return client.V1Container(
            name=container.name,
            image=container.image,
            command=container.command,
            args=container.args,
            env=env,
            ports=ports,
            volume_mounts=volume_mounts,
            resources=resources,
            liveness_probe=liveness_probe,
            readiness_probe=readiness_probe,
            startup_probe=startup_probe,
            image_pull_policy=container.image_pull_policy,
            security_context=container_security_context,
        )

    def _create_env_var(self, env_var: EnvVarSpec) -> client.V1EnvVar:
        """Create V1EnvVar from EnvVarSpec."""
        value_from = None
        if env_var.value_from:
            if env_var.value_from.secret_key_ref:
                value_from = client.V1EnvVarSource(
                    secret_key_ref=client.V1SecretKeySelector(
                        name=env_var.value_from.secret_key_ref.name,
                        key=env_var.value_from.secret_key_ref.key,
                        optional=env_var.value_from.secret_key_ref.optional,
                    )
                )
            elif env_var.value_from.config_map_key_ref:
                value_from = client.V1EnvVarSource(
                    config_map_key_ref=client.V1ConfigMapKeySelector(
                        name=env_var.value_from.config_map_key_ref.name,
                        key=env_var.value_from.config_map_key_ref.key,
                        optional=env_var.value_from.config_map_key_ref.optional,
                    )
                )
            elif env_var.value_from.field_ref:
                value_from = client.V1EnvVarSource(
                    field_ref=client.V1ObjectFieldSelector(
                        field_path=env_var.value_from.field_ref.field_path,
                        api_version=env_var.value_from.field_ref.api_version,
                    )
                )

        return client.V1EnvVar(
            name=env_var.name,
            value=env_var.value,
            value_from=value_from,
        )

    def _create_container_port(self, port: PortSpec) -> client.V1ContainerPort:
        """Create V1ContainerPort from PortSpec."""
        return client.V1ContainerPort(
            name=port.name,
            container_port=port.container_port,
            protocol=port.protocol,
        )

    def _create_volume_mount(
        self, volume_mount: VolumeMountSpec
    ) -> client.V1VolumeMount:
        """Create V1VolumeMount from VolumeMountSpec."""
        return client.V1VolumeMount(
            name=volume_mount.name,
            mount_path=volume_mount.mount_path,
            read_only=volume_mount.read_only,
            sub_path=volume_mount.sub_path,
        )

    def _create_resource_requirements(
        self, resources: ResourceConfig
    ) -> client.V1ResourceRequirements:
        """Create V1ResourceRequirements from ResourceConfig."""
        requests = None
        limits = None

        if resources.requests:
            requests = {}
            if resources.requests.cpu:
                requests["cpu"] = resources.requests.cpu
            if resources.requests.memory:
                requests["memory"] = resources.requests.memory

        if resources.limits:
            limits = {}
            if resources.limits.cpu:
                limits["cpu"] = resources.limits.cpu
            if resources.limits.memory:
                limits["memory"] = resources.limits.memory

        return client.V1ResourceRequirements(requests=requests, limits=limits)

    def _create_probe(self, probe: ProbeSpec) -> client.V1Probe:
        """Create V1Probe from ProbeSpec."""
        http_get = None
        if probe.http_get:
            # Handle port (can be int or str)
            port = probe.http_get.port
            http_get = client.V1HTTPGetAction(
                path=probe.http_get.path,
                port=port,
                scheme=probe.http_get.scheme,
                host=probe.http_get.host,
            )

        return client.V1Probe(
            http_get=http_get,
            initial_delay_seconds=probe.initial_delay_seconds,
            period_seconds=probe.period_seconds,
            timeout_seconds=probe.timeout_seconds,
            success_threshold=probe.success_threshold,
            failure_threshold=probe.failure_threshold,
        )

    def _create_volume(self, volume: VolumeSpec) -> client.V1Volume:
        """Create V1Volume from VolumeSpec."""
        config_map = None
        secret = None
        empty_dir = None

        if volume.config_map:
            config_map = client.V1ConfigMapVolumeSource(
                name=volume.config_map.name,
                items=volume.config_map.items,
                default_mode=volume.config_map.default_mode,
            )

        if volume.secret:
            secret = client.V1SecretVolumeSource(
                secret_name=volume.secret.secret_name,
                items=volume.secret.items,
                default_mode=volume.secret.default_mode,
            )

        if volume.empty_dir:
            empty_dir = client.V1EmptyDirVolumeSource(
                medium=volume.empty_dir.medium,
                size_limit=volume.empty_dir.size_limit,
            )

        return client.V1Volume(
            name=volume.name,
            config_map=config_map,
            secret=secret,
            empty_dir=empty_dir,
        )

    def _create_security_context(
        self, security_context: PodSecurityContext
    ) -> client.V1PodSecurityContext:
        """Create V1PodSecurityContext from PodSecurityContext."""
        return client.V1PodSecurityContext(
            fs_group=security_context.fs_group,
            run_as_user=security_context.run_as_user,
            run_as_group=security_context.run_as_group,
            run_as_non_root=security_context.run_as_non_root,
            supplemental_groups=security_context.supplemental_groups,
        )

    def _create_container_security_context(
        self, security_context: SecurityContext
    ) -> client.V1SecurityContext:
        """Create V1SecurityContext (container-level) from SecurityContext."""
        capabilities = None
        if security_context.capabilities:
            add = security_context.capabilities.get("add")
            drop = security_context.capabilities.get("drop")
            capabilities = client.V1Capabilities(add=add, drop=drop)

        return client.V1SecurityContext(
            run_as_user=security_context.run_as_user,
            run_as_group=security_context.run_as_group,
            run_as_non_root=security_context.run_as_non_root,
            allow_privilege_escalation=security_context.allow_privilege_escalation,
            read_only_root_filesystem=security_context.read_only_root_filesystem,
            privileged=security_context.privileged,
            capabilities=capabilities,
        )

