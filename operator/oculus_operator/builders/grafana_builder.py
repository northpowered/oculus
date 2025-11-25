"""
Builder for Grafana component resources.
"""

import logging
from typing import List, Any, Dict, Optional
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
    PortSpec,
    VolumeMountSpec,
    VolumeSpec,
    ConfigMapVolumeSource,
    EmptyDirVolumeSource,
    SecurityContext,
)

logger = logging.getLogger(__name__)


class GrafanaBuilder(BaseComponentBuilder):
    """Builder for Grafana component resources."""

    def __init__(self):
        """Initialize Grafana builder."""
        super().__init__("grafana")
        self.configmap_gen = ConfigMapGenerator()
        self.deployment_gen = DeploymentGenerator()
        self.service_gen = ServiceGenerator()
        self.sa_gen = ServiceAccountGenerator()
        self.role_gen = RoleGenerator()
        self.rb_gen = RoleBindingGenerator()
        self.renderer: Optional[GrafanaRenderer] = None

    def build_all(self, namespace: str, spec: OculusSpec) -> List[Any]:
        """Build all Grafana resources."""
        if not self.is_enabled(spec):
            self.logger.info("Grafana is disabled, skipping resource generation")
            return []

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

        container = ContainerSpec(
            name=self.component_name,
            image=self.get_image(spec),
            env=[],
            ports=[PortSpec(name="http", container_port=3000)],
            volume_mounts=[
                VolumeMountSpec(name="config", mount_path="/etc/grafana"),
                VolumeMountSpec(
                    name="datasources",
                    mount_path="/etc/grafana/provisioning/datasources",
                ),
                VolumeMountSpec(name="storage", mount_path="/var/lib/grafana"),
            ],
            resources=resources,
            image_pull_policy="IfNotPresent",
        )

        pod_template = PodTemplateSpec(
            containers=[container],
            service_account=self.component_name,
            security_context=SecurityContext(fs_group=472, run_as_user=472),
            volumes=[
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
            ],
            labels=labels,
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
            ports=[ServicePort(name="http", port=3000, target_port=3000)],
            type="ClusterIP",
        )

        return self.service_gen.generate(service_spec)

    def _build_ingress(self, namespace: str, spec: OculusSpec) -> Optional[Dict]:
        """
        Build Kubernetes Ingress resource for Grafana.

        Handles both root path and subpath deployments. For subpath deployments:
        - Adds appropriate path rewriting annotations (NGINX-specific)
        - Uses regex pattern for proper path matching

        Args:
            namespace: Kubernetes namespace
            spec: OculusSpec with platform configuration

        Returns:
            Ingress resource dictionary or None if host is not specified
        """
        # Validate configuration
        if not spec.grafana.ingress.host:
            logger.warning(
                f"Grafana ingress enabled for '{self.component_name}' but no host specified. "
                "Skipping ingress creation. Please set 'grafana.ingress.host' in OculusPlatform spec."
            )
            return None

        # Determine path based on pathPrefix
        path = (
            spec.grafana.ingress.path_prefix
            if spec.grafana.ingress.path_prefix
            else "/"
        )

        # For NGINX with subpath, use regex pattern for proper path matching
        # Pattern: /grafana(/|$)(.*)
        # Matches: /grafana/ -> $2="", /grafana/dashboard -> $2="dashboard"
        if (
            spec.grafana.ingress.path_prefix
            and spec.grafana.ingress.class_name == "nginx"
        ):
            path = f"{spec.grafana.ingress.path_prefix}(/|$)(.*)"
            logger.debug(f"Using NGINX regex path pattern: {path}")

        # Build base ingress
        ingress = {
            "apiVersion": "networking.k8s.io/v1",
            "kind": "Ingress",
            "metadata": {
                "name": f"{self.component_name}-ingress",
                "namespace": namespace,
                "labels": {
                    **self.get_base_labels(),
                    "app.kubernetes.io/component": "grafana-ingress",
                    **spec.grafana.ingress.labels,
                },
            },
            "spec": {
                "ingressClassName": spec.grafana.ingress.class_name,
                "rules": [
                    {
                        "host": spec.grafana.ingress.host,
                        "http": {
                            "paths": [
                                {
                                    "path": path,
                                    "pathType": spec.grafana.ingress.path_type,
                                    "backend": {
                                        "service": {
                                            "name": self.component_name,
                                            "port": {"number": 3000},
                                        }
                                    },
                                }
                            ]
                        },
                    }
                ],
            },
        }

        # Prepare annotations
        annotations = dict(spec.grafana.ingress.annotations)

        # Add default path rewrite annotations for NGINX subpath deployment
        if (
            spec.grafana.ingress.path_prefix
            and spec.grafana.ingress.class_name == "nginx"
        ):
            # Only add if not already specified by user
            if "nginx.ingress.kubernetes.io/rewrite-target" not in annotations:
                annotations["nginx.ingress.kubernetes.io/rewrite-target"] = "/$2"

            if "nginx.ingress.kubernetes.io/configuration-snippet" not in annotations:
                # Redirect /grafana to /grafana/ for proper handling
                annotations["nginx.ingress.kubernetes.io/configuration-snippet"] = (
                    f"rewrite ^({spec.grafana.ingress.path_prefix})$ $1/ redirect;"
                )

            logger.info(
                f"Added NGINX path rewriting annotations for subpath: {spec.grafana.ingress.path_prefix}"
            )

        # Add annotations if any
        if annotations:
            ingress["metadata"]["annotations"] = annotations

        # Add TLS configuration if enabled
        if spec.grafana.ingress.tls and spec.grafana.ingress.tls.enabled:
            if not spec.grafana.ingress.tls.secret_name:
                logger.warning(
                    f"Grafana ingress TLS enabled for '{self.component_name}' but no secretName specified. "
                    "Ingress will be created without TLS configuration. "
                    "Please set 'grafana.ingress.tls.secretName' in OculusPlatform spec."
                )
            else:
                ingress["spec"]["tls"] = [
                    {
                        "hosts": [spec.grafana.ingress.host],
                        "secretName": spec.grafana.ingress.tls.secret_name,
                    }
                ]

        logger.info(
            f"Built Ingress resource for '{self.component_name}': "
            f"host={spec.grafana.ingress.host}, path={path}, "
            f"class={spec.grafana.ingress.class_name}, "
            f"subpath={bool(spec.grafana.ingress.path_prefix)}, "
            f"tls={bool(spec.grafana.ingress.tls and spec.grafana.ingress.tls.enabled)}"
        )

        return ingress
