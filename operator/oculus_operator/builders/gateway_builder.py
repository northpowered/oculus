"""
Builder for Gateway component resources.
"""

import logging
from typing import List, Any, Optional
from kubernetes import client
from oculus_operator.models import (
    OculusSpec,
    ResourceConfig,
    ResourceRequests,
    ResourceLimits,
)
from oculus_operator.builders.base import BaseComponentBuilder
from oculus_operator.templates import (
    TraefikStaticConfigTemplate,
    TraefikDynamicConfigTemplate,
)
from oculus_operator.generators import (
    ConfigMapGenerator,
    DeploymentGenerator,
    ServiceGenerator,
    ServiceAccountGenerator,
    RoleGenerator,
    RoleBindingGenerator,
    IngressGenerator,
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
    VolumeMountSpec,
    VolumeSpec,
    ConfigMapVolumeSource,
    SecretVolumeSource,
    SecurityContext,
    PodSecurityContext,
    ProbeSpec,
    ProbeConfig,
    HTTPGetAction,
)
from oculus_operator.constants.ports import GATEWAY_PORTS
from oculus_operator.k8s_models.ingress import (
    IngressSpec,
    IngressRule,
    IngressPath,
    IngressServiceBackend,
    IngressTLS,
)

logger = logging.getLogger(__name__)


