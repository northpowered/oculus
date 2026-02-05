"""
Builder for Grafana component resources.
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
from oculus_operator.generators import (
    ConfigMapGenerator,
    DeploymentGenerator,
    ServiceGenerator,
    ServiceAccountGenerator,
    RoleGenerator,
    RoleBindingGenerator,
    IngressGenerator,
)
from oculus_operator.renderers import GrafanaRenderer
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
    EnvVarSpec,
    PortSpec,
    VolumeMountSpec,
    VolumeSpec,
    ConfigMapVolumeSource,
    EmptyDirVolumeSource,
    SecurityContext,
    PodSecurityContext,
)
from oculus_operator.constants.ports import GRAFANA_PORTS
from oculus_operator.k8s_models.ingress import (
    IngressSpec,
    IngressRule,
    IngressPath,
    IngressServiceBackend,
    IngressTLS,
)

logger = logging.getLogger(__name__)


class GrafanaBuilder(BaseComponentBuilder):
    """Builder for Grafana component resources."""

    # Role for Grafana - visualization
    ROLE = "visualization"

    def __init__(self):
        """Initialize Grafana builder."""
        super().__init__("grafana")
        self.configmap_gen = ConfigMapGenerator()
        self.deployment_gen = DeploymentGenerator()
        self.service_gen = ServiceGenerator()
        self.sa_gen = ServiceAccountGenerator()
        self.role_gen = RoleGenerator()
        self.rb_gen = RoleBindingGenerator()
        self.ingress_gen = IngressGenerator()
        self.renderer: Optional[GrafanaRenderer] = None

    def build_all(self, namespace: str, spec: OculusSpec, cluster_name: Optional[str] = None) -> List[Any]:
        """Build all Grafana resources."""
        if not self.is_enabled(spec):
            self.logger.info("Grafana is disabled, skipping resource generation")
            return []

        # Set cluster name for label generation
        if cluster_name:
            self.cluster_name = cluster_name

        # Initialize renderer once
        self.renderer = GrafanaRenderer(namespace, spec)

        resources = []
        resources.extend(self._build_rbac(namespace, spec))
        resources.extend(self._build_configmaps(namespace, spec))
        resources.append(self._build_deployment(namespace, spec))
        resources.append(self._build_service(namespace, spec))

        # Ingress (if enabled)
        if spec.grafana.ingress and spec.grafana.ingress.enabled:
            ingress = self._build_ingress(namespace, spec)
            if ingress:
                resources.append(ingress)

        self.logger.info(
            f"Built {len(resources)} Grafana resources for namespace {namespace}"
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

    def _build_configmaps(self, namespace: str, spec: OculusSpec) -> List[Any]:
        """Build ConfigMaps for Grafana."""
        labels = self.get_base_labels()

        # Main Grafana config (INI format)
        grafana_ini = self.renderer.render("server")

        # Add subpath configuration if pathPrefix is set in ingress
        if spec.grafana.ingress and spec.grafana.ingress.path_prefix:
            # Determine protocol
            protocol = (
                "https"
                if (spec.grafana.ingress.tls and spec.grafana.ingress.tls.enabled)
                else "http"
            )

            # Build root_url
            root_url = f"{protocol}://{spec.grafana.ingress.host}{spec.grafana.ingress.path_prefix}"

            # Add server section for subpath (append to existing config)
            subpath_config = f"""
