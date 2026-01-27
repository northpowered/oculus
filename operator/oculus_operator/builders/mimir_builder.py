"""
Builder for Mimir component resources.
"""

import logging
from typing import List, Any, Dict, Optional
from oculus_operator.models import OculusSpec, ResourceConfig, ResourceRequests, ResourceLimits
from oculus_operator.builders.base import BaseComponentBuilder
from oculus_operator.generators import (
    ConfigMapGenerator,
    DeploymentGenerator,
    StatefulSetGenerator,
    ServiceGenerator,
    ServiceAccountGenerator,
    RoleGenerator,
    RoleBindingGenerator,
)
from oculus_operator.renderers.mimir_renderer import MimirRenderer
from oculus_operator.k8s_models.configmap import ConfigMapSpec
from oculus_operator.k8s_models.deployment import DeploymentSpec, PodTemplateSpec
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
    EnvVarSpec,
    EnvVarValueFrom,
    SecretKeyRef,
    PortSpec,
    VolumeMountSpec,
    VolumeSpec,
    ConfigMapVolumeSource,
    EmptyDirVolumeSource,
    SecurityContext,
    PodSecurityContext,
)
from oculus_operator.constants.ports import MIMIR_PORTS

logger = logging.getLogger(__name__)


class MimirBuilder(BaseComponentBuilder):
    """Builder for Mimir component resources."""

    def __init__(self):
        """Initialize Mimir builder."""
        super().__init__('mimir')
        self.configmap_gen = ConfigMapGenerator()
        self.deployment_gen = DeploymentGenerator()
        self.statefulset_gen = StatefulSetGenerator()
        self.service_gen = ServiceGenerator()
        self.sa_gen = ServiceAccountGenerator()
        self.role_gen = RoleGenerator()
        self.rb_gen = RoleBindingGenerator()
        self.renderer: Optional[MimirRenderer] = None

    # Role for Mimir - metrics backend
    ROLE = "metrics"

    def build_all(self, namespace: str, spec: OculusSpec, cluster_name: Optional[str] = None) -> List[Any]:
        """
        Build all Mimir resources.

        Args:
            namespace: Kubernetes namespace
            spec: OculusSpec with platform configuration
            cluster_name: Optional cluster name from OculusPlatform CRD metadata.name

        Returns:
            List of Kubernetes client API objects
        """
        if not self.is_enabled(spec):
            self.logger.info("Mimir is disabled, skipping resource generation")
            return []

        # Set cluster name for label generation
        if cluster_name:
            self.cluster_name = cluster_name

        # Initialize renderer once
        self.renderer = MimirRenderer(namespace, spec)

        resources = []

        # Build RBAC resources first
        resources.extend(self._build_rbac(namespace, spec))

        # Build microservices
        resources.extend(self._build_distributor(namespace, spec))
        resources.extend(self._build_ingester(namespace, spec))
        resources.extend(self._build_querier(namespace, spec))
        resources.extend(self._build_query_frontend(namespace, spec))
        resources.extend(self._build_query_scheduler(namespace, spec))
        resources.extend(self._build_store_gateway(namespace, spec))
        resources.extend(self._build_compactor(namespace, spec))

        self.logger.info(f"Built {len(resources)} Mimir resources for namespace {namespace}")
        return resources

    def _build_rbac(self, namespace: str, spec: OculusSpec) -> List[Any]:
        """Build RBAC resources (ServiceAccount, Role, RoleBinding)."""
        labels = self.get_base_labels()
        sa_name = self.component_name

        # ServiceAccount
        sa_spec = ServiceAccountSpec(
            name=sa_name,
            namespace=namespace,
            labels=labels,
        )
        service_account = self.sa_gen.generate(sa_spec)

        # Role
        role_spec = RoleSpec(
            name=sa_name,
            namespace=namespace,
            labels=labels,
            rules=[
                PolicyRule(
                    api_groups=[""],
                    resources=["configmaps", "secrets"],
                    verbs=["get", "list", "watch"],
                ),
            ],
        )
        role = self.role_gen.generate(role_spec)

        # RoleBinding
        role_binding_spec = RoleBindingSpec(
            name=sa_name,
            namespace=namespace,
            labels=labels,
            role_ref=RoleRef(
                api_group="rbac.authorization.k8s.io",
                kind="Role",
                name=sa_name,
            ),
            subjects=[
                Subject(
                    kind="ServiceAccount",
                    name=sa_name,
                    namespace=namespace,
                ),
            ],
        )
        role_binding = self.rb_gen.generate(role_binding_spec)

        return [service_account, role, role_binding]

    def _build_distributor(self, namespace: str, spec: OculusSpec) -> List[Any]:
        """Build distributor microservice resources."""
        microservice = "distributor"
        labels = self.get_base_labels(microservice)
        selector = self.get_selector_labels(microservice)

        # ConfigMap using Pydantic renderer
        config_yaml = self.renderer.render("distributor")
        configmap = self._build_configmap(
            namespace, f"{self.component_name}-{microservice}-config", labels, config_yaml
        )

        # Deployment
        deployment = self._build_deployment(
            namespace, f"{self.component_name}-{microservice}", labels, selector,
            microservice, spec, replicas=self.get_replicas(spec)
        )

        # Service
        service = self._build_service(
            namespace, f"{self.component_name}-{microservice}", labels, selector,
            ports=[
                {"name": "http", "port": 8080, "targetPort": 8080},
                {"name": "grpc", "port": 9095, "targetPort": 9095},
                {"name": "memberlist", "port": 7946, "targetPort": 7946},
            ]
        )

        return [configmap, deployment, service]

    def _build_ingester(self, namespace: str, spec: OculusSpec) -> List[Any]:
        """Build ingester microservice resources."""
        microservice = "ingester"
        labels = self.get_base_labels(microservice)
        selector = self.get_selector_labels(microservice)

        # ConfigMap using Pydantic renderer
        config_yaml = self.renderer.render("ingester")
        configmap = self._build_configmap(
            namespace, f"{self.component_name}-{microservice}-config", labels, config_yaml
        )

        # StatefulSet
        statefulset = self._build_statefulset(
            namespace, f"{self.component_name}-{microservice}", labels, selector,
            microservice, spec, replicas=self.get_replicas(spec)
        )

        # Service (regular ClusterIP for load balancing)
        service = self._build_service(
            namespace, f"{self.component_name}-{microservice}", labels, selector,
            ports=[
                {"name": "http", "port": 8080, "targetPort": 8080},
                {"name": "grpc", "port": 9095, "targetPort": 9095},
                {"name": "memberlist", "port": 7946, "targetPort": 7946},
            ]
        )
        
        # Headless Service (for StatefulSet pod-to-pod memberlist communication)
        headless_service = self._build_headless_service(
            namespace, f"{self.component_name}-{microservice}", labels, selector,
            ports=[
                {"name": "http", "port": 8080, "targetPort": 8080},
                {"name": "grpc", "port": 9095, "targetPort": 9095},
                {"name": "memberlist", "port": 7946, "targetPort": 7946},
            ]
        )

        return [configmap, statefulset, service, headless_service]

    def _build_querier(self, namespace: str, spec: OculusSpec) -> List[Any]:
        """Build querier microservice resources."""
        microservice = "querier"
        labels = self.get_base_labels(microservice)
        selector = self.get_selector_labels(microservice)

        # ConfigMap using Pydantic renderer
        config_yaml = self.renderer.render("querier")
        configmap = self._build_configmap(
            namespace, f"{self.component_name}-{microservice}-config", labels, config_yaml
        )

        # Deployment
        deployment = self._build_deployment(
            namespace, f"{self.component_name}-{microservice}", labels, selector,
            microservice, spec, replicas=self.get_replicas(spec)
        )

        # Service
        service = self._build_service(
            namespace, f"{self.component_name}-{microservice}", labels, selector,
            ports=[
                {"name": "http", "port": 8080, "targetPort": 8080},
                {"name": "grpc", "port": 9095, "targetPort": 9095},
                {"name": "memberlist", "port": 7946, "targetPort": 7946},
            ]
        )

        return [configmap, deployment, service]

    def _build_query_frontend(self, namespace: str, spec: OculusSpec) -> List[Any]:
        """Build query-frontend microservice resources."""
        microservice = "query-frontend"
        labels = self.get_base_labels(microservice)
        selector = self.get_selector_labels(microservice)

        # ConfigMap using Pydantic renderer
        config_yaml = self.renderer.render("query-frontend")
        configmap = self._build_configmap(
            namespace, f"{self.component_name}-{microservice}-config", labels, config_yaml
        )

        # Deployment
        deployment = self._build_deployment(
            namespace, f"{self.component_name}-{microservice}", labels, selector,
            microservice, spec, replicas=self.get_replicas(spec)
        )

        # Service
        service = self._build_service(
            namespace, f"{self.component_name}-{microservice}", labels, selector,
            ports=[
                {"name": "http", "port": 8080, "targetPort": 8080},
                {"name": "grpc", "port": 9095, "targetPort": 9095},
                {"name": "memberlist", "port": 7946, "targetPort": 7946},
            ]
        )

        return [configmap, deployment, service]

    def _build_query_scheduler(
        self, namespace: str, spec: OculusSpec
    ) -> List[Any]:
        """Build query-scheduler microservice resources.
        
        The query-scheduler is a mandatory component in Mimir 3.0+ that
        manages the query queue between query-frontend and queriers.
        """
        microservice = "query-scheduler"
        labels = self.get_base_labels(microservice)
        selector = self.get_selector_labels(microservice)

        # ConfigMap using Pydantic renderer
        config_yaml = self.renderer.render("query-scheduler")
        configmap = self._build_configmap(
            namespace,
            f"{self.component_name}-{microservice}-config",
            labels,
            config_yaml,
        )

        # Deployment (at least 2 replicas for HA)
        replicas = 2
        deployment = self._build_deployment(
            namespace,
            f"{self.component_name}-{microservice}",
            labels,
            selector,
            microservice,
            spec,
            replicas=replicas,
        )

        # Service (headless for direct pod-to-pod communication)
        service = self._build_service(
            namespace,
            f"{self.component_name}-{microservice}",
            labels,
            selector,
            ports=[
                {"name": "http", "port": 8080, "targetPort": 8080},
                {"name": "grpc", "port": 9095, "targetPort": 9095},
                {"name": "memberlist", "port": 7946, "targetPort": 7946},
            ],
        )

        return [configmap, deployment, service]

    def _build_store_gateway(self, namespace: str, spec: OculusSpec) -> List[Any]:
        """Build store-gateway microservice resources."""
        microservice = "store-gateway"
        labels = self.get_base_labels(microservice)
        selector = self.get_selector_labels(microservice)

        # ConfigMap using Pydantic renderer
        config_yaml = self.renderer.render("store-gateway")
        configmap = self._build_configmap(
            namespace, f"{self.component_name}-{microservice}-config", labels, config_yaml
        )

        # StatefulSet
        statefulset = self._build_statefulset(
            namespace, f"{self.component_name}-{microservice}", labels, selector,
            microservice, spec, replicas=self.get_replicas(spec)
        )

        # Service (regular ClusterIP for load balancing)
        service = self._build_service(
            namespace, f"{self.component_name}-{microservice}", labels, selector,
            ports=[
                {"name": "http", "port": 8080, "targetPort": 8080},
                {"name": "grpc", "port": 9095, "targetPort": 9095},
                {"name": "memberlist", "port": 7946, "targetPort": 7946},
            ]
        )
        
        # Headless Service (for StatefulSet pod-to-pod memberlist communication)
        headless_service = self._build_headless_service(
            namespace, f"{self.component_name}-{microservice}", labels, selector,
            ports=[
                {"name": "http", "port": 8080, "targetPort": 8080},
                {"name": "grpc", "port": 9095, "targetPort": 9095},
                {"name": "memberlist", "port": 7946, "targetPort": 7946},
            ]
        )

        return [configmap, statefulset, service, headless_service]

    def _build_compactor(self, namespace: str, spec: OculusSpec) -> List[Any]:
        """Build compactor microservice resources."""
        microservice = "compactor"
        labels = self.get_base_labels(microservice)
        selector = self.get_selector_labels(microservice)

        # ConfigMap using Pydantic renderer
        config_yaml = self.renderer.render("compactor")
        configmap = self._build_configmap(
            namespace, f"{self.component_name}-{microservice}-config", labels, config_yaml
        )

        # StatefulSet
        statefulset = self._build_statefulset(
            namespace, f"{self.component_name}-{microservice}", labels, selector,
            microservice, spec, replicas=self.get_replicas(spec)
        )

        # Service (regular ClusterIP for load balancing)
        service = self._build_service(
            namespace, f"{self.component_name}-{microservice}", labels, selector,
            ports=[
                {"name": "http", "port": 8080, "targetPort": 8080},
                {"name": "grpc", "port": 9095, "targetPort": 9095},
                {"name": "memberlist", "port": 7946, "targetPort": 7946},
            ]
        )
        
        # Headless Service (for StatefulSet pod-to-pod memberlist communication)
        headless_service = self._build_headless_service(
            namespace, f"{self.component_name}-{microservice}", labels, selector,
            ports=[
                {"name": "http", "port": 8080, "targetPort": 8080},
                {"name": "grpc", "port": 9095, "targetPort": 9095},
                {"name": "memberlist", "port": 7946, "targetPort": 7946},
            ]
        )

        return [configmap, statefulset, service, headless_service]

    def _build_configmap(
        self, namespace: str, name: str, labels: Dict[str, str], config_yaml: str
    ) -> Any:
        """Build a ConfigMap."""
        spec = ConfigMapSpec(
            name=name,
            namespace=namespace,
            labels=labels,
            data={"mimir.yaml": config_yaml},
        )
        return self.configmap_gen.generate(spec)

    def _create_consul_wait_init_container(self, namespace: str) -> ContainerSpec:
        """Create init container that waits for Consul cluster to be ready."""
        return ContainerSpec(
            name="wait-for-consul",
            image="curlimages/curl:latest",
            command=["sh", "-c"],
            args=[
                f"""
                echo "Waiting for Consul cluster to be ready..."
                until curl -sf http://consul.{namespace}.svc.cluster.local:8500/v1/status/leader | grep -v '""'; do
                  echo "Consul leader not ready yet, waiting..."
                  sleep 5
                done
                echo "Consul cluster is ready!"
                """
            ],
            image_pull_policy="IfNotPresent",
        )

    def _build_deployment(
        self, namespace: str, name: str, labels: Dict[str, str], selector: Dict[str, str],
        microservice: str, spec: OculusSpec, replicas: int
    ) -> Any:
        """Build a Deployment."""
        container = self._create_container(microservice, spec)
        init_containers = [self._create_consul_wait_init_container(namespace)]
        
        # Base volumes (all Deployments)
        volumes = [
            VolumeSpec(
                name="config",
                config_map=ConfigMapVolumeSource(name=f"{self.component_name}-{microservice}-config"),
            ),
            VolumeSpec(
                name="tmp",
                empty_dir=EmptyDirVolumeSource(),
            ),
        ]
        
        # Add component-specific data volumes
        if microservice == "querier":
            volumes.append(
                VolumeSpec(
                    name="data",
                    empty_dir=EmptyDirVolumeSource(size_limit="5Gi"),
                )
            )
        
        pod_template = PodTemplateSpec(
            init_containers=init_containers,
            containers=[container],
            service_account_name=self.component_name,
            security_context=PodSecurityContext(
                fs_group=10001,
                run_as_user=10001,
            ),
            volumes=volumes,
            labels=labels,
            annotations={
                "prometheus.io/scrape": "true",
                "prometheus.io/port": str(MIMIR_PORTS.http),
                "prometheus.io/path": "/metrics",
            },
            node_selector=self._get_node_selector(spec),
        )
        deployment_spec = DeploymentSpec(
            name=name,
            namespace=namespace,
            replicas=replicas,
            selector=selector,
            template=pod_template,
            labels=labels,
        )
        return self.deployment_gen.generate(deployment_spec)

    def _build_statefulset(
        self, namespace: str, name: str, labels: Dict[str, str], selector: Dict[str, str],
        microservice: str, spec: OculusSpec, replicas: int
    ) -> Any:
        """Build a StatefulSet."""
        container = self._create_container(microservice, spec)
        init_containers = [self._create_consul_wait_init_container(namespace)]
        
        # Base volumes (all StatefulSets)
        volumes = [
            VolumeSpec(
                name="config",
                config_map=ConfigMapVolumeSource(
                    name=f"{self.component_name}-{microservice}-config"
                ),
            ),
            VolumeSpec(
                name="tmp",
                empty_dir=EmptyDirVolumeSource(),
            ),
        ]
        
        # Add component-specific data volumes
        if microservice == "ingester":
            volumes.append(
                VolumeSpec(
                    name="data",
                    empty_dir=EmptyDirVolumeSource(size_limit="5Gi"),
                )
            )
        elif microservice == "compactor":
            volumes.append(
                VolumeSpec(
                    name="data",
                    empty_dir=EmptyDirVolumeSource(size_limit="10Gi"),
                )
            )
        elif microservice == "store-gateway":
            volumes.append(
                VolumeSpec(
                    name="data",
                    empty_dir=EmptyDirVolumeSource(size_limit="10Gi"),
                )
            )
        
        pod_template = PodTemplateSpec(
            init_containers=init_containers,
            containers=[container],
            service_account_name=self.component_name,
            security_context=PodSecurityContext(
                fs_group=10001,
                run_as_user=10001,
            ),
            volumes=volumes,
            labels=labels,
            annotations={
                "prometheus.io/scrape": "true",
                "prometheus.io/port": str(MIMIR_PORTS.http),
                "prometheus.io/path": "/metrics",
            },
            node_selector=self._get_node_selector(spec),
        )
        statefulset_spec = StatefulSetSpec(
            name=name,
            namespace=namespace,
            replicas=replicas,
            service_name=f"{name}-headless",
            selector=selector,
            template=pod_template,
            labels=labels,
        )
        return self.statefulset_gen.generate(statefulset_spec)

    def _build_service(
        self, namespace: str, name: str, labels: Dict[str, str], selector: Dict[str, str],
        ports: List[Dict[str, int]]
    ) -> Any:
        """Build a Service."""
        service_ports = [
            ServicePort(name=p["name"], port=p["port"], target_port=p["targetPort"])
            for p in ports
        ]
        service_spec = ServiceSpec(
            name=name,
            namespace=namespace,
            labels=labels,
            selector=selector,
            ports=service_ports,
            type="ClusterIP",
        )
        return self.service_gen.generate(service_spec)
    
    def _build_headless_service(
        self, namespace: str, name: str, labels: Dict[str, str], selector: Dict[str, str],
        ports: List[Dict[str, int]]
    ) -> Any:
        """Build a headless Service for StatefulSet pod-to-pod communication.
        
        Headless services (clusterIP: None) are required for StatefulSet pods to
        discover each other via DNS for memberlist gossip protocol.
        """
        service_ports = [
            ServicePort(name=p["name"], port=p["port"], target_port=p["targetPort"])
            for p in ports
        ]
        service_spec = ServiceSpec(
            name=f"{name}-headless",
            namespace=namespace,
            labels=labels,
            selector=selector,
            ports=service_ports,
            type="ClusterIP",
            cluster_ip="None",  # Makes it headless
        )
        return self.service_gen.generate(service_spec)

    def _create_container(self, microservice: str, spec: OculusSpec) -> ContainerSpec:
        """Create container specification for a microservice."""
        component_config = self._get_component_config(spec)
        resources = None
        if component_config and component_config.resources:
            resources = component_config.resources

        # Default resources if not specified
        if not resources:
            resources = ResourceConfig(
                requests=ResourceRequests(cpu="200m", memory="512Mi"),
                limits=ResourceLimits(cpu="1000m", memory="2Gi"),
            )

        # Environment variables for S3
        env_vars = self._create_s3_env_vars(spec)

        # Add bucket name env var
        bucket_name = self._get_component_bucket(spec, "mimir", "mimir-data")
        env_vars.append(EnvVarSpec(
            name="MIMIR_BUCKET_NAME",
            value=bucket_name,
        ))

        # Base volume mounts (all components)
        volume_mounts = [
            VolumeMountSpec(name="config", mount_path="/etc/mimir"),
            VolumeMountSpec(name="tmp", mount_path="/tmp"),
        ]
        
        # Add component-specific data mounts
        if microservice in ["ingester", "compactor", "store-gateway", "querier"]:
            volume_mounts.append(
                VolumeMountSpec(name="data", mount_path="/data")
            )

        return ContainerSpec(
            name=self.component_name,
            image=self.get_image(spec),
            args=[
                f"-target={microservice}",
                "-config.file=/etc/mimir/mimir.yaml",
                "-config.expand-env=true",
                "-server.http-listen-address=0.0.0.0",
                "-server.grpc-listen-address=0.0.0.0",
            ],
            env=env_vars,
            ports=[
                PortSpec(name="http", container_port=MIMIR_PORTS.http),
                PortSpec(name="grpc", container_port=MIMIR_PORTS.grpc),
                PortSpec(name="memberlist", container_port=MIMIR_PORTS.memberlist),
            ],
            volume_mounts=volume_mounts,
            resources=resources,
            image_pull_policy="IfNotPresent",
        )

    def _create_s3_env_vars(self, spec: OculusSpec) -> List[EnvVarSpec]:
        """Create S3 environment variables from secret."""
        env_vars = []
        secret_name = f"{self.component_name}-secret"

        if spec.storage.s3:
            if spec.storage.s3.access_key_id:
                env_vars.append(EnvVarSpec(
                    name="S3_ACCESS_KEY_ID",
                    value_from=EnvVarValueFrom(
                        secret_key_ref=SecretKeyRef(
                            name=secret_name,
                            key="S3_ACCESS_KEY_ID",
                        ),
                    ),
                ))
                # AWS SDK also expects AWS_ACCESS_KEY_ID
                env_vars.append(EnvVarSpec(
                    name="AWS_ACCESS_KEY_ID",
                    value_from=EnvVarValueFrom(
                        secret_key_ref=SecretKeyRef(
                            name=secret_name,
                            key="S3_ACCESS_KEY_ID",
                        ),
                    ),
                ))
            if spec.storage.s3.secret_access_key:
                env_vars.append(EnvVarSpec(
                    name="S3_SECRET_ACCESS_KEY",
                    value_from=EnvVarValueFrom(
                        secret_key_ref=SecretKeyRef(
                            name=secret_name,
                            key="S3_SECRET_ACCESS_KEY",
                        ),
                    ),
                ))
                # AWS SDK also expects AWS_SECRET_ACCESS_KEY
                env_vars.append(EnvVarSpec(
                    name="AWS_SECRET_ACCESS_KEY",
                    value_from=EnvVarValueFrom(
                        secret_key_ref=SecretKeyRef(
                            name=secret_name,
                            key="S3_SECRET_ACCESS_KEY",
                        ),
                    ),
                ))

        # Always add these as they may come from secret
        env_vars.extend([
            EnvVarSpec(
                name="S3_ENDPOINT",
                value_from=EnvVarValueFrom(
                    secret_key_ref=SecretKeyRef(
                        name=secret_name,
                        key="S3_ENDPOINT",
                        optional=True,
                    ),
                ),
            ),
            EnvVarSpec(
                name="S3_REGION",
                value_from=EnvVarValueFrom(
                    secret_key_ref=SecretKeyRef(
                        name=secret_name,
                        key="S3_REGION",
                        optional=True,
                    ),
                ),
            ),
            EnvVarSpec(
                name="S3_FORCE_PATH_STYLE",
                value_from=EnvVarValueFrom(
                    secret_key_ref=SecretKeyRef(
                        name=secret_name,
                        key="S3_FORCE_PATH_STYLE",
                        optional=True,
                    ),
                ),
            ),
        ])

        return env_vars

    def _get_component_bucket(self, spec: OculusSpec, component: str, default: str) -> str:
        """Get component-specific bucket name."""
        if spec.storage.s3 and spec.storage.s3.components:
            component_config = spec.storage.s3.components.get(component)
            if component_config and component_config.bucket:
                return component_config.bucket
        return default

