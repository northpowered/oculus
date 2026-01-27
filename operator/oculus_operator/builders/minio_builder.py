"""
Builder for MinIO component resources.
"""

import logging
from typing import List, Any, Optional
from oculus_operator.models import OculusSpec, ResourceConfig, ResourceRequests, ResourceLimits
from oculus_operator.builders.base import BaseComponentBuilder
from oculus_operator.generators import (
    ConfigMapGenerator,
    StatefulSetGenerator,
    ServiceGenerator,
    ServiceAccountGenerator,
    RoleGenerator,
    RoleBindingGenerator,
    JobGenerator,
)
from oculus_operator.k8s_models.configmap import ConfigMapSpec
from oculus_operator.k8s_models.statefulset import StatefulSetSpec
from oculus_operator.k8s_models.service import ServiceSpec, ServicePort
from oculus_operator.k8s_models.job import JobSpec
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
    EmptyDirVolumeSource,
    SecurityContext,
    PodSecurityContext,
)
from oculus_operator.constants.ports import MINIO_PORTS
from oculus_operator.k8s_models.statefulset import (
    VolumeClaimTemplate,
    StorageResourceRequirements,
)

logger = logging.getLogger(__name__)


class MinIOBuilder(BaseComponentBuilder):
    """Builder for MinIO component resources."""

    # Role for MinIO - object storage
    ROLE = "storage"

    def __init__(self):
        """Initialize MinIO builder."""
        super().__init__('minio')
        self.configmap_gen = ConfigMapGenerator()
        self.statefulset_gen = StatefulSetGenerator()
        self.service_gen = ServiceGenerator()
        self.job_gen = JobGenerator()
        self.sa_gen = ServiceAccountGenerator()
        self.role_gen = RoleGenerator()
        self.rb_gen = RoleBindingGenerator()

    def build_all(self, namespace: str, spec: OculusSpec, cluster_name: Optional[str] = None) -> List[Any]:
        """Build all MinIO resources."""
        if not spec.minio or not spec.minio.enabled:
            self.logger.info("MinIO is disabled, skipping resource generation")
            return []

        # Set cluster name for label generation
        if cluster_name:
            self.cluster_name = cluster_name

        resources = []
        resources.extend(self._build_rbac(namespace, spec))
        resources.append(self._build_configmap(namespace, spec))
        resources.append(self._build_statefulset(namespace, spec))
        resources.append(self._build_service(namespace, spec))
        resources.append(self._build_headless_service(namespace, spec))

        # Add bucket creation job if auto-create is enabled
        component_config = self._get_component_config(spec)
        auto_create = True  # Default to True
        if component_config:
            # Use getattr with default to handle cases where field doesn't exist
            auto_create = getattr(component_config, 'auto_create_buckets', True)
        
        if auto_create:
            try:
                bucket_job = self._build_bucket_creation_job(namespace, spec)
                if bucket_job:
                    resources.append(bucket_job)
                    self.logger.info("Bucket auto-creation enabled, added bucket creation job")
            except Exception as e:
                self.logger.error(f"Failed to create bucket creation job: {e}")
                # Continue without the job - don't break MinIO deployment

        self.logger.info(f"Built {len(resources)} MinIO resources for namespace {namespace}")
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
            rules=[PolicyRule(api_groups=[""], resources=["configmaps", "secrets"], verbs=["get", "list", "watch"])],
        )
        role = self.role_gen.generate(role_spec)

        role_binding_spec = RoleBindingSpec(
            name=sa_name,
            namespace=namespace,
            labels=labels,
            role_ref=RoleRef(api_group="rbac.authorization.k8s.io", kind="Role", name=sa_name),
            subjects=[Subject(kind="ServiceAccount", name=sa_name, namespace=namespace)],
        )
        role_binding = self.rb_gen.generate(role_binding_spec)

        return [service_account, role, role_binding]

    def _build_configmap(self, namespace: str, spec: OculusSpec) -> Any:
        """Build MinIO ConfigMap."""
        labels = self.get_base_labels()

        # MinIO doesn't need a complex config, but we can create a basic one
        configmap_spec = ConfigMapSpec(
            name=f"{self.component_name}-config",
            namespace=namespace,
            labels=labels,
            data={},
        )

        return self.configmap_gen.generate(configmap_spec)

    def _build_statefulset(self, namespace: str, spec: OculusSpec) -> Any:
        """Build MinIO StatefulSet."""
        labels = self.get_base_labels()
        selector = self.get_selector_labels()

        component_config = self._get_component_config(spec)
        replicas = component_config.replicas if component_config else 4
        resources = component_config.resources if component_config and component_config.resources else ResourceConfig(requests=ResourceRequests(cpu="200m", memory="512Mi"), limits=ResourceLimits(cpu="1000m", memory="2Gi"))

        # Check if persistence is enabled
        persistence_enabled = (
            component_config 
            and component_config.persistence 
            and component_config.persistence.enabled
        )

        # MinIO requires MINIO_ROOT_USER and MINIO_ROOT_PASSWORD
        env_vars = [
            EnvVarSpec(name="MINIO_ROOT_USER", value="minioadmin"),
            EnvVarSpec(name="MINIO_ROOT_PASSWORD", value="minioadmin"),
        ]

        container = ContainerSpec(
            name=self.component_name,
            image=self.get_image(spec),
            args=["server", "/data", "--console-address", f":{MINIO_PORTS.console}"],
            env=env_vars,
            ports=[
                PortSpec(name="api", container_port=MINIO_PORTS.api),
                PortSpec(name="console", container_port=MINIO_PORTS.console),
            ],
            volume_mounts=[
                VolumeMountSpec(name="data", mount_path="/data"),
            ],
            resources=resources,
            image_pull_policy="IfNotPresent",
        )

        from ..k8s_models.deployment import PodTemplateSpec
        
        # Configure volumes based on persistence setting
        volumes = []
        volume_claim_templates = None
        
        if persistence_enabled:
            # Use PersistentVolumeClaim
            persistence_config = component_config.persistence
            volume_claim_templates = [
                VolumeClaimTemplate(
                    name="data",
                    storage_class=persistence_config.storage_class,
                    access_modes=persistence_config.access_modes,
                    resources=StorageResourceRequirements(
                        requests={"storage": persistence_config.size}
                    ),
                )
            ]
            self.logger.info(
                f"MinIO persistent storage enabled: {persistence_config.size} "
                f"(storageClass: {persistence_config.storage_class or 'default'})"
            )
        else:
            # Use EmptyDir (ephemeral storage)
            volumes = [VolumeSpec(name="data", empty_dir=EmptyDirVolumeSource())]
            self.logger.info("MinIO using ephemeral storage (EmptyDir)")

        pod_template = PodTemplateSpec(
            containers=[container],
            service_account_name=self.component_name,
            security_context=PodSecurityContext(fs_group=1000, run_as_user=1000),
            volumes=volumes,
            labels=labels,
            annotations={
                "prometheus.io/scrape": "true",
                "prometheus.io/port": str(MINIO_PORTS.api),
                "prometheus.io/path": "/minio/v2/metrics/cluster",
            },
            node_selector=self._get_node_selector(spec),
        )

        statefulset_spec = StatefulSetSpec(
            name=self.component_name,
            namespace=namespace,
            replicas=replicas,
            service_name=f"{self.component_name}-headless",
            selector=selector,
            template=pod_template,
            labels=labels,
            volume_claim_templates=volume_claim_templates,
        )

        return self.statefulset_gen.generate(statefulset_spec)

    def _build_service(self, namespace: str, spec: OculusSpec) -> Any:
        """Build MinIO Service."""
        labels = self.get_base_labels()
        selector = self.get_selector_labels()

        service_spec = ServiceSpec(
            name=self.component_name,
            namespace=namespace,
            labels=labels,
            selector=selector,
            ports=[
                ServicePort(name="api", port=MINIO_PORTS.api, target_port=MINIO_PORTS.api),
                ServicePort(name="console", port=MINIO_PORTS.console, target_port=MINIO_PORTS.console),
            ],
            type="ClusterIP",
        )

        return self.service_gen.generate(service_spec)

    def _build_headless_service(self, namespace: str, spec: OculusSpec) -> Any:
        """Build MinIO headless Service for StatefulSet."""
        labels = self.get_base_labels()
        selector = self.get_selector_labels()

        service_spec = ServiceSpec(
            name=f"{self.component_name}-headless",
            namespace=namespace,
            labels=labels,
            selector=selector,
            ports=[
                ServicePort(name="api", port=MINIO_PORTS.api, target_port=MINIO_PORTS.api),
                ServicePort(name="console", port=MINIO_PORTS.console, target_port=MINIO_PORTS.console),
            ],
            type="ClusterIP",
            cluster_ip="None",  # Makes it a headless service
        )

        return self.service_gen.generate(service_spec)

    def _build_bucket_creation_job(self, namespace: str, spec: OculusSpec) -> Any:
        """Build Job to auto-create S3 buckets in MinIO."""
        try:
            labels = self.get_base_labels()
            labels["job-type"] = "bucket-creation"

            # Determine which buckets to create based on enabled components
            buckets_to_create = []
            
            if getattr(spec, 'mimir', None) and spec.mimir.enabled:
                bucket_name = self._get_component_bucket(spec, "mimir", "mimir-data")
                buckets_to_create.append(bucket_name)
            
            if getattr(spec, 'loki', None) and spec.loki.enabled:
                bucket_name = self._get_component_bucket(spec, "loki", "loki-data")
                buckets_to_create.append(bucket_name)
            
            if getattr(spec, 'tempo', None) and spec.tempo.enabled:
                bucket_name = self._get_component_bucket(spec, "tempo", "tempo-data")
                buckets_to_create.append(bucket_name)

            if not buckets_to_create:
                self.logger.info("No buckets to create, skipping bucket creation job")
                return None
        except Exception as e:
            self.logger.error(f"Error determining buckets to create: {e}")
            return None

        # Remove duplicates
        buckets_to_create = list(set(buckets_to_create))
        self.logger.info(f"Creating buckets: {', '.join(buckets_to_create)}")

        # Build shell script to create buckets
        bucket_script = self._generate_bucket_creation_script(buckets_to_create, namespace)

        # Get MinIO client version
        mc_image = "minio/mc:latest"

        container = ContainerSpec(
            name="create-buckets",
            image=mc_image,
            command=["/bin/sh", "-c"],
            args=[bucket_script],
            env=[
                EnvVarSpec(name="MINIO_ENDPOINT", value=f"http://{self.component_name}.{namespace}.svc.cluster.local:{MINIO_PORTS.api}"),
                EnvVarSpec(name="MINIO_ROOT_USER", value="minioadmin"),
                EnvVarSpec(name="MINIO_ROOT_PASSWORD", value="minioadmin"),
            ],
            image_pull_policy="IfNotPresent",
        )

        from ..k8s_models.deployment import PodTemplateSpec
        pod_template = PodTemplateSpec(
            containers=[container],
            labels=labels,
            node_selector=self._get_node_selector(spec),
        )

        job_spec = JobSpec(
            name=f"{self.component_name}-create-buckets",
            namespace=namespace,
            template=pod_template,
            labels=labels,
            backoff_limit=5,
            ttl_seconds_after_finished=600,  # Clean up after 10 minutes
            active_deadline_seconds=300,  # 5 minute timeout
        )

        return self.job_gen.generate(job_spec)

    def _generate_bucket_creation_script(self, buckets: List[str], namespace: str) -> str:
        """Generate shell script for bucket creation."""
        bucket_commands = []
        for bucket in buckets:
            # Check if bucket exists, create if not
            bucket_commands.append(
                f'mc ls myminio/{bucket} >/dev/null 2>&1 || {{ echo "Creating bucket: {bucket}"; mc mb myminio/{bucket}; }}'
            )

        script = f"""
set -e
echo "Waiting for MinIO to be ready..."
until mc alias set myminio ${{MINIO_ENDPOINT}} ${{MINIO_ROOT_USER}} ${{MINIO_ROOT_PASSWORD}} --api S3v4; do
  echo "MinIO not ready yet, retrying in 5 seconds..."
  sleep 5
done
echo "MinIO is ready!"

echo "Creating buckets..."
{chr(10).join(bucket_commands)}

echo "Bucket creation completed successfully!"
"""
        return script

    def _get_component_bucket(self, spec: OculusSpec, component: str, default: str) -> str:
        """Get bucket name for a component from storage config."""
        if spec.storage and spec.storage.s3 and spec.storage.s3.components:
            component_config = spec.storage.s3.components.get(component)
            if component_config:
                return component_config.bucket
        return default

