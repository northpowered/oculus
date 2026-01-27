"""
HPA (Horizontal Pod Autoscaler) manager for Oculus components.
"""

import logging
from kubernetes import client
from kubernetes.client.rest import ApiException

from oculus_operator.models import OculusSpec, HPASpec

logger = logging.getLogger(__name__)


class HPAManager:
    """Manages Horizontal Pod Autoscalers for Oculus components."""
    
    def __init__(self, autoscaling_v1):
        """Initialize with Kubernetes Autoscaling API client."""
        self.autoscaling_v1 = autoscaling_v1
    
    def deploy_hpas(self, namespace: str, spec: OculusSpec) -> bool:
        """Deploy HPAs for all enabled components."""
        success = True
        
        # Map components to their microservices
        component_services = {
            'mimir': [
                'mimir-distributor',
                'mimir-ingester',
                'mimir-querier',
                'mimir-query-frontend',
                'mimir-store-gateway',
                'mimir-compactor'
            ],
            'loki': [
                'loki-distributor',
                'loki-ingester',
                'loki-querier',
                'loki-query-frontend',
                'loki-compactor'
            ],
            'tempo': [
                'tempo-distributor',
                'tempo-ingester',
                'tempo-querier',
                'tempo-compactor'
            ],
            'grafana': ['grafana'],
            'consul': ['consul'],
            'minio': ['minio'],
            'gateway': ['oculus-gateway']
        }
        
        for component, service_names in component_services.items():
            component_config = self._get_component_config(component, spec)
            
            if not component_config or not component_config.enabled:
                continue
            
            if not component_config.hpa or not component_config.hpa.enabled:
                # Delete existing HPAs if HPA is disabled
                for service_name in service_names:
                    self._delete_hpa(namespace, service_name)
                continue
            
            # Deploy HPA for each microservice
            for service_name in service_names:
                if not self._deploy_hpa(
                    namespace, service_name, component_config.hpa
                ):
                    success = False
        
        return success
    
    def _deploy_hpa(
        self, namespace: str, name: str, hpa_spec: HPASpec
    ) -> bool:
        """Deploy or update a Horizontal Pod Autoscaler."""
        try:
            # Build metrics
            metrics = []
            
            if hpa_spec.target_cpu_utilization:
                metrics.append(
                    client.V2MetricSpec(
                        type="Resource",
                        resource=client.V2ResourceMetricSource(
                            name="cpu",
                            target=client.V2MetricTarget(
                                type="Utilization",
                                average_utilization=hpa_spec.target_cpu_utilization
                            )
                        )
                    )
                )
            
            if hpa_spec.target_memory_utilization:
                metrics.append(
                    client.V2MetricSpec(
                        type="Resource",
                        resource=client.V2ResourceMetricSource(
                            name="memory",
                            target=client.V2MetricTarget(
                                type="Utilization",
                                average_utilization=hpa_spec.target_memory_utilization
                            )
                        )
                    )
                )
            
            # Determine the kind based on name
            # For now, we only support Deployments for HPA
            # StatefulSets are not autoscaled via HPA
            kind = "Deployment"
            
            # Create HPA spec
            hpa = client.V2HorizontalPodAutoscaler(
                metadata=client.V1ObjectMeta(
                    name=name,
                    namespace=namespace,
                    labels={
                        "app": name.split('-')[0] if '-' in name else name,
                        "component": name
                    }
                ),
                spec=client.V2HorizontalPodAutoscalerSpec(
                    scale_target_ref=client.V2CrossVersionObjectReference(
                        api_version="apps/v1",
                        kind=kind,
                        name=name
                    ),
                    min_replicas=hpa_spec.min_replicas,
                    max_replicas=hpa_spec.max_replicas,
                    metrics=metrics if metrics else None,
                    behavior=client.V2HorizontalPodAutoscalerBehavior(
                        scale_down=client.V2HPAScalingRules(
                            stabilization_window_seconds=300,
                            policies=[
                                client.V2HPAScalingPolicy(
                                    type="Percent",
                                    value=50,
                                    period_seconds=60
                                )
                            ]
                        ),
                        scale_up=client.V2HPAScalingRules(
                            stabilization_window_seconds=0,
                            policies=[
                                client.V2HPAScalingPolicy(
                                    type="Percent",
                                    value=100,
                                    period_seconds=15
                                ),
                                client.V2HPAScalingPolicy(
                                    type="Pods",
                                    value=4,
                                    period_seconds=15
                                )
                            ],
                            select_policy="Max"
                        )
                    )
                )
            )
            
            # Try to read existing HPA
            try:
                existing = self.autoscaling_v1.read_namespaced_horizontal_pod_autoscaler(
                    name=name,
                    namespace=namespace
                )
                # Update
                self.autoscaling_v1.patch_namespaced_horizontal_pod_autoscaler(
                    name=name,
                    namespace=namespace,
                    body=hpa
                )
                logger.info(f"Updated HPA {name} in namespace {namespace}")
            except ApiException as e:
                if e.status == 404:
                    # Create
                    self.autoscaling_v1.create_namespaced_horizontal_pod_autoscaler(
                        namespace=namespace,
                        body=hpa
                    )
                    logger.info(f"Created HPA {name} in namespace {namespace}")
                else:
                    raise
            
            return True
        except ApiException as e:
            if e.status == 404:
                # Deployment doesn't exist yet, skip
                logger.debug(
                    f"Deployment {name} not found, skipping HPA creation"
                )
                return True
            logger.error(f"Error deploying HPA {name}: {e}")
            return False
    
    def _delete_hpa(self, namespace: str, name: str) -> None:
        """Delete an HPA if it exists."""
        try:
            self.autoscaling_v1.delete_namespaced_horizontal_pod_autoscaler(
                name=name,
                namespace=namespace
            )
            logger.info(f"Deleted HPA {name} from namespace {namespace}")
        except ApiException as e:
            if e.status != 404:
                logger.warning(f"Error deleting HPA {name}: {e}")
    
    def _get_component_config(self, component: str, spec: OculusSpec):
        """Get component config from spec."""
        if component == 'mimir':
            return spec.mimir
        elif component == 'loki':
            return spec.loki
        elif component == 'tempo':
            return spec.tempo
        elif component == 'grafana':
            return spec.grafana
        elif component == 'gateway':
            return spec.gateway
        elif component == 'consul':
            # Consul doesn't have a direct config, use minio as fallback or return None
            return spec.minio if spec.minio else None
        elif component == 'minio':
            return spec.minio
        return None

