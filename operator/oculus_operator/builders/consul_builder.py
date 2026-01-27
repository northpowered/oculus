"""
Builder for Consul component resources.
"""

import logging
from typing import List, Any, Optional
from oculus_operator.models import (
    OculusSpec,
    ResourceConfig,
    ResourceRequests,
    ResourceLimits,
)
from oculus_operator.builders.base import BaseComponentBuilder
from oculus_operator.generators import (
    ConfigMapGenerator,
    StatefulSetGenerator,
    ServiceGenerator,
    ServiceAccountGenerator,
    RoleGenerator,
    RoleBindingGenerator,
)
from oculus_operator.renderers import ConsulRenderer
from oculus_operator.k8s_models.configmap import ConfigMapSpec
from oculus_operator.k8s_models.statefulset import StatefulSetSpec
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
    VolumeMountSpec,
    VolumeSpec,
    ConfigMapVolumeSource,
    EmptyDirVolumeSource,
    HTTPGetAction,
    ProbeSpec,
    ProbeConfig,
    SecurityContext,
    PodSecurityContext,
)
from oculus_operator.constants.ports import CONSUL_PORTS

logger = logging.getLogger(__name__)


class ConsulBuilder(BaseComponentBuilder):
    """Builder for Consul component resources."""

    # Role for Consul - service mesh / service discovery
    ROLE = "service-mesh"

    def __init__(self):
        """Initialize Consul builder."""
        super().__init__("consul")
        self.configmap_gen = ConfigMapGenerator()
        self.statefulset_gen = StatefulSetGenerator()
        self.service_gen = ServiceGenerator()
        self.sa_gen = ServiceAccountGenerator()
        self.role_gen = RoleGenerator()
        self.rb_gen = RoleBindingGenerator()
        self.renderer: Optional[ConsulRenderer] = None

    def build_all(self, namespace: str, spec: OculusSpec, cluster_name: Optional[str] = None) -> List[Any]:
        """Build all Consul resources."""
        # Consul is always enabled if any component uses it
        # For now, we'll build it if mimir, loki, or tempo is enabled
        if not (spec.mimir.enabled or spec.loki.enabled or spec.tempo.enabled):
            self.logger.info("Consul not needed, skipping resource generation")
            return []

        # Set cluster name for label generation
        if cluster_name:
            self.cluster_name = cluster_name

        # Initialize renderer once
        self.renderer = ConsulRenderer(namespace, spec)

        resources = []
        resources.extend(self._build_rbac(namespace, spec))
        resources.append(self._build_configmap(namespace, spec))
        resources.append(self._build_statefulset(namespace, spec))
        resources.append(self._build_service(namespace, spec))
        resources.append(self._build_headless_service(namespace, spec))

        self.logger.info(
            f"Built {len(resources)} Consul resources for namespace {namespace}"
        )
        return resources

    def _build_rbac(self, namespace: str, spec: OculusSpec) -> List[Any]:
        """Build RBAC resources."""
        labels = self.get_base_labels()
        sa_name = self.component_name

        sa_spec = ServiceAccountSpec(name=sa_name, namespace=namespace, labels=labels)
        service_account = self.sa_gen.generate(sa_spec)

        role_spec = RoleSpec(
            name=sa_name,
            namespace=namespace,
            labels=labels,
            rules=[
                PolicyRule(
                    api_groups=[""],
                    resources=["configmaps", "secrets"],
                    verbs=["get", "list", "watch"],
                )
            ],
        )
        role = self.role_gen.generate(role_spec)

        role_binding_spec = RoleBindingSpec(
            name=sa_name,
            namespace=namespace,
            labels=labels,
            role_ref=RoleRef(
                api_group="rbac.authorization.k8s.io", kind="Role", name=sa_name
            ),
            subjects=[
                Subject(kind="ServiceAccount", name=sa_name, namespace=namespace)
            ],
        )
        role_binding = self.rb_gen.generate(role_binding_spec)

        return [service_account, role, role_binding]

    def _build_configmap(self, namespace: str, spec: OculusSpec) -> Any:
        """Build Consul ConfigMap."""
        labels = self.get_base_labels()
        config_json = self.renderer.render("server")

        configmap_spec = ConfigMapSpec(
            name=f"{self.component_name}-config",
            namespace=namespace,
            labels=labels,
            data={"consul.json": config_json},
        )

        return self.configmap_gen.generate(configmap_spec)

    def _build_statefulset(self, namespace: str, spec: OculusSpec) -> Any:
        """Build Consul StatefulSet."""
        labels = self.get_base_labels()
        selector = self.get_selector_labels()

        # Get replicas from consul config or default to 3 for proper quorum
        replicas = 3
        if spec.consul and hasattr(spec.consul, 'replicas'):
            replicas = spec.consul.replicas or 3

        component_config = self._get_component_config(spec)
        resources = (
            component_config.resources
            if component_config and component_config.resources
            else ResourceConfig(
                requests=ResourceRequests(cpu="100m", memory="128Mi"),
                limits=ResourceLimits(cpu="500m", memory="512Mi"),
            )
        )

        # Init container to copy config from read-only ConfigMap to writable volume
        init_copy_config = ContainerSpec(
            name="copy-config",
            image="busybox:latest",
            command=["sh", "-c", "cp /consul/config-ro/* /consul/config/"],
            volume_mounts=[
                VolumeMountSpec(name="config-ro", mount_path="/consul/config-ro"),
                VolumeMountSpec(name="config", mount_path="/consul/config"),
            ],
            image_pull_policy="IfNotPresent",
        )

        # Init container to fix permissions on data directory (PVC)
        # Consul runs as user 100, group 1000 - ensure data dir is writable
        init_fix_perms = ContainerSpec(
            name="fix-data-permissions",
            image="busybox:latest",
            command=[
                "sh",
                "-c",
                "chown -R 100:1000 /consul/data && chmod -R 755 /consul/data",
            ],
            volume_mounts=[
                VolumeMountSpec(name="data", mount_path="/consul/data"),
            ],
            image_pull_policy="IfNotPresent",
            # This init container needs to run as root to chown
            # security_context will be added at pod level
        )

        container = ContainerSpec(
            name=self.component_name,
            image=self.get_image(spec),
            args=["agent", "-config-dir=/consul/config", "-data-dir=/consul/data"],
            ports=[
                PortSpec(name="http", container_port=CONSUL_PORTS.http),
                PortSpec(name="dns", container_port=CONSUL_PORTS.dns),
                PortSpec(name="server", container_port=CONSUL_PORTS.server),
                PortSpec(name="serf-lan", container_port=CONSUL_PORTS.serf_lan),
                PortSpec(name="serf-wan", container_port=CONSUL_PORTS.serf_wan),
            ],
            volume_mounts=[
                VolumeMountSpec(name="config", mount_path="/consul/config"),
                VolumeMountSpec(name="data", mount_path="/consul/data"),
            ],
            resources=resources,
            image_pull_policy="IfNotPresent",
            probes=ProbeConfig(
                startup=ProbeSpec(
                    http_get=HTTPGetAction(path="/v1/status/leader", port=CONSUL_PORTS.http),
                    initial_delay_seconds=5,
                    period_seconds=10,
                    timeout_seconds=5,
                    failure_threshold=30,  # 30 * 10s = 5 minutes max for initial startup
                ),
                liveness=ProbeSpec(
                    http_get=HTTPGetAction(path="/v1/status/leader", port=CONSUL_PORTS.http),
                    initial_delay_seconds=30,
                    period_seconds=10,
                    timeout_seconds=5,
                ),
                readiness=ProbeSpec(
                    http_get=HTTPGetAction(path="/v1/status/leader", port=CONSUL_PORTS.http),
                    initial_delay_seconds=10,
                    period_seconds=5,
                    timeout_seconds=3,
                ),
            ),
        )

        from ..k8s_models.deployment import PodTemplateSpec
        from ..k8s_models.statefulset import VolumeClaimTemplate

        pod_template = PodTemplateSpec(
            init_containers=[init_fix_perms, init_copy_config],
            containers=[container],
            service_account_name=self.component_name,
            security_context=PodSecurityContext(
                fs_group=1000,
                # Don't set run_as_user/run_as_non_root at pod level
                # Allow init containers to run as root, main container as 100
            ),
            volumes=[
                VolumeSpec(
                    name="config-ro",
                    config_map=ConfigMapVolumeSource(
                        name=f"{self.component_name}-config"
                    ),
                ),
                VolumeSpec(name="config", empty_dir=EmptyDirVolumeSource()),
                # data volume now comes from PVC
            ],
            labels=labels,
            annotations={
                "prometheus.io/scrape": "true",
                "prometheus.io/port": str(CONSUL_PORTS.http),
                "prometheus.io/path": "/v1/agent/metrics?format=prometheus",
            },
            node_selector=self._get_node_selector(spec),
        )

        # Add PersistentVolumeClaim for data persistence
        volume_claim_templates = [
            VolumeClaimTemplate(
                name="data",
                access_modes=["ReadWriteOnce"],
                resources={"requests": {"storage": "10Gi"}},
                storage_class=None,  # Use default storage class
            )
        ]

        statefulset_spec = StatefulSetSpec(
            name=self.component_name,
            namespace=namespace,
            replicas=replicas,
            service_name=f"{self.component_name}-headless",
            pod_management_policy="OrderedReady",
            selector=selector,
            template=pod_template,
            volume_claim_templates=volume_claim_templates,
            labels=labels,
        )

        return self.statefulset_gen.generate(statefulset_spec)

    def _build_service(self, namespace: str, spec: OculusSpec) -> Any:
        """Build Consul Service."""
        labels = self.get_base_labels()
        selector = self.get_selector_labels()

        service_spec = ServiceSpec(
            name=self.component_name,
            namespace=namespace,
            labels=labels,
            selector=selector,
            ports=[
                ServicePort(name="http", port=CONSUL_PORTS.http, target_port=CONSUL_PORTS.http),
                ServicePort(name="dns", port=CONSUL_PORTS.dns, target_port=CONSUL_PORTS.dns),
            ],
            type="ClusterIP",
        )

        return self.service_gen.generate(service_spec)

    def _build_headless_service(self, namespace: str, spec: OculusSpec) -> Any:
        """Build Consul Headless Service for StatefulSet DNS."""
        labels = self.get_base_labels()
        selector = self.get_selector_labels()

        service_spec = ServiceSpec(
            name=f"{self.component_name}-headless",
            namespace=namespace,
            labels=labels,
            selector=selector,
            ports=[
                ServicePort(name="http", port=CONSUL_PORTS.http, target_port=CONSUL_PORTS.http),
                ServicePort(name="dns", port=CONSUL_PORTS.dns, target_port=CONSUL_PORTS.dns),
                ServicePort(name="server", port=CONSUL_PORTS.server, target_port=CONSUL_PORTS.server),
                ServicePort(name="serf-lan", port=CONSUL_PORTS.serf_lan, target_port=CONSUL_PORTS.serf_lan),
            ],
            type="ClusterIP",
            cluster_ip="None",  # Headless service for StatefulSet DNS
        )

        return self.service_gen.generate(service_spec)