class GatewayBuilder(BaseComponentBuilder):
    """Builder for Gateway component resources."""

    # Role for Gateway - API gateway / ingress
    ROLE = "gateway"

    def __init__(self):
        """Initialize Gateway builder."""
        super().__init__("gateway")
        self.configmap_gen = ConfigMapGenerator()
        self.deployment_gen = DeploymentGenerator()
        self.service_gen = ServiceGenerator()
        self.sa_gen = ServiceAccountGenerator()
        self.role_gen = RoleGenerator()
        self.rb_gen = RoleBindingGenerator()
        self.ingress_gen = IngressGenerator()

    def build_all(self, namespace: str, spec: OculusSpec, cluster_name: Optional[str] = None) -> List[Any]:
        """Build all Gateway resources."""
        if not self.is_enabled(spec):
            self.logger.info("Gateway is disabled, skipping resource generation")
            return []

        # Set cluster name for label generation
        if cluster_name:
            self.cluster_name = cluster_name

        resources = []

        # RBAC
        resources.extend(self._build_rbac(namespace, spec))

        # ConfigMaps
        resources.append(self._build_static_config_map(namespace, spec))
        resources.append(self._build_dynamic_config_map(namespace, spec))

        # Deployment
        resources.append(self._build_deployment(namespace, spec))

        # Services
        resources.append(self._build_service(namespace, spec))
        resources.append(self._build_metrics_service(namespace, spec))

        # Ingress (if enabled)
        if spec.gateway.ingress and spec.gateway.ingress.enabled:
            ingress = self._build_ingress(namespace, spec)
            if ingress:
                resources.append(ingress)

        self.logger.info(
            f"Built {len(resources)} Gateway resources for namespace {namespace}"
        )
        return resources

    def _build_rbac(self, namespace: str, spec: OculusSpec) -> List[Any]:
        """Build RBAC resources."""
        labels = self.get_base_labels()
        sa_name = f"oculus-{self.component_name}"

        sa_spec = ServiceAccountSpec(name=sa_name, namespace=namespace, labels=labels)
        service_account = self.sa_gen.generate(sa_spec)

        role_spec = RoleSpec(
            name=sa_name,
            namespace=namespace,
            labels=labels,
            rules=[
                PolicyRule(
                    api_groups=[""],
                    resources=["configmaps", "secrets", "services"],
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

    def _build_static_config_map(self, namespace: str, spec: OculusSpec) -> Any:
        """Build static configuration ConfigMap."""
        labels = self.get_base_labels()
        static_config = self._generate_static_config(spec)

        configmap_spec = ConfigMapSpec(
            name=f"oculus-{self.component_name}-static-config",
            namespace=namespace,
            labels=labels,
            data={"traefik.yaml": static_config},
        )

        return self.configmap_gen.generate(configmap_spec)

    def _build_dynamic_config_map(self, namespace: str, spec: OculusSpec) -> Any:
        """Build dynamic configuration ConfigMap."""
        labels = self.get_base_labels()
        dynamic_config = self._generate_dynamic_config(namespace, spec)

        configmap_spec = ConfigMapSpec(
            name=f"oculus-{self.component_name}-dynamic-config",
            namespace=namespace,
            labels=labels,
            data={"dynamic-config.yaml": dynamic_config},
        )

        return self.configmap_gen.generate(configmap_spec)

    def _build_deployment(self, namespace: str, spec: OculusSpec) -> Any:
        """Build Gateway Deployment."""
        labels = self.get_base_labels()
        selector = self.get_selector_labels()

        container = self._create_container(spec)

        # Create volumes
        volumes = [
            VolumeSpec(
                name="static-config",
                config_map=ConfigMapVolumeSource(
                    name=f"oculus-{self.component_name}-static-config"
                ),
            ),
            VolumeSpec(
                name="dynamic-config",
                config_map=ConfigMapVolumeSource(
                    name=f"oculus-{self.component_name}-dynamic-config"
                ),
            ),
        ]

        # Add TLS cert volumes if mTLS enabled
        if spec.gateway.mtls and spec.gateway.mtls.enabled:
            if spec.gateway.mtls.ca_secret_name:
                volumes.append(
                    VolumeSpec(
                        name="tls-ca",
                        secret=SecretVolumeSource(
                            secret_name=spec.gateway.mtls.ca_secret_name
                        ),
                    )
                )
            if spec.gateway.mtls.server_cert_secret_name:
                volumes.append(
                    VolumeSpec(
                        name="tls-certs",
                        secret=SecretVolumeSource(
                            secret_name=spec.gateway.mtls.server_cert_secret_name
                        ),
                    )
                )

        pod_template = PodTemplateSpec(
            containers=[container],
            service_account_name=f"oculus-{self.component_name}",
            security_context=PodSecurityContext(run_as_non_root=True, run_as_user=65532),
            volumes=volumes,
            labels=labels,
            node_selector=self._get_node_selector(spec),
        )

        deployment_spec = DeploymentSpec(
            name=f"oculus-{self.component_name}",
            namespace=namespace,
            replicas=self.get_replicas(spec),
            selector=selector,
            template=pod_template,
            labels=labels,
        )

        return self.deployment_gen.generate(deployment_spec)

    def _build_service(self, namespace: str, spec: OculusSpec) -> Any:
        """Build main Gateway Service."""
        labels = self.get_base_labels()
        selector = self.get_selector_labels()

        service_type = (
            spec.gateway.service.type if spec.gateway.service else "LoadBalancer"
        )
        annotations = (
            spec.gateway.service.annotations
            if spec.gateway.service and spec.gateway.service.annotations
            else {}
        )

        service_spec = ServiceSpec(
            name=f"oculus-{self.component_name}",
            namespace=namespace,
            labels=labels,
            selector=selector,
            ports=[
                ServicePort(name="http", port=80, target_port=GATEWAY_PORTS.web),
                ServicePort(name="https", port=443, target_port=GATEWAY_PORTS.websecure),
            ],
            type=service_type,
            annotations=annotations,
        )

        return self.service_gen.generate(service_spec)

    def _build_metrics_service(self, namespace: str, spec: OculusSpec) -> Any:
        """Build metrics Service."""
        labels = self.get_base_labels()
        labels["metrics"] = "true"  # Label for ServiceMonitor
        selector = self.get_selector_labels()

        service_spec = ServiceSpec(
            name=f"oculus-{self.component_name}-metrics",
            namespace=namespace,
            labels=labels,
            selector=selector,
            ports=[
                ServicePort(name="metrics", port=GATEWAY_PORTS.metrics, target_port=GATEWAY_PORTS.metrics),
            ],
            type="ClusterIP",
        )

        return self.service_gen.generate(service_spec)

    def _create_container(self, spec: OculusSpec) -> ContainerSpec:
        """Create Traefik container spec."""
        # Get resources from spec or use defaults
        component_config = self._get_component_config(spec)
        if component_config and component_config.resources:
            resources = component_config.resources
        else:
            resources = ResourceConfig(
                requests=ResourceRequests(cpu="200m", memory="256Mi"),
                limits=ResourceLimits(cpu="1000m", memory="512Mi"),
            )

        # Build volume mounts
        volume_mounts = [
            VolumeMountSpec(
                name="static-config",
                mount_path="/etc/traefik",
                read_only=True,
            ),
            VolumeMountSpec(
                name="dynamic-config",
                mount_path="/etc/traefik/dynamic",
                read_only=True,
            ),
        ]

        # Add TLS cert mounts if mTLS enabled
        if spec.gateway.mtls and spec.gateway.mtls.enabled:
            if spec.gateway.mtls.ca_secret_name:
                volume_mounts.append(
                    VolumeMountSpec(
                        name="tls-ca",
                        mount_path="/etc/traefik/certs/ca",
                        read_only=True,
                    )
                )
            if spec.gateway.mtls.server_cert_secret_name:
                volume_mounts.append(
                    VolumeMountSpec(
                        name="tls-certs",
                        mount_path="/etc/traefik/certs",
                        read_only=True,
                    )
                )

        # Create probes
        probes = ProbeConfig(
            readiness=ProbeSpec(
                http_get=HTTPGetAction(path="/ping", port=GATEWAY_PORTS.web),
                initial_delay_seconds=5,
                period_seconds=10,
            ),
            liveness=ProbeSpec(
                http_get=HTTPGetAction(path="/ping", port=GATEWAY_PORTS.web),
                initial_delay_seconds=10,
                period_seconds=10,
            ),
        )

        return ContainerSpec(
            name="traefik",
            image=self.get_image(spec),
            args=["--configFile=/etc/traefik/traefik.yaml"],
            ports=[
                PortSpec(name="web", container_port=GATEWAY_PORTS.web),
                PortSpec(name="websecure", container_port=GATEWAY_PORTS.websecure),
                PortSpec(name="metrics", container_port=GATEWAY_PORTS.metrics),
            ],
            volume_mounts=volume_mounts,
            resources=resources,
            probes=probes,
            image_pull_policy="IfNotPresent",
        )

    def _generate_static_config(self, spec: OculusSpec) -> str:
        """Generate Traefik static configuration YAML."""
        template = TraefikStaticConfigTemplate()
        return template.render("", spec)  # namespace not used in static config

    def _generate_dynamic_config(self, namespace: str, spec: OculusSpec) -> str:
        """Generate Traefik dynamic configuration YAML."""
        template = TraefikDynamicConfigTemplate()
        return template.render(namespace, spec)

    def _build_ingress(
        self, namespace: str, spec: OculusSpec
    ) -> Optional[client.V1Ingress]:
        """
        Build Kubernetes Ingress resource for Gateway.

        Creates an Ingress resource to provide external access to the Gateway.
        Supports custom annotations, labels, TLS configuration, and path prefixes.

        Args:
            namespace: Kubernetes namespace
            spec: OculusSpec with platform configuration

        Returns:
            V1Ingress resource or None if host is not specified
        """
        # Validate configuration
        if not spec.gateway.ingress.host:
            logger.warning(
                f"Gateway ingress enabled for 'oculus-{self.component_name}' but no host specified. "
                "Skipping ingress creation. Please set 'gateway.ingress.host' in OculusPlatform spec."
            )
            return None

        # Determine the path for the ingress
        path = spec.gateway.ingress.path_prefix if spec.gateway.ingress.path_prefix else "/"

        # Build labels
        labels = {
            **self.get_base_labels(),
            "app.kubernetes.io/component": "gateway-ingress",
        }
        if spec.gateway.ingress.labels:
            labels.update(spec.gateway.ingress.labels)

        # Prepare annotations
        annotations = dict(spec.gateway.ingress.annotations) if spec.gateway.ingress.annotations else None

        # Build TLS configuration
        tls = None
        if spec.gateway.ingress.tls and spec.gateway.ingress.tls.enabled:
            if not spec.gateway.ingress.tls.secret_name:
                logger.warning(
                    f"Gateway ingress TLS enabled for 'oculus-{self.component_name}' but no secretName specified. "
                    "Ingress will be created without TLS configuration."
                )
            else:
                tls = [
                    IngressTLS(
                        hosts=[spec.gateway.ingress.host],
                        secret_name=spec.gateway.ingress.tls.secret_name,
                    )
                ]

        # Create IngressSpec
        ingress_spec = IngressSpec(
            name=f"oculus-{self.component_name}-ingress",
            namespace=namespace,
            labels=labels,
            annotations=annotations,
            ingress_class_name=spec.gateway.ingress.class_name,
            rules=[
                IngressRule(
                    host=spec.gateway.ingress.host,
                    paths=[
                        IngressPath(
                            path=path,
                            path_type=spec.gateway.ingress.path_type,
                            backend=IngressServiceBackend(
                                name=f"oculus-{self.component_name}",
                                port_number=80,
                            ),
                        ),
                    ],
                ),
            ],
            tls=tls,
        )

        # Generate V1Ingress using generator
        ingress = self.ingress_gen.generate(ingress_spec)

        logger.info(
            f"Built Ingress resource for 'oculus-{self.component_name}': "
            f"host={spec.gateway.ingress.host}, path={path}, "
            f"class={spec.gateway.ingress.class_name}, "
            f"tls={bool(tls)}"
        )

        return ingress
