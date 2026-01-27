"""Builder for self-monitoring Alloy resources."""

import logging
from typing import List, Any, Dict, Optional

from oculus_operator.models import (
    OculusSpec,
    ResourceConfig,
    ResourceRequests,
    ResourceLimits,
)
from oculus_operator.builders.base import BaseComponentBuilder
from oculus_operator.renderers.alloy_renderer import AlloyRenderer
from oculus_operator.generators import (
    ConfigMapGenerator,
    DeploymentGenerator,
    ServiceGenerator,
    ServiceAccountGenerator,
    RoleGenerator,
    RoleBindingGenerator,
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
    EnvVarSpec,
    EnvVarValueFrom,
    FieldRef,
    PortSpec,
    VolumeMountSpec,
    VolumeSpec,
    ConfigMapVolumeSource,
    EmptyDirVolumeSource,
    SecurityContext,
    PodSecurityContext,
    ProbeSpec,
    HTTPGetAction,
)
from oculus_operator.constants.ports import ALLOY_PORTS


logger = logging.getLogger(__name__)


class AlloyBuilder(BaseComponentBuilder):
    """Builder for self-monitoring Alloy component resources.
    
    Generates Kubernetes resources for the Grafana Alloy agent that
    collects metrics and logs from Oculus components.
    
    Resources generated:
    - ServiceAccount: For RBAC
    - Role: Namespace-scoped permissions
    - RoleBinding: Links ServiceAccount to Role
    - ConfigMap: Alloy River configuration
    - Deployment: Alloy pods
    - Service: Metrics exposure
    """

    COMPONENT_NAME = "self-monitoring"
    
    # Role for Alloy - self-monitoring agent
    ROLE = "agent"
    
    # Default image
    IMAGE = "grafana/alloy"
    DEFAULT_VERSION = "1.4.0"

    # Default resources
    DEFAULT_RESOURCES = ResourceConfig(
        requests=ResourceRequests(cpu="100m", memory="256Mi"),
        limits=ResourceLimits(cpu="500m", memory="512Mi"),
    )

    def __init__(self):
        """Initialize Alloy builder."""
        super().__init__(self.COMPONENT_NAME)
        self.renderer: Optional[AlloyRenderer] = None
        # Initialize generators
        self.configmap_gen = ConfigMapGenerator()
        self.deployment_gen = DeploymentGenerator()
        self.service_gen = ServiceGenerator()
        self.sa_gen = ServiceAccountGenerator()
        self.role_gen = RoleGenerator()
        self.rb_gen = RoleBindingGenerator()

    def build_all(self, namespace: str, spec: OculusSpec, cluster_name: Optional[str] = None) -> List[Any]:
        """Build all Alloy resources.
        
        Args:
            namespace: Kubernetes namespace
            spec: OculusPlatform specification
            cluster_name: Optional cluster name from OculusPlatform CRD metadata.name
            
        Returns:
            List of Kubernetes client API objects
        """
        # Check if self-monitoring is enabled
        if not self._is_enabled(spec):
            logger.info("Self-monitoring is disabled, skipping Alloy resources")
            return []

        # Check if gateway is enabled (required for self-monitoring)
        if not spec.gateway or not spec.gateway.enabled:
            logger.warning(
                "Gateway is disabled, self-monitoring requires gateway - skipping"
            )
            return []

        # Set cluster name for label generation
        if cluster_name:
            self.cluster_name = cluster_name

        # Initialize renderer with spec and cluster_name
        self.renderer = AlloyRenderer(namespace, spec, cluster_name=cluster_name)

        resources = []

        # Build resources in order using generators
        resources.extend(self._build_rbac(namespace, spec))
        resources.append(self._build_configmap(namespace, spec))
        resources.append(self._build_deployment(namespace, spec))
        resources.append(self._build_service(namespace, spec))

        logger.info(f"Built {len(resources)} self-monitoring resources")
        return resources

    def _is_enabled(self, spec: OculusSpec) -> bool:
        """Check if self-monitoring is enabled.
        
        Args:
            spec: OculusPlatform specification
            
        Returns:
            True if self-monitoring should be deployed
        """
        if spec.self_monitoring is None:
            return True  # Default to enabled
        return spec.self_monitoring.enabled

    def _get_version(self, spec: OculusSpec) -> str:
        """Get Alloy version from spec.
        
        Args:
            spec: OculusPlatform specification
            
        Returns:
            Version string
        """
        if spec.self_monitoring and spec.self_monitoring.version:
            return spec.self_monitoring.version
        return self.DEFAULT_VERSION

    def _get_replicas(self, spec: OculusSpec) -> int:
        """Get replica count from spec.
        
        Args:
            spec: OculusPlatform specification
            
        Returns:
            Number of replicas
        """
        if spec.self_monitoring and spec.self_monitoring.replicas:
            return spec.self_monitoring.replicas
        return 1

    def _get_resources(self, spec: OculusSpec) -> ResourceConfig:
        """Get resource configuration from spec.
        
        Args:
            spec: OculusPlatform specification
            
        Returns:
            Resource configuration
        """
        if spec.self_monitoring and spec.self_monitoring.resources:
            return spec.self_monitoring.resources
        return self.DEFAULT_RESOURCES

    def _get_labels(self) -> Dict[str, str]:
        """Get standard labels for all resources.
        
        Includes both Kubernetes standard labels and Oculus-specific labels
        for auto-discovery by the self-monitoring agent.
        
        Returns:
            Label dictionary
        """
        labels = {
            "app.kubernetes.io/name": "self-monitoring",
            "app.kubernetes.io/component": "alloy",
            "app.kubernetes.io/part-of": "oculus",
            "app.kubernetes.io/managed-by": "oculus-operator",
        }
        # Add Oculus-specific labels for auto-discovery
        labels.update(self.get_oculus_labels())
        return labels

    def _get_selector_labels(self) -> Dict[str, str]:
        """Get selector labels for deployment and service.
        
        Uses minimal labels to ensure stable selection across updates.
        
        Returns:
            Selector label dictionary
        """
        return {
            "app.kubernetes.io/name": "self-monitoring",
            "app.kubernetes.io/component": "alloy",
        }

    def _build_rbac(self, namespace: str, spec: OculusSpec) -> List[Any]:
        """Build RBAC resources using generators.
        
        Args:
            namespace: Kubernetes namespace
            spec: OculusPlatform specification
            
        Returns:
            List of Kubernetes client API objects
        """
        resources = []
        labels = self._get_labels()

        # ServiceAccount
        sa_spec = ServiceAccountSpec(
            name="oculus-self-monitoring",
            namespace=namespace,
            labels=labels,
        )
        resources.append(self.sa_gen.generate(sa_spec))

        # Role (namespace-scoped, not ClusterRole)
        role_spec = RoleSpec(
            name="oculus-self-monitoring",
            namespace=namespace,
            labels=labels,
            rules=[
                # Core resources: pods and pod logs
                PolicyRule(
                    api_groups=[""],
                    resources=["pods", "pods/log"],
                    verbs=["get", "list", "watch"],
                ),
                # Service discovery
                PolicyRule(
                    api_groups=[""],
                    resources=["services", "endpoints"],
                    verbs=["get", "list", "watch"],
                ),
                # ConfigMap access for dynamic configuration
                PolicyRule(
                    api_groups=[""],
                    resources=["configmaps"],
                    verbs=["get", "list", "watch"],
                ),
                # Node-level metrics and discovery
                # Note: In namespace-scoped Roles, can list nodes but limited proxy access
                PolicyRule(
                    api_groups=[""],
                    resources=["nodes", "nodes/proxy"],
                    verbs=["get", "list", "watch"],
                ),
                # Ingress discovery for monitoring
                PolicyRule(
                    api_groups=["networking.k8s.io"],
                    resources=["ingresses"],
                    verbs=["get", "list", "watch"],
                ),
                # NOTE: Non-resource URLs (like /metrics) cannot be used in namespace-scoped Roles
                # They can only be used in ClusterRoles. Since we prioritize namespace-scoped
                # security, we omit the /metrics non-resource URL rule.
                # API server metrics can still be collected via other means if needed.
            ],
        )
        resources.append(self.role_gen.generate(role_spec))

        # RoleBinding
        rb_spec = RoleBindingSpec(
            name="oculus-self-monitoring",
            namespace=namespace,
            labels=labels,
            role_ref=RoleRef(
                api_group="rbac.authorization.k8s.io",
                kind="Role",
                name="oculus-self-monitoring",
            ),
            subjects=[
                Subject(
                    kind="ServiceAccount",
                    name="oculus-self-monitoring",
                    namespace=namespace,
                ),
            ],
        )
        resources.append(self.rb_gen.generate(rb_spec))

        return resources

    def _build_configmap(self, namespace: str, spec: OculusSpec) -> Any:
        """Build ConfigMap with Alloy configuration using generator.
        
        Args:
            namespace: Kubernetes namespace
            spec: OculusPlatform specification
            
        Returns:
            Kubernetes V1ConfigMap object
        """
        labels = self._get_labels()
        
        # Generate River configuration
        config = self.renderer.render("config")

        cm_spec = ConfigMapSpec(
            name="oculus-self-monitoring-config",
            namespace=namespace,
            labels=labels,
            data={"config.river": config},
        )
        return self.configmap_gen.generate(cm_spec)

    def _build_deployment(self, namespace: str, spec: OculusSpec) -> Any:
        """Build Deployment for Alloy using generator.
        
        Args:
            namespace: Kubernetes namespace
            spec: OculusPlatform specification
            
        Returns:
            Kubernetes V1Deployment object
        """
        labels = self._get_labels()
        selector_labels = self._get_selector_labels()
        version = self._get_version(spec)
        replicas = self._get_replicas(spec)
        resources = self._get_resources(spec)

        # Build container spec
        container = ContainerSpec(
            name="alloy",
            image=f"{self.IMAGE}:v{version}",
            args=[
                "run",
                f"--server.http.listen-addr=0.0.0.0:{ALLOY_PORTS.http}",
                "--storage.path=/tmp/alloy",
                "/etc/alloy/config.river",
            ],
            env=[
                EnvVarSpec(
                    name="NAMESPACE",
                    value_from=EnvVarValueFrom(
                        field_ref=FieldRef(field_path="metadata.namespace"),
                    ),
                ),
            ],
            ports=[
                PortSpec(name="http", container_port=ALLOY_PORTS.http),
            ],
            volume_mounts=[
                VolumeMountSpec(
                    name="config",
                    mount_path="/etc/alloy",
                    read_only=True,
                ),
                VolumeMountSpec(
                    name="data",
                    mount_path="/tmp/alloy",
                ),
            ],
            resources=resources,
            liveness_probe=ProbeSpec(
                http_get=HTTPGetAction(path="/-/healthy", port="http"),
                initial_delay_seconds=30,
                period_seconds=30,
                timeout_seconds=5,
                failure_threshold=3,
            ),
            readiness_probe=ProbeSpec(
                http_get=HTTPGetAction(path="/-/ready", port="http"),
                initial_delay_seconds=10,
                period_seconds=10,
                timeout_seconds=5,
                failure_threshold=3,
            ),
            security_context=SecurityContext(
                allow_privilege_escalation=False,
                read_only_root_filesystem=True,
                run_as_non_root=True,
                run_as_user=65534,
            ),
            image_pull_policy="IfNotPresent",
        )

        # Build pod template
        pod_template = PodTemplateSpec(
            labels={
                **labels,
            },
            annotations={
                "prometheus.io/scrape": "true",
                "prometheus.io/port": str(ALLOY_PORTS.http),
                "prometheus.io/path": "/metrics",
            },
            service_account_name="oculus-self-monitoring",
            security_context=PodSecurityContext(
                run_as_non_root=True,
                run_as_user=65534,
                fs_group=65534,
            ),
            containers=[container],
            volumes=[
                VolumeSpec(
                    name="config",
                    config_map=ConfigMapVolumeSource(
                        name="oculus-self-monitoring-config",
                    ),
                ),
                VolumeSpec(
                    name="data",
                    empty_dir=EmptyDirVolumeSource(),
                ),
            ],
            node_selector=self._get_node_selector(spec),
        )

        # Build deployment spec
        deployment_spec = DeploymentSpec(
            name="oculus-self-monitoring",
            namespace=namespace,
            labels=labels,
            replicas=replicas,
            selector=selector_labels,
            template=pod_template,
        )

        return self.deployment_gen.generate(deployment_spec)

    def _build_service(self, namespace: str, spec: OculusSpec) -> Any:
        """Build Service for Alloy metrics using generator.
        
        Args:
            namespace: Kubernetes namespace
            spec: OculusPlatform specification
            
        Returns:
            Kubernetes V1Service object
        """
        labels = self._get_labels()
        selector_labels = self._get_selector_labels()

        service_spec = ServiceSpec(
            name="oculus-self-monitoring",
            namespace=namespace,
            labels=labels,
            annotations={
                "prometheus.io/scrape": "true",
                "prometheus.io/port": str(ALLOY_PORTS.http),
            },
            selector=selector_labels,
            ports=[
                ServicePort(
                    name="http",
                    port=ALLOY_PORTS.http,
                    target_port="http",
                    protocol="TCP",
                ),
            ],
            type="ClusterIP",
        )

        return self.service_gen.generate(service_spec)