[server]
# Subpath configuration (auto-generated for ingress)
root_url = {root_url}
serve_from_sub_path = true
"""
            grafana_ini += subpath_config

            logger.info(
                f"Configured Grafana for subpath deployment: root_url={root_url}, "
                f"serve_from_sub_path=true"
            )

        # Datasources config (YAML format)
        datasources_yaml = self.renderer.render("datasources")

        configmap_main = self.configmap_gen.generate(
            ConfigMapSpec(
                name=f"{self.component_name}-config",
                namespace=namespace,
                labels=labels,
                data={"grafana.ini": grafana_ini},
            )
        )

        configmap_datasources = self.configmap_gen.generate(
            ConfigMapSpec(
                name=f"{self.component_name}-datasources",
                namespace=namespace,
                labels=labels,
                data={"datasources.yaml": datasources_yaml},
            )
        )

        return [configmap_main, configmap_datasources]

    def _build_deployment(self, namespace: str, spec: OculusSpec) -> Any:
        """Build Grafana Deployment."""
        labels = self.get_base_labels()
        selector = self.get_selector_labels()

        component_config = self._get_component_config(spec)
        resources = (
            component_config.resources
            if component_config and component_config.resources
            else ResourceConfig(
                requests=ResourceRequests(cpu="100m", memory="128Mi"),
                limits=ResourceLimits(cpu="500m", memory="512Mi"),
            )
        )

        # Build volume mounts for Grafana container
        volume_mounts = [
            VolumeMountSpec(name="config", mount_path="/etc/grafana"),
            VolumeMountSpec(
                name="datasources",
                mount_path="/etc/grafana/provisioning/datasources",
            ),
            VolumeMountSpec(name="storage", mount_path="/var/lib/grafana"),
        ]

        # Build volumes
        volumes = [
            VolumeSpec(
                name="config",
                config_map=ConfigMapVolumeSource(
                    name=f"{self.component_name}-config"
                ),
            ),
            VolumeSpec(
                name="datasources",
                config_map=ConfigMapVolumeSource(
                    name=f"{self.component_name}-datasources"
                ),
            ),
            VolumeSpec(name="storage", empty_dir=EmptyDirVolumeSource()),
        ]

        # Build environment variables
        env_vars: List[EnvVarSpec] = []

        # Build init containers list
        init_containers: List[ContainerSpec] = []

        # Add plugins support - each plugin gets its own volume and initContainer
        if spec.grafana.plugins:
            plugin_names: List[str] = []

            for plugin in spec.grafana.plugins:
                plugin_name = plugin.name
                volume_name = f"plugin-{plugin_name}"
                plugin_path = plugin.plugin_path or "/plugins"
                plugin_mount_path = f"/var/lib/grafana/plugins/{plugin_name}"

                # Add volume for this plugin (EmptyDir)
                volumes.append(
                    VolumeSpec(name=volume_name, empty_dir=EmptyDirVolumeSource())
                )

                # Add volume mount for Grafana container
                volume_mounts.append(
                    VolumeMountSpec(name=volume_name, mount_path=plugin_mount_path)
                )

                # Create initContainer for this plugin
                init_containers.append(
                    ContainerSpec(
                        name=f"install-plugin-{plugin_name}",
                        image=plugin.image,
                        command=[
                            "cp", "-r",
                            f"{plugin_path}/.",
                            plugin_mount_path,
                        ],
                        volume_mounts=[
                            VolumeMountSpec(
                                name=volume_name, mount_path=plugin_mount_path
                            )
                        ],
                        image_pull_policy="IfNotPresent",
                    )
                )

                plugin_names.append(plugin_name)
                self.logger.info(
                    f"Grafana plugin '{plugin_name}' configured with image: "
                    f"{plugin.image}"
                )

            # Add environment variable to allow unsigned plugins
            if plugin_names:
                env_vars.append(
                    EnvVarSpec(
                        name="GF_PLUGINS_ALLOW_LOADING_UNSIGNED_PLUGINS",
                        value=",".join(plugin_names),
                    )
                )

        container = ContainerSpec(
            name=self.component_name,
            image=self.get_image(spec),
            env=env_vars if env_vars else None,
            ports=[PortSpec(name="http", container_port=GRAFANA_PORTS.http)],
            volume_mounts=volume_mounts,
            resources=resources,
            image_pull_policy="IfNotPresent",
        )

        pod_template = PodTemplateSpec(
            containers=[container],
            init_containers=init_containers if init_containers else None,
            service_account_name=self.component_name,
            security_context=PodSecurityContext(fs_group=472, run_as_user=472),
            volumes=volumes,
            labels=labels,
            annotations={
                "prometheus.io/scrape": "true",
                "prometheus.io/port": str(GRAFANA_PORTS.http),
                "prometheus.io/path": "/metrics",
            },
            node_selector=self._get_node_selector(spec),
        )

        deployment_spec = DeploymentSpec(
            name=self.component_name,
            namespace=namespace,
            replicas=self.get_replicas(spec),
            selector=selector,
            template=pod_template,
            labels=labels,
        )

        return self.deployment_gen.generate(deployment_spec)

    def _build_service(self, namespace: str, spec: OculusSpec) -> Any:
        """Build Grafana Service."""
        labels = self.get_base_labels()
        selector = self.get_selector_labels()

        service_spec = ServiceSpec(
            name=self.component_name,
            namespace=namespace,
            labels=labels,
            selector=selector,
            ports=[ServicePort(name="http", port=GRAFANA_PORTS.http, target_port=GRAFANA_PORTS.http)],
            type="ClusterIP",
        )

        return self.service_gen.generate(service_spec)

    def _build_ingress(
        self, namespace: str, spec: OculusSpec
    ) -> Optional[client.V1Ingress]:
        """
        Build Kubernetes Ingress resource for Grafana.

        Handles both root path and subpath deployments. For subpath deployments:
        - Adds appropriate path rewriting annotations (NGINX-specific)
        - Uses regex pattern for proper path matching

        Args:
            namespace: Kubernetes namespace
            spec: OculusSpec with platform configuration

        Returns:
            V1Ingress resource or None if host is not specified
        """
        # Validate configuration
        if not spec.grafana.ingress.host:
            logger.warning(
                f"Grafana ingress enabled for '{self.component_name}' but no host specified. "
                "Skipping ingress creation. Please set 'grafana.ingress.host' in OculusPlatform spec."
            )
            return None

        # Determine path based on pathPrefix
        path = spec.grafana.ingress.path_prefix if spec.grafana.ingress.path_prefix else "/"

        # For NGINX with subpath, use regex pattern for proper path matching
        path_type = spec.grafana.ingress.path_type
        if spec.grafana.ingress.path_prefix and spec.grafana.ingress.class_name == "nginx":
            path = f"{spec.grafana.ingress.path_prefix}(/|$)(.*)"
            path_type = "ImplementationSpecific"
            logger.debug(f"Using NGINX regex path pattern: {path}")

        # Prepare annotations
        annotations = dict(spec.grafana.ingress.annotations) if spec.grafana.ingress.annotations else {}

        # Add default path rewrite annotations for NGINX subpath deployment
        if spec.grafana.ingress.path_prefix and spec.grafana.ingress.class_name == "nginx":
            if "nginx.ingress.kubernetes.io/rewrite-target" not in annotations:
                annotations["nginx.ingress.kubernetes.io/rewrite-target"] = "/$2"
            if "nginx.ingress.kubernetes.io/configuration-snippet" not in annotations:
                annotations["nginx.ingress.kubernetes.io/configuration-snippet"] = (
                    f"rewrite ^({spec.grafana.ingress.path_prefix})$ $1/ redirect;"
                )
            logger.info(
                f"Added NGINX path rewriting annotations for subpath: {spec.grafana.ingress.path_prefix}"
            )

        # Build labels
        labels = {
            **self.get_base_labels(),
            "app.kubernetes.io/component": "grafana-ingress",
        }
        if spec.grafana.ingress.labels:
            labels.update(spec.grafana.ingress.labels)

        # Build TLS configuration
        tls = None
        if spec.grafana.ingress.tls and spec.grafana.ingress.tls.enabled:
            if not spec.grafana.ingress.tls.secret_name:
                logger.warning(
                    f"Grafana ingress TLS enabled for '{self.component_name}' but no secretName specified. "
                    "Ingress will be created without TLS configuration."
                )
            else:
                tls = [
                    IngressTLS(
                        hosts=[spec.grafana.ingress.host],
                        secret_name=spec.grafana.ingress.tls.secret_name,
                    )
                ]

        # Create IngressSpec
        ingress_spec = IngressSpec(
            name=f"{self.component_name}-ingress",
            namespace=namespace,
            labels=labels,
            annotations=annotations if annotations else None,
            ingress_class_name=spec.grafana.ingress.class_name,
            rules=[
                IngressRule(
                    host=spec.grafana.ingress.host,
                    paths=[
                        IngressPath(
                            path=path,
                            path_type=path_type,
                            backend=IngressServiceBackend(
                                name=self.component_name,
                                port_number=GRAFANA_PORTS.http,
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
            f"Built Ingress resource for '{self.component_name}': "
            f"host={spec.grafana.ingress.host}, path={path}, "
            f"class={spec.grafana.ingress.class_name}, "
            f"subpath={bool(spec.grafana.ingress.path_prefix)}, "
            f"tls={bool(tls)}"
        )

        return ingress
